"""Image agent: one illustration per scene. Gemini image model (auto-discovered) -> Pollinations -> reuse."""
import base64, io, os, re, time
from urllib.parse import quote
import requests
from PIL import Image, ImageStat
from . import llm

STYLE = os.environ.get("IMAGE_STYLE", (
    "epic Indian mythological illustration, flat 2D vector art with bold clean outlines, rich saturated "
    "colours, dramatic cinematic lighting, highly detailed layered environment with depth, consistent "
    "character design, reverent and majestic mood"))
NEGATIVE = "No text, no captions, no letters, no watermark, no logo, no borders, vertical 9:16 composition."
W, H = 1080, 1920

_state = {"models": None, "gemini_off": False}


def rank_image_models(models):
    c = []
    for m in models:
        n = m.get("name", "").replace("models/", "")
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        if "image" not in n or re.search(r"tts|audio|embed|live|vision", n):
            continue
        ver = re.search(r"(\d+(?:\.\d+)?)", n)
        c.append((1 if re.search(r"preview|exp", n) else 0, 0 if "flash" in n or "banana" in n else 1,
                  -(float(ver.group(1)) if ver else 0), n))
    return [x[3] for x in sorted(c)]


def build_prompt(scene, characters):
    chars = " ".join(f"{n}: {characters[n]}." for n in scene["characters"] if n in characters)
    return f"{STYLE}. {scene['visual']} {('Characters: ' + chars) if chars else ''} {NEGATIVE}".strip()


def _save(img_bytes, out_path):
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    if im.width < 400 or sum(ImageStat.Stat(im).stddev) / 3 < 6:
        raise ValueError("image too small or blank")
    target = W / H
    if im.width / im.height > target:       # too wide -> crop sides
        nw = int(im.height * target)
        x = (im.width - nw) // 2
        im = im.crop((x, 0, x + nw, im.height))
    else:                                   # too tall -> crop top/bottom (keep slightly above centre)
        nh = int(im.width / target)
        y = max(0, int((im.height - nh) * 0.4))
        im = im.crop((0, y, im.width, y + nh))
    im.resize((W, H), Image.LANCZOS).save(out_path, "JPEG", quality=93)


def _gemini_image(prompt, ref_path=None):
    if _state["gemini_off"]:
        raise RuntimeError("gemini image disabled")
    if _state["models"] is None:
        _state["models"] = rank_image_models(llm.list_gemini_models())[:3]
        print("gemini image candidates:", _state["models"])
    hdr = llm.gemini_headers()
    parts = [{"text": prompt}]
    if ref_path:
        parts[0]["text"] += " Keep every recurring character's face, outfit and colours identical to the reference image."
        parts.append({"inlineData": {"mimeType": "image/jpeg",
                                     "data": base64.b64encode(open(ref_path, "rb").read()).decode()}})
    last = None
    for m in _state["models"]:
        for mods in (["IMAGE"], ["TEXT", "IMAGE"]):
            try:
                d = llm.http("POST", f"{llm.GEM}/models/{m}:generateContent", timeout=120, headers=hdr,
                             json={"contents": [{"parts": parts}],
                                   "generationConfig": {"responseModalities": mods,
                                                        "imageConfig": {"aspectRatio": "9:16"}}})
                for cand in d.get("candidates", []):
                    for p in cand.get("content", {}).get("parts", []):
                        blob = p.get("inlineData") or p.get("inline_data")
                        if blob and blob.get("data"):
                            return base64.b64decode(blob["data"])
                raise RuntimeError("no image in response")
            except Exception as e:
                last = e
                msg = str(e)
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                    _state["gemini_off"] = True
                    raise
    raise last or RuntimeError("gemini image failed")


_last_poll = [0.0]


def _pollinations(prompt, seed):
    """Free anonymous tier: one request at a time, >=45s apart per IP. Respect that (and Retry-After)."""
    token = os.environ.get("POLLINATIONS_TOKEN")
    gap = 6 if token else 47
    hdr = {"Authorization": "Bearer " + token} if token else {}
    for attempt in range(4):
        wait = gap - (time.time() - _last_poll[0])
        if wait > 0 and _last_poll[0]:
            print(f"   pollinations: waiting {wait:.0f}s (rate limit)")
            time.sleep(wait)
        _last_poll[0] = time.time()
        r = requests.get("https://image.pollinations.ai/prompt/" + quote(prompt[:1200]), headers=hdr, timeout=180,
                         params={"width": 864, "height": 1536, "model": "flux", "nologo": "true", "seed": seed})
        _last_poll[0] = time.time()
        if r.ok and r.headers.get("content-type", "").startswith("image"):
            return r.content
        if r.status_code in (402, 429):
            try:
                ra = float(r.headers.get("Retry-After", 50))
            except ValueError:
                ra = 50
            print(f"   pollinations {r.status_code}: retrying in {min(ra, 120):.0f}s")
            time.sleep(min(ra, 120) + 2)
            continue
        raise RuntimeError(f"pollinations {r.status_code}: {r.text[:120]}")
    raise RuntimeError("pollinations rate limited after retries")


def _try(fn, out, label, idx, total, tries=2):
    for attempt in range(tries):
        try:
            _save(fn(), out)
            print(f"[image {idx + 1}/{total}] {label} ok")
            return True
        except Exception as e:
            print(f"[image {idx + 1}] {label} attempt {attempt + 1} failed: {str(e)[:160]}")
            if label.startswith("gemini") and _state["gemini_off"]:
                return False
    return False


def generate_all(scenes, characters, outdir):
    os.makedirs(outdir, exist_ok=True)
    paths, refs = [], {}
    for i, sc in enumerate(scenes):
        out = os.path.join(outdir, f"scene{i:02d}.jpg")
        prompt = build_prompt(sc, characters)
        ref = next((refs[c] for c in sc["characters"] if c in refs), None)
        ok = _try(lambda: _gemini_image(prompt, ref), out, "gemini", i, len(scenes))
        if not ok and ref:
            ok = _try(lambda: _gemini_image(prompt, None), out, "gemini-noref", i, len(scenes), tries=1)
        if not ok:
            ok = _try(lambda: _pollinations(prompt, 1000 + i), out, "pollinations", i, len(scenes), tries=1)
        if not ok:
            if not paths:
                raise RuntimeError("could not generate the first image")
            print(f"[image {i + 1}] reusing previous image")
            out = paths[-1]
        paths.append(out)
        for c in sc["characters"]:
            refs[c] = out
    unique, need = len(set(paths)), max(4, int(0.7 * len(paths)))
    if unique < need:
        raise RuntimeError(f"only {unique}/{len(paths)} unique images were generated (need {need}); "
                           "not publishing a repetitive video. Check the [image] log lines above.")
    return paths