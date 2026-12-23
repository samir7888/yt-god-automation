"""Timeline + frame renderer for the dialogue Shorts."""
import math, os, re, subprocess, wave
import numpy as np
import skia
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from ..anim.skx import ease, fillp, strokep, rad_paint, shade, mix
from . import toon, env as envmod, props as propmod, score, voices

W, H, FPS = 1080, 1920, 30
GY = envmod.GY
LEAD, TAIL = 0.04, 1.0          # speech starts at once; ~1 s after the last word the video hard-cuts back to frame 1 (loop)
HOLD_PROP = {   # holds -> (svg prop, height px, anchor, rotation deg). Tall props lean OUTWARD so they never cross the face.
    "bow": ("bow", 380, (0.62, 0.5), 0), "sword": ("sword", 360, (0.5, 0.9), 24), "mace": ("mace", 330, (0.5, 0.82), 16),
    "trident": ("trident", 460, (0.5, 0.72), 18), "staff": ("staff", 520, (0.5, 0.75), 20), "spear": ("spear", 540, (0.5, 0.7), 20),
    "shield": ("shield", 210, (0.5, 0.5), 0), "lotus": ("lotus", 120, (0.5, 0.9), 0), "chakra": ("chakra", 160, (0.5, 0.5), 0),
    "conch": ("conch", 110, (0.5, 0.5), 0), "scroll": ("scroll", 120, (0.5, 0.5), 0), "flute": ("arrow", 150, (0.5, 0.5), 0)}
FONT_BOLD = [os.environ.get("CAPTION_FONT", ""),
             "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", "fonts/NotoSansDevanagari-Bold.ttf",
             "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]


def _font(size):
    for p in FONT_BOLD:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ------------------------------------------------------------------------------------------------ overlays
def pov_box(text):
    f = _font(40)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= 600:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    lh = 52
    bw = int(max(f.getlength(l) for l in lines)) + 44
    img = Image.new("RGBA", (bw + 20, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 10 + bw, 10 + lh * len(lines) + 20), 16, fill=(255, 255, 255, 245))
    for i, l in enumerate(lines):
        d.text((10 + bw / 2, 20 + i * lh + lh / 2), l, font=f, fill=(12, 12, 16), anchor="mm")
    return np.asarray(img)


def chunk_words(words, per=5):
    """words: [(t0, dur, text)] -> list of chunks (lists of word indices), broken at punctuation / length."""
    chunks, cur = [], []
    for i, (_, _, w) in enumerate(words):
        cur.append(i)
        if len(cur) >= per or re.search(r"[.!?,;:\u2014\u0964]$", w) and len(cur) >= 2:
            chunks.append(cur); cur = []
    if cur:
        if chunks and len(cur) == 1:
            chunks[-1] += cur
        else:
            chunks.append(cur)
    return chunks


def caption_images(words, chunk):
    """One RGBA image per highlighted word of the chunk (current word on a purple pill, as in the reference)."""
    f = _font(62)
    texts = [words[i][2] for i in chunk]
    sp = f.getlength(" ")
    # wrap into <=2 lines of <= 900 px
    lines, cur, cw = [], [], 0
    for k, t in enumerate(texts):
        wl = f.getlength(t)
        if cur and cw + sp + wl > 900:
            lines.append(cur); cur, cw = [], 0
        cur.append(k); cw += wl + (sp if len(cur) > 1 else 0)
    lines.append(cur)
    lh = 88
    imgs = []
    for hi in range(len(texts)):
        img = Image.new("RGBA", (1000, lh * len(lines) + 30), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for li, ln in enumerate(lines):
            tw = sum(f.getlength(texts[k]) for k in ln) + sp * (len(ln) - 1)
            x = (1000 - tw) / 2
            y = 15 + li * lh
            for k in ln:
                wl = f.getlength(texts[k])
                if k == hi:
                    d.rounded_rectangle((x - 12, y + 2, x + wl + 12, y + lh - 14), 16, fill=(112, 64, 236, 255))
                d.text((x, y + lh / 2 - 6), texts[k], font=f, fill=(255, 255, 255), anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
                x += wl + sp
        imgs.append(np.asarray(img))
    return imgs


def blit(frame, rgba, cx, cy, alpha=1.0):
    h, w = rgba.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    ys, ye, xs, xe = max(y0, 0), min(y0 + h, frame.shape[0]), max(x0, 0), min(x0 + w, frame.shape[1])
    if ye <= ys or xe <= xs:
        return
    s = rgba[ys - y0:ye - y0, xs - x0:xe - x0]
    a = (s[..., 3:4].astype(np.float32) / 255.0) * alpha
    reg = frame[ys:ye, xs:xe].astype(np.float32)
    frame[ys:ye, xs:xe] = (reg * (1 - a) + s[..., :3].astype(np.float32) * a).astype(np.uint8)


def end_card(text):
    f = _font(46)
    w = int(f.getlength(text)) + 90
    img = Image.new("RGBA", (w + 20, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 10 + w, 100), 28, fill=(255, 214, 0, 255), outline=(20, 20, 20, 255), width=5)
    d.text((10 + w / 2, 55), text, font=f, fill=(20, 20, 20), anchor="mm")
    cx = 10 + w / 2
    d.polygon([(cx - 26, 108), (cx + 26, 108), (cx, 142)], fill=(255, 214, 0, 255), outline=(20, 20, 20, 255))
    return np.asarray(img)


# ------------------------------------------------------------------------------------------------ timeline
class Film:
    def __init__(self, sb, tts, res_w=1080):
        self.sb, self.tts = sb, tts
        self.S = res_w / W
        self.RW, self.RH = res_w, int(round(H * res_w / W / 2) * 2)
        self.bank = propmod.Bank(sb["custom_props"])
        self.chars = {n: toon.Toon(spec) for n, spec in sb["cast"].items()}
        self.surface = skia.Surface(self.RW, self.RH)
        # ---- flatten into shots with absolute times
        self.shots, t = [], LEAD
        gi = 0
        for si, sc in enumerate(sb["scenes"]):
            env = envmod.Env(sc["env"]["kind"], sc["env"]["time"], sc["env"]["fx"], seed=si + 3)
            sc["_env"] = env
            sc["_starts"] = []
            for li, ln in enumerate(sc["lines"]):
                tt = tts[gi]
                start = 0.0 if gi == 0 else t
                sc["_starts"].append(t)
                end = t + tt["dur"] + ln["pause"]
                self.shots.append(dict(i=gi, scene=si, li=li, line=ln, t0=start, t1=end, speak0=t, dur=tt["dur"],
                                       words=[(t + w[0], w[1], w[2]) for w in tt["words"]], mouth=tt["env"]))
                t = end
                gi += 1
            sc["_end"] = t
        self.total = t + TAIL
        self.shots[-1]["t1"] = self.total
        for s in self.shots:
            ch = chunk_words(s["words"])
            s["chunks"] = [(c, caption_images(s["words"], c)) for c in ch] if s["line"]["speaker"] != "" else []
        self.pov = pov_box(sb["pov"])
        self.endcard = end_card(sb.get("end_card") or "कौन सही था? कमेंट करें")
        self._resolve_props()
        self._events()
        self.vignette = rad_paint(W / 2, H / 2, 1250, [(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 150)], [0, .55, 1])

    # props: convert (line, at_word, at) to absolute seconds
    def _abs(self, sc, e, default_line, shot_words):
        if not isinstance(e, dict):
            return e
        e = dict(e)
        li = e.get("line", default_line)
        li = max(0, min(len(sc["lines"]) - 1, li))
        base = sc["_starts"][li]
        sh = self.shots[sc["_shot0"] + li]
        if e.get("at_word") is not None and sh["words"]:
            k = max(0, min(len(sh["words"]) - 1, int(e["at_word"])))
            e["at"] = sh["words"][k][0] + float(e.get("delay", 0))
        else:
            e["at"] = base + float(e.get("at", 0.0))
        e.pop("at_word", None)
        return e

    def _resolve_props(self):
        gi = 0
        for sc in self.sb["scenes"]:
            sc["_shot0"] = gi
            gi += len(sc["lines"])
        self.scene_props = []
        for si, sc in enumerate(self.sb["scenes"]):
            items = []
            for p in sc["set"]:
                items.append(self._mk(sc, p, 0, scene_level=True))
            for li, ln in enumerate(sc["lines"]):
                for p in ln["props"]:
                    items.append(self._mk(sc, p, li, scene_level=False))
            self.scene_props.append(items)

    def _mk(self, sc, p, li, scene_level):
        q = dict(p)
        q["x"], q["y"] = p["x"] * W, p["y"] * H
        q["height"] = p["h"] * H
        enter = p.get("enter") or ({"type": "pop"} if not scene_level else {"type": "none"})
        enter = dict(enter); enter.setdefault("line", li)
        q["enter"] = self._abs(sc, enter, li, None) if enter.get("type") != "none" else {"type": "none"}
        if p.get("exit"):
            ex = dict(p["exit"]); ex.setdefault("line", li)
            q["exit"] = self._abs(sc, ex, li, None)
        elif not scene_level:
            ln_end = sc["_starts"][li] + self.tts[sc["_shot0"] + li]["dur"] + sc["lines"][li]["pause"]
            q["exit"] = {"type": "fade", "at": ln_end - 0.05, "dur": 0.2}
        q["do"] = []
        for a in p.get("do") or []:
            a = dict(a); a.setdefault("line", li)
            aa = self._abs(sc, a, li, None)
            for key in ("to", "from"):
                if aa.get(key) and len(aa[key]) == 2:
                    aa[key] = [aa[key][0] * W, aa[key][1] * H]
            q["do"].append(aa)
        if q["enter"].get("type") == "none" and scene_level:
            q["enter"] = {"type": "none"}
        q["scene_level"] = scene_level
        return q

    def _events(self):
        """Audio events + the tension curve for the score."""
        ev, curve, imp = [(0.0, "boom", 0.7), (0.0, "whoosh", 0.35)], [(0.0, 0.55)], []
        for s in self.shots:
            ln = s["line"]
            if s["i"] > 0:
                ev.append((s["t0"] - 0.02, "whoosh", 0.28))
            for x in ln["sfx"]:
                w = s["words"]
                k = min(x["at_word"], len(w) - 1)
                ev.append((w[k][0] if w else s["speak0"], x["name"], 0.7))
            curve.append((s["speak0"] + s["dur"] / 2, ln["tension"]))
            if ln["impact"]:
                imp.append((s["speak0"] + 0.05, 1.0))
                ev.append((s["speak0"] + 0.02, "boom", 0.85))
        curve.append((self.total, 0.1))
        self.sfx_events, self.curve, self.impacts = ev, curve, imp

    # ------------------------------------------------------------------------------------------ camera
    def _focus(self, shot, t=None):
        sc = self.sb["scenes"][shot["scene"]]
        ln = shot["line"]
        pos = {c["name"]: c for c in sc["chars"]}
        sp = pos.get(ln["speaker"])
        others = [c for c in sc["chars"] if c is not sp]
        fr = ln["frame"]
        # a new angle every ~2.5 s: long lines cut to a second angle halfway through (eye never rests)
        if t is not None and shot["dur"] > 2.7 and t - shot["speak0"] > shot["dur"] * 0.5 and ln["speaker"] != "Narrator":
            fr = {"close": "over", "over": "close", "medium": "close", "wide": "medium"}.get(fr, fr)
        if sp is None:
            return 1.04, W / 2, GY - 440
        spx = sp["x"] * W
        ox = others[0]["x"] * W if others else spx
        sc_sp = self.chars[sp["name"]].s["scale"]
        head = GY - 728 * sc_sp                      # world y of the speaker's face
        if fr == "close":
            z = 1.95
            return z, spx, head + 0.07 * H / z * 1.0 + 130 / z
        if fr == "over":
            z = 1.7
            return z, spx + (ox - spx) * 0.30, head + 0.05 * H / z + 120 / z
        if fr == "medium":
            z = 1.38
            return z, (spx + ox) / 2 if others else spx, head + 0.12 * H / z + 120 / z
        return 1.04, W / 2, GY - 440

    def _camera(self, shot, t):
        z, cx, cy = self._focus(shot, t)
        k = ease((t - shot["t0"]) / max(0.5, shot["t1"] - shot["t0"]))
        z *= 1 + 0.07 * k
        if shot["i"] == 0 and t < 0.35:                       # the very first frames snap in: motion stops the scroll
            z *= 1 + 0.16 * (1 - t / 0.35) ** 2
        for (w0, wd, w) in shot["words"]:                     # tiny camera punch on stressed words
            if w0 <= t < w0 + 0.22 and (len(w) > 1 and w.isupper() or w.endswith("!")):
                z *= 1 + 0.06 * math.sin((t - w0) / 0.22 * math.pi)
        if self._new_scene(shot) and t - shot["t0"] < 0.4:        # punchy transition into every new scene
            z *= 1 + 0.5 * (1 - ease((t - shot["t0"]) / 0.4))
        if shot["line"]["impact"] and 0 <= t - shot["speak0"] < 0.6:
            a = 14 * (1 - (t - shot["speak0"]) / 0.6)
            cx += a * math.sin(t * 70); cy += a * math.cos(t * 63)
        cx = min(max(cx, W / (2 * z)), W - W / (2 * z))
        cy = min(max(cy, H / (2 * z)), H - H / (2 * z))
        return z, cx, cy

    # ------------------------------------------------------------------------------------------ drawing
    def _hold_draw(self, c, holds, hand, gesture):
        name, h, anchor, rot = HOLD_PROP[holds]
        c.save()
        c.translate(*hand)
        self.bank.draw(c, name, 0, 0, h, rot=rot - (8 if gesture in ("point", "raise_finger") else 0), anchor=anchor)
        c.restore()

    def _char_state(self, name, shot, t, is_spk):
        ln = shot["line"]
        lt = t - shot["speak0"]
        k = int(max(0, lt) * FPS)
        mouth = shot["mouth"]
        speaking = is_spk and 0 <= lt < shot["dur"]
        speak = float(mouth[min(k, len(mouth) - 1)]) if speaking and len(mouth) else 0.0
        emo = ln["emotion"] if is_spk else "neutral"
        if not is_spk:
            r = ln.get("react")
            if r and r["name"] == name:
                emo = r["emotion"]
            else:
                emo = {"angry": "determined", "shout": "fear", "sad": "sad", "grief": "grief", "shock": "shock", "mock": "angry", "smug": "angry"}.get(ln["emotion"], "neutral")
        emo = {"shout": "angry", "whisper": "calm", "awe": "shock", "joy_loud": "joy"}.get(emo, emo)
        emo = emo if emo in toon.EMO else "neutral"
        punch = 0.0
        if speaking:
            for (w0, wd, w) in shot["words"]:
                if w0 <= t < w0 + 0.28 and (w.isupper() and len(w) > 1 or w.endswith("!")):
                    punch = 1 - (t - w0) / 0.28
        blink = 1.0 if ((t * 0.83 + hash(name) % 7) % 3.4) < 0.13 else 0.0
        st = dict(emotion=emo, speak=speak, look=0.55, blink=blink, mood=0.5 if is_spk else 0.1,
                  gesture=ln["gesture"] if is_spk else "idle", gprog=min(1.0, max(0.0, lt) / 0.4),
                  bob=(-5 * math.sin(t * 7) * speak - 12 * punch) if is_spk else 2 * math.sin(t * 1.5),
                  tilt=(-4 if emo in ("sad", "grief") else 3 if emo in ("smug", "mock") else 0) + (3 * math.sin(t * 2) * speak),
                  tilt_y=(14 if emo in ("sad", "grief") else 0))
        if ln["gesture"] == "head_down":
            st["tilt_y"] = 22; st["tilt"] = -6
        return st

    def _draw_props(self, c, sci, layer, t, hands, cam=None):
        """Scene props live in the world (layer = back|mid|front). Line props are drawn in screen space (cam given),
        so they always appear where the viewer is looking; attached ones are projected through the camera."""
        screen = cam is not None
        for p in self.scene_props[sci]:
            if screen == p["scene_level"] or (not screen and layer != p["layer"]):
                continue
            q = dict(p)
            wx, wy, hh = q["x"], q["y"], q["height"]
            attached = False
            if p.get("attach") and "." in p["attach"]:
                nm, part = p["attach"].split(".", 1)
                info = hands.get(nm)
                if info:
                    wx, wy = {"hand": info["hand"], "head": (info["x"], GY - 760 * info["sc"]),
                              "chest": (info["x"], GY - 480 * info["sc"]), "feet": (info["x"], GY)}.get(part, (info["x"], GY - 480 * info["sc"]))
                    attached = True
            if screen:
                z, cx, cy = cam
                if attached:
                    q["x"], q["y"] = W / 2 + (wx - cx) * z, H / 2 + (wy - cy) * z
                    q["height"] = hh * z
                else:
                    q["x"], q["y"] = wx, wy
                # fly targets given in screen fractions stay in screen space (already converted to px)
            else:
                q["x"], q["y"] = wx, wy
            st = propmod.state(q, t, None)
            if st is None:
                continue
            self.bank.draw(c, p["name"], st["x"], st["y"], q["height"], rot=st["rot"], alpha=st["alpha"], flip=p.get("flip", False),
                           sx=st["sx"], sy=st["sy"])

    def _new_scene(self, shot):
        return shot["li"] == 0 and shot["i"] > 0

    def _motion(self, ch, shot, t, is_spk):
        """Body acting: walk into new scenes, lunge when angry, hop when shocked, tremble when shouted at."""
        lt = t - shot["speak0"]
        emo, f = shot["line"]["emotion"], ch["facing"]
        dx = dy = walk = 0.0
        if self._new_scene(shot) and t - shot["t0"] < 0.6:
            k = ease((t - shot["t0"]) / 0.6)
            dx -= f * 430 * (1 - k)
            walk = 1 - k
            dy -= 14 * abs(math.sin((t - shot["t0"]) * 14)) * (1 - k)
        hot = emo in ("angry", "shout", "determined", "mock")
        if is_spk and hot:
            dx += f * 42 * ease(lt / 0.18)
        if is_spk and emo in ("shock", "fear") and 0 <= lt < 0.36:
            dy -= 55 * math.sin(math.pi * lt / 0.36)
        if not is_spk and (hot or shot["line"]["impact"]) and 0 <= lt < 0.8:
            dx += -f * 28 * ease(lt / 0.2) + 7 * math.sin(t * 58) * (1 - lt / 0.8)
        return dx, dy, walk

    def _emote(self, c, emo, x, head_y, facing, sc, t, lt):
        """Comic-style reaction symbol next to the head."""
        k = ease(lt / 0.22)
        if k <= 0:
            return
        pop = k * (1 + 0.25 * math.sin(math.pi * min(1.0, lt / 0.22)))
        ex, ey = x - facing * 148 * sc, head_y - 74 * sc
        c.save()
        c.translate(ex, ey)
        c.scale(pop * sc, pop * sc)
        if emo in ("angry", "determined"):
            pulse = 1 + 0.14 * math.sin(t * 11)
            c.scale(pulse, pulse)
            for a in (0, 90, 180, 270):
                c.save(); c.rotate(a)
                p = skia.Path(); p.moveTo(8, -34); p.quadTo(8, -8, 34, -8)
                c.drawPath(p, strokep((20, 16, 30), 17)); c.drawPath(p, strokep((235, 48, 48), 10))
                c.restore()
        elif emo in ("shock", "fear"):
            self.bank.draw(c, "exclaim", 0, 0, 112, rot=-facing * 14)
            for a in (-60, -20, 20):
                r = math.radians(a - 90)
                c.drawLine(math.cos(r) * 68, math.sin(r) * 68, math.cos(r) * 98, math.sin(r) * 98, strokep((20, 16, 30), 8))
        elif emo in ("sad", "grief"):
            drop = (lt * 0.9) % 1.0
            self.bank.draw(c, "tear", facing * 118, 96 + 130 * drop, 46, alpha=1 - drop * 0.6)
            self.bank.draw(c, "tear", 0, 6 + 20 * math.sin(t * 4), 54)
        elif emo in ("smug", "mock", "joy"):
            self.bank.draw(c, "sparkle", 0, 0, 74 + 14 * math.sin(t * 9), rot=t * 90)
        c.restore()

    def _speed_lines(self, c, lt, seed):
        r = np.random.default_rng(seed)
        a = int(170 * (1 - lt / 0.5))
        for _ in range(46):
            ang = r.uniform(0, 2 * math.pi)
            r0, r1 = r.uniform(620, 820), 1400
            ux, uy = math.cos(ang), math.sin(ang)
            path = skia.Path()
            path.moveTo(W / 2 + ux * r0, H / 2 + uy * r0)
            path.lineTo(W / 2 + ux * r1 - uy * 16, H / 2 + uy * r1 + ux * 16)
            path.lineTo(W / 2 + ux * r1 + uy * 16, H / 2 + uy * r1 - ux * 16)
            path.close()
            c.drawPath(path, fillp((255, 255, 255), a))

    def _cutaway(self, c, name, t, lt):
        """The key object of the story, huge, with turning light rays."""
        cx, cy = W / 2, 860
        c.drawRect(skia.Rect.MakeWH(W, H), fillp((14, 8, 30), 170))
        c.save(); c.translate(cx, cy); c.rotate(t * 16)
        for i in range(14):
            a0 = i * 2 * math.pi / 14
            path = skia.Path(); path.moveTo(0, 0)
            path.lineTo(math.cos(a0) * 1300, math.sin(a0) * 1300)
            path.lineTo(math.cos(a0 + 0.2) * 1300, math.sin(a0 + 0.2) * 1300)
            path.close()
            c.drawPath(path, fillp((255, 196, 80), 46))
        c.restore()
        c.drawCircle(cx, cy, 520, rad_paint(cx, cy, 520, [(255, 214, 120, 190), (255, 170, 60, 60), (255, 150, 40, 0)], [0, .5, 1]))
        k = ease(lt / 0.3)
        size = 560 * (k * (1 + 0.2 * math.sin(math.pi * min(1.0, lt / 0.3)))) * (1 + 0.08 * min(lt, 3.0) / 3.0)
        if size > 4:
            _, w, h = self.bank.pic(name)
            height = size if h >= w else size * h / w * 1.25
            self.bank.draw(c, name, cx, cy + 16 * math.sin(t * 2.4), height, rot=4 * math.sin(t * 1.7))
        r = np.random.default_rng(5)
        for i in range(16):
            px, py, ph = r.uniform(120, 960), r.uniform(430, 1290), r.uniform(0, 6.28)
            s = max(0.0, math.sin(t * 3.4 + ph))
            if s > 0.1:
                self.bank.draw(c, "sparkle", px, py, 62 * s)

    def frame(self, t, overlays=True):
        shot = next((s for s in self.shots if s["t0"] <= t < s["t1"]), self.shots[-1])
        sc = self.sb["scenes"][shot["scene"]]
        ln = shot["line"]
        c = self.surface.getCanvas()
        c.save()
        c.scale(self.S, self.S)
        z, cx, cy = self._camera(shot, t)
        c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-cx, -cy)
        flash = sc["flashback"]
        if flash:
            sep = [0.393, 0.769, 0.189, 0, 0.02, 0.349, 0.686, 0.168, 0, 0.01, 0.272, 0.534, 0.131, 0, 0, 0, 0, 0, 1, 0]
            pf = skia.Paint(); pf.setColorFilter(skia.ColorFilters.Matrix(sep))
            c.saveLayer(None, pf)
        sc["_env"].draw(c, t)
        hands, reacting = {}, []
        cut = ln.get("cutaway")
        self._draw_props(c, shot["scene"], "back", t, hands)
        order = sorted(sc["chars"], key=lambda ch: (ch["name"] == ln["speaker"], ch["x"]))
        for ch in ([] if cut else order):
            tn = self.chars[ch["name"]]
            is_spk = ch["name"] == ln["speaker"]
            st = self._char_state(ch["name"], shot, t, is_spk)
            x = ch["x"] * W
            dx, dy, walk = self._motion(ch, shot, t, is_spk)
            st["walk"] = walk
            x += dx
            sca = tn.s["scale"]
            hand = tn.draw(c, x, GY + dy, ch["facing"], st, t, prop_draw=self._hold_draw)
            reacting.append((st["emotion"], x, GY + dy - 728 * sca, ch["facing"], sca))
            hands[ch["name"]] = dict(x=x, sc=sca, hand=(x + ch["facing"] * sca * hand[0], GY + sca * hand[1]))
        self._draw_props(c, shot["scene"], "mid", t, hands)
        self._draw_props(c, shot["scene"], "front", t, hands)
        for emo, ex_, hy_, f_, sc_ in reacting:
            self._emote(c, emo, ex_, hy_, f_, sc_, t, t - shot["speak0"])
        if flash:
            c.restore()
        c.restore()
        c.save(); c.scale(self.S, self.S)
        if cut:
            self._cutaway(c, cut, t, t - shot["t0"])
        self._draw_props(c, shot["scene"], None, t, hands, cam=(z, cx, cy))
        lt_ = t - shot["speak0"]
        if 0 <= lt_ < 0.5 and (ln["impact"] or ln["emotion"] in ("shout", "angry")):
            self._speed_lines(c, lt_, shot["i"])
        if self._new_scene(shot) and t - shot["t0"] < 0.16:
            c.drawRect(skia.Rect.MakeWH(W, H), fillp((255, 250, 235), int(210 * (1 - (t - shot["t0"]) / 0.16))))
        c.restore()
        # screen-space: vignette + impact flash
        c.save(); c.scale(self.S, self.S)
        c.drawRect(skia.Rect.MakeWH(W, H), self.vignette)
        lt = t - shot["speak0"]
        if ln["impact"] and 0 <= lt < 0.22:
            c.drawRect(skia.Rect.MakeWH(W, H), fillp((255, 255, 255), int(190 * (1 - lt / 0.22))))
        c.restore()
        img = self.surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3].copy()
        if not overlays:
            return img
        s = self.S
        # captions + POV box (screen space, drawn at output scale)
        pov = self.pov
        if s != 1:
            pov = np.asarray(Image.fromarray(pov).resize((int(pov.shape[1] * s), int(pov.shape[0] * s)), Image.LANCZOS))
        blit(img, pov, self.RW / 2, 215 * s)
        if t > self.total - 1.9:
            k = min(1.0, (t - (self.total - 1.9)) / 0.25)
            ec = self.endcard
            if s != 1:
                ec = np.asarray(Image.fromarray(ec).resize((int(ec.shape[1] * s), int(ec.shape[0] * s)), Image.LANCZOS))
            blit(img, ec, self.RW / 2, (1560 + (1 - k) * 40) * s, k)
        if ln["speaker"] and shot["chunks"]:
            cur = None
            for ch, imgs in shot["chunks"]:
                if shot["words"][ch[0]][0] - 0.03 <= t:
                    cur = (ch, imgs)
            if cur and t < shot["t1"]:
                ch, imgs = cur
                k = 0
                for j, wi in enumerate(ch):
                    if shot["words"][wi][0] <= t:
                        k = j
                cap = imgs[k]
                if s != 1:
                    cap = np.asarray(Image.fromarray(cap).resize((int(cap.shape[1] * s), int(cap.shape[0] * s)), Image.LANCZOS))
                blit(img, cap, self.RW / 2, 1380 * s)
        return img

    def thumb_shot(self, path):
        """Hero close-up (clean, full-res, no captions) of the most dramatic line for the thumbnail."""
        lead = next(iter(self.sb["cast"]))
        best = max(self.shots, key=lambda s: (s["line"]["speaker"] != "Narrator") * ((2 if s["line"]["speaker"] == lead else 0) + 1 + s["line"]["tension"] + (1 if s["line"]["emotion"] in ("angry", "shout", "shock", "smug", "mock") else 0)))
        old = best["line"]["frame"]
        best["line"]["frame"] = "close"
        keep = (self.S, self.RW, self.RH, self.surface)
        self.S, self.RW, self.RH = 1.0, W, H
        self.surface = skia.Surface(W, H)
        try:
            img = self.frame(best["speak0"] + min(0.7, best["dur"] * 0.45), overlays=False)
        finally:
            self.S, self.RW, self.RH, self.surface = keep
            best["line"]["frame"] = old
        Image.fromarray(img).save(path, "JPEG", quality=95)
        return path

    # ------------------------------------------------------------------------------------------ audio
    def mix_audio(self, out_wav):
        SR = score.SR
        n = int(self.total * SR)
        voice = np.zeros(n, np.float32)
        for s, tt in zip(self.shots, self.tts):
            with wave.open(tt["path"], "rb") as wf:
                x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768.0
                if wf.getframerate() != SR:
                    x = np.interp(np.arange(int(len(x) * SR / wf.getframerate())) * wf.getframerate() / SR, np.arange(len(x)), x).astype(np.float32)
            a = int(s["speak0"] * SR)
            voice[a:a + len(x)] += x[:n - a]
        music = score.compose(self.total, self.curve, self.impacts)
        fx = score.sfx_track(self.sfx_events, self.total)
        # duck the music under speech (smoothed voice envelope)
        env = np.abs(voice)
        k = int(0.12 * SR)
        env = np.convolve(env, np.ones(k) / k, mode="same")
        env = np.clip(env / (np.percentile(env[env > 1e-4], 90) + 1e-6), 0, 1) if (env > 1e-4).any() else env
        env = np.convolve(env, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
        duck = 1.0 - 0.58 * np.clip(env * 1.4, 0, 1)
        vrms = float(np.sqrt((voice[np.abs(voice) > 0.01] ** 2).mean())) if (np.abs(voice) > 0.01).any() else 0.1
        mrms = float(np.sqrt((music ** 2).mean())) + 1e-9
        music = music * (vrms * 0.42 / mrms) * duck[None, :]
        frms = float(np.sqrt((fx ** 2).mean())) + 1e-9
        out = np.stack([voice, voice]) * 1.0 + music + fx * (vrms * 0.9 / max(frms, 0.02)) * 0.55
        out = np.tanh(out * 0.95) / np.tanh(0.95)
        out *= 0.92 / (np.abs(out).max() + 1e-9)
        score.write_wav(out_wav, out)
        return out_wav

    def render(self, out_mp4, workdir, progress=True):
        os.makedirs(workdir, exist_ok=True)
        wav = self.mix_audio(os.path.join(workdir, "mix.wav"))
        total = self.total
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.RW}x{self.RH}", "-r", str(FPS),
               "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-t", f"{total:.3f}",
               "-vf", "scale=1080:1920:flags=lanczos,format=yuv420p" if self.RW != 1080 else "format=yuv420p",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_mp4]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        nf = int(total * FPS)
        for k in range(nf):
            p.stdin.write(self.frame(k / FPS).tobytes())
            if progress and k % (FPS * 5) == 0:
                print(f"[render] {k / FPS:5.1f}s / {total:.1f}s", flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError("ffmpeg failed")
        return total


