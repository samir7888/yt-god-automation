"""Script agent: Gemini writes a Hindi narration + full visual storyboard (characters, environment,
camera angle, camera animation, transitions) as JSON."""
import re
from . import llm

CAMERAS = ["zoom_in", "zoom_out", "pan_left", "pan_right", "tilt_up", "tilt_down", "push_in"]
TRANS = ["fade", "wipeleft", "wiperight", "slideup", "slidedown", "circleopen", "fadeblack",
         "fadewhite", "smoothleft", "smoothright", "zoomin", "dissolve"]
DEV = re.compile(r"[\u0900-\u097F]")

PROMPT = """You are the head writer and film director of "Taleworn", a Hindi YouTube Shorts channel about Hindu mythology: warriors, mysterious demons and forgotten ancient stories.

TOPIC: {topic}

Create a 60-70 second Short as a storyboard of 12 to 14 scenes.

NARRATION RULES (Hindi)
- Spoken Hindi in Devanagari script ONLY. No English letters, no Roman Hindi. Write Sanskrit names in Devanagari exactly as they should be pronounced.
- Total 140-175 words. Each scene's narration is 8-16 words: short, powerful, natural spoken sentences in a deep cinematic storyteller voice. Use commas and "..." for dramatic pauses.
- Scene 1 is the HOOK: a shocking question or startling claim of at most 12 words that makes a viewer unable to swipe away. Never begin with a greeting or "आज हम". Its visual must be the single most striking image of the story.
- Reveal the story in stages, keep one twist for the last third, end with a powerful closing line that echoes the hook, then a very short line (max 8 words) inviting viewers to follow for more forgotten legends.
- Be reverent toward deities and scriptures. No mockery, no communal or political commentary, nothing insulting to any faith. Use phrases like "कथाओं के अनुसार" when stating story details; say "कुछ कथाओं में" where traditions differ. Do not invent scriptural claims; follow the well-known versions. No graphic gore.

VISUAL DIRECTION (English)
- "characters": object mapping each recurring character name to ONE fixed, detailed visual description (skin colour, face, build, hair/crown, clothing colours, jewellery, weapon, vehicle/animal). It is reused word-for-word in every scene so the character looks identical throughout.
- Every scene "visual": ONE vivid still frame for a vertical 9:16 illustration: subject + action + environment (place, time of day, weather, props, layered background depth) + lighting and colour mood + camera angle and shot size (extreme close-up, low-angle hero shot, wide establishing shot, bird's-eye view, over-the-shoulder, silhouette...). Vary shot sizes and angles; never two similar shots in a row. Keep the key subject in the centre third of the frame. No text, no captions, no logos in the image.
- "camera": the camera animation, ONE of: zoom_in, zoom_out, pan_left, pan_right, tilt_up, tilt_down, push_in (push_in = dramatic fast push towards the subject, use for reveals and strikes).
- "focus": [x, y] fractions 0-1 of the most important point of the frame (the zoom target).
- "transition": how this scene is entered, ONE of: fade, wipeleft, wiperight, slideup, slidedown, circleopen, fadeblack, fadewhite, smoothleft, smoothright, zoomin, dissolve.
- "shake": true only for battles, explosions and impacts.
- "characters_in_scene": list of names from "characters" that appear.

OUTPUT: JSON only, with keys:
"title" (Hindi, max 70 characters, curiosity-driven, may include one emoji),
"thumb_text" (2-4 Hindi words, bold and shocking),
"description" (Hindi, 2-3 sentences),
"sources" (list of source texts, e.g. "Valmiki Ramayana, Yuddha Kanda"),
"tags" (8-10 tags mixing Hindi and English),
"characters" (object),
"scenes" (list of objects with keys narration, visual, camera, focus, transition, shake, characters_in_scene)."""


def _narration(s):
    s = re.sub(r"[A-Za-z]+", " ", str(s))
    s = re.sub(r"[*_#`\[\]]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def _validate(d):
    scenes = d.get("scenes") or []
    if not 8 <= len(scenes) <= 18:
        raise ValueError(f"bad scene count {len(scenes)}")
    chars = d.get("characters") or {}
    out = []
    for i, s in enumerate(scenes):
        nar = _narration(s.get("narration", ""))
        if len(DEV.findall(nar)) < max(5, len(nar) * 0.5):
            raise ValueError(f"scene {i} narration is not Devanagari Hindi")
        cam = s.get("camera") if s.get("camera") in CAMERAS else CAMERAS[i % len(CAMERAS)]
        tr = s.get("transition") if s.get("transition") in TRANS else TRANS[i % len(TRANS)]
        f = s.get("focus") or [0.5, 0.45]
        try:
            fx, fy = max(0.15, min(0.85, float(f[0]))), max(0.15, min(0.85, float(f[1])))
        except Exception:
            fx, fy = 0.5, 0.45
        out.append({"narration": nar, "visual": str(s.get("visual", "")).strip(), "camera": cam,
                    "focus": [fx, fy], "transition": tr, "shake": bool(s.get("shake")),
                    "characters": [c for c in (s.get("characters_in_scene") or []) if c in chars]})
        if not out[-1]["visual"]:
            raise ValueError(f"scene {i} has no visual")
    words = sum(len(s["narration"].split()) for s in out)
    if not 100 <= words <= 230:
        raise ValueError(f"narration length {words} words")
    d["scenes"] = out
    d["characters"] = {str(k): str(v) for k, v in chars.items()}
    d["title"] = re.sub(r"\s+", " ", str(d.get("title", ""))).strip()[:95]
    d["thumb_text"] = re.sub(r"[A-Za-z]+", " ", str(d.get("thumb_text", ""))).strip() or d["title"][:20]
    d["description"] = str(d.get("description", "")).strip()
    d["sources"] = [str(x) for x in (d.get("sources") or [])][:5]
    d["tags"] = [str(t) for t in (d.get("tags") or [])][:10]
    if not d["title"]:
        raise ValueError("missing title")
    return d


def write(topic):
    prompt = PROMPT.replace("{topic}", topic)
    err = None
    for attempt in range(3):
        try:
            return _validate(llm.generate_json(prompt))
        except Exception as e:
            err = e
            print(f"storyboard attempt {attempt + 1} failed: {e}")
    raise RuntimeError(f"storyboard failed: {err}")
