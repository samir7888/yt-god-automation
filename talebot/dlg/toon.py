"""Big-head cartoon characters (reference look): googly eyes, stick limbs, lip-sync mouth, gesture-driven arms.

Local space: feet at (0, 0), +y down, character faces +x (we mirror the canvas for facing = -1).
Everything is parametrised by a small spec so the writer can 'build' any character.
"""
import math
import skia
from ..anim.skx import (OUT, hexrgb, shade, mix, fillp, strokep, lin_paint, rad_paint, blur_paint, poly, smooth,
                        outlined, oval, ease, ik)

GOLD = (236, 190, 70)
HR = 118                       # head radius
LEG, TORSO = 360, 215
HIP_Y, SH_Y = -LEG, -LEG - TORSO
HEAD_Y = SH_Y - 40 - HR
UPPER, FORE = 118, 118

HEADWEAR = ["none", "sun_crown", "kirita", "crown_tall", "turban", "jata", "topknot", "helmet", "hood"]
OUTFITS = ["armor", "bare", "robe", "kurta", "saree"]
HOLDS = ["none", "bow", "sword", "mace", "trident", "staff", "flute", "spear", "shield", "lotus", "chakra", "conch", "scroll"]
EXTRAS = ["moustache", "beard", "long_beard", "tilak", "third_eye", "fangs", "earrings", "garland", "cape", "feather",
          "sash", "armlets", "horns", "ash", "bindi", "snake"]
EMOTIONS = ["neutral", "angry", "sad", "smug", "shock", "joy", "fear", "determined", "calm", "grief", "mock"]
GESTURES = ["idle", "point", "raise_finger", "shrug", "fist", "hands_up", "pray", "chest", "spread", "hold", "head_down",
            "point_up", "clutch"]

# (lid slant deg, lid cover 0..1, brow slant deg, brow lift px, pupil r, mouth bias -1 frown..+1 smile)
EMO = {
    "neutral": (0, 0.06, 0, 0, 12, 0.1), "calm": (0, 0.20, 0, 0, 12, 0.35), "angry": (-16, 0.30, -26, 4, 11, -0.7),
    "sad": (14, 0.34, 24, 6, 12, -0.5), "grief": (16, 0.45, 28, 8, 11, -0.8), "smug": (0, 0.40, -8, -2, 12, 0.6),
    "shock": (0, 0.0, 0, 22, 7, 0.0), "joy": (0, 0.28, 8, 10, 12, 1.0), "fear": (6, 0.0, 14, 18, 8, -0.3),
    "determined": (-10, 0.26, -18, 2, 12, -0.1), "mock": (-6, 0.40, -14, 4, 12, 0.8),
}

# gesture -> (front hand, back hand) offsets from shoulder in local space, plus finger flag for the front hand
POSE = {
    "idle": ((34, 176), (-34, 176), None),
    "point": ((235, -8), (-36, 176), "point"),
    "point_up": ((150, -215), (-36, 176), "point"),
    "raise_finger": ((118, -168), (-36, 176), "point"),
    "shrug": ((150, 62), (-150, 62), None),
    "fist": ((105, 20), (-36, 176), "fist"),
    "hands_up": ((150, -150), (-150, -150), None),
    "pray": ((24, -30), (-24, -30), None),
    "chest": ((30, 46), (-36, 176), None),
    "clutch": ((28, 30), (-28, 30), "fist"),
    "spread": ((225, 20), (-225, 20), None),
    "hold": ((88, 92), (-34, 176), "fist"),
    "head_down": ((34, 176), (-34, 176), None),
}


def norm(spec):
    s = dict(spec or {})
    s["skin"] = hexrgb(s.get("skin"), (222, 168, 120))
    s["hair"] = hexrgb(s.get("hair"), (40, 28, 24))
    s["top"] = hexrgb(s.get("top"), (150, 60, 50))
    s["top2"] = hexrgb(s.get("top2"), (236, 190, 70))
    s["bottom"] = hexrgb(s.get("bottom"), (200, 40, 40))
    s["cape"] = hexrgb(s.get("cape"), (150, 30, 40))
    s["headwear"] = s.get("headwear") if s.get("headwear") in HEADWEAR else "none"
    s["outfit"] = s.get("outfit") if s.get("outfit") in OUTFITS else "kurta"
    s["holds"] = s.get("holds") if s.get("holds") in HOLDS else "none"
    s["extras"] = [e for e in (s.get("extras") or []) if e in EXTRAS]
    s["aura"] = hexrgb(s["aura"]) if s.get("aura") else None
    s["scale"] = max(0.7, min(1.4, float(s.get("scale", 1.0) or 1.0)))
    s["female"] = s.get("gender") == "female"
    return s


class Toon:
    def __init__(self, spec):
        self.s = norm(spec)

    # ------------------------------------------------------------------ pieces
    def _legs(self, c, t, walk=0.0):
        s = self.s
        skin = s["skin"]
        long_cloth = s["outfit"] in ("robe", "saree") or s["bottom_long"] if "bottom_long" in s else s["outfit"] in ("robe", "saree")
        if long_cloth:
            return
        for sx in (-1, 1):
            hip = (sx * 28, HIP_Y + 6)
            foot = (sx * 40 + sx * 14 * math.sin(t * 6) * walk, -6)
            c.drawLine(*hip, *foot, strokep(OUT, 20))
            c.drawLine(*hip, *foot, strokep(skin, 11))
            oval(c, foot[0] + 12, foot[1] - 2, 34, 15, shade(s["top"], 0.55), 4)

    def _lower(self, c):
        s = self.s
        b = s["bottom"]
        if s["outfit"] == "armor":                # short red/dark trunks like the reference warrior
            outlined(c, poly([(-70, HIP_Y - 12), (70, HIP_Y - 12), (84, HIP_Y + 100), (-84, HIP_Y + 100)]), b, 5)
            c.drawLine(-84, HIP_Y + 82, 84, HIP_Y + 82, strokep(GOLD, 8))
        elif s["outfit"] in ("bare", "kurta"):
            if s["outfit"] == "bare":             # long dhoti to the ankles
                outlined(c, poly([(-68, HIP_Y - 12), (68, HIP_Y - 12), (92, -22), (-92, -22)]), b, 5)
                c.drawLine(-92, -34, 92, -34, strokep(GOLD, 8))
                c.drawLine(0, HIP_Y, 0, -26, strokep(shade(b, 0.7), 4))
            else:
                outlined(c, poly([(-66, HIP_Y - 12), (66, HIP_Y - 12), (74, HIP_Y + 150), (-74, HIP_Y + 150)]), b, 5)
        elif s["outfit"] in ("robe", "saree"):
            outlined(c, poly([(-72, HIP_Y - 30), (72, HIP_Y - 30), (112, -8), (-112, -8)]), s["top"], 5)
            c.drawLine(-110, -22, 110, -22, strokep(s["top2"], 8))
            if s["outfit"] == "saree":
                c.drawPath(poly([(-72, HIP_Y - 30), (-20, HIP_Y - 30), (30, -8), (-112, -8)]), fillp(shade(s["top"], 0.85), 120))

    def _torso(self, c):
        s = self.s
        top, top2, skin = s["top"], s["top2"], s["skin"]
        shape = poly([(-76, SH_Y), (76, SH_Y), (66, HIP_Y), (-66, HIP_Y)])
        if s["outfit"] == "armor":
            if "cape" in s["extras"]:
                pass
            outlined(c, shape, top, 6)
            c.drawCircle(0, SH_Y + 92, 34, fillp(top2)); c.drawCircle(0, SH_Y + 92, 34, strokep(OUT, 5))
            c.drawCircle(0, SH_Y + 92, 15, fillp(mix(top2, (255, 255, 255), 0.4)))
            c.drawLine(-66, HIP_Y - 18, 66, HIP_Y - 18, strokep(top2, 8))
            for sx in (-1, 1):
                oval(c, sx * 78, SH_Y + 12, 34, 24, top2, 5)          # shoulder guards
        elif s["outfit"] == "bare":
            outlined(c, shape, skin, 6)
            c.drawPath(poly([(-76, SH_Y + 6), (-50, SH_Y), (66, HIP_Y - 6), (40, HIP_Y + 4)]), fillp(top2))
            c.drawPath(poly([(-76, SH_Y + 6), (-50, SH_Y), (66, HIP_Y - 6), (40, HIP_Y + 4)]), strokep(OUT, 4))
            c.drawLine(-66, HIP_Y - 10, 66, HIP_Y - 10, strokep(top, 14))
        elif s["outfit"] in ("robe", "saree"):
            outlined(c, shape, top, 6)
            c.drawLine(-76, SH_Y + 20, 40, HIP_Y - 10, strokep(top2, 12))
        else:
            outlined(c, shape, top, 6)
            c.drawLine(0, SH_Y, 0, HIP_Y, strokep(shade(top, 0.7), 4))
            c.drawLine(-66, HIP_Y - 10, 66, HIP_Y - 10, strokep(top2, 8))
        if "garland" in s["extras"] or s["outfit"] == "bare":                 # bead necklaces
            for k, col_ in enumerate(((250, 250, 250), (240, 90, 120), (90, 190, 230))):
                p = skia.Path(); p.moveTo(-34 + k * 4, SH_Y + 2); p.quadTo(0, SH_Y + 72 + k * 26, 34 - k * 4, SH_Y + 2)
                c.drawPath(p, strokep(OUT, 12)); c.drawPath(p, strokep(col_, 7))
        if "sash" in s["extras"]:
            c.drawLine(-70, SH_Y + 10, 54, HIP_Y - 4, strokep(OUT, 22)); c.drawLine(-70, SH_Y + 10, 54, HIP_Y - 4, strokep(top2, 15))

    def _cape(self, c, t, mood):
        s = self.s
        if "cape" not in s["extras"]:
            return
        sw = 10 * math.sin(t * 2.3) + mood * 12 * math.sin(t * 7)
        p = smooth([(-70, SH_Y + 6), (70, SH_Y + 6), (96 + sw, HIP_Y + 140), (60 + sw, -70), (-60 + sw, -30), (-96 + sw, HIP_Y + 140)])
        outlined(c, p, s["cape"], 6)

    def _arm(self, c, sign, hand, finger, holds, t):
        s = self.s
        sh = (sign * 70, SH_Y + 16)
        tgt = (sh[0] + hand[0] * (1 if sign > 0 else 1), sh[1] + hand[1])
        # clamp reach
        dx, dy = tgt[0] - sh[0], tgt[1] - sh[1]
        d = math.hypot(dx, dy)
        reach = UPPER + FORE - 6
        if d > reach:
            tgt = (sh[0] + dx * reach / d, sh[1] + dy * reach / d)
        el = ik(sh, tgt, UPPER, FORE, "down" if tgt[1] > sh[1] - 40 else "up")
        elbow = el[0] if isinstance(el, (tuple, list)) and isinstance(el[0], (tuple, list)) else el
        skin, sleeve = s["skin"], (s["top"] if s["outfit"] in ("robe", "kurta", "saree") else s["skin"])
        c.drawLine(*sh, *elbow, strokep(OUT, 20)); c.drawLine(*elbow, *tgt, strokep(OUT, 20))
        c.drawLine(*sh, *elbow, strokep(sleeve, 12)); c.drawLine(*elbow, *tgt, strokep(skin, 12))
        if "armlets" in s["extras"] or s["outfit"] in ("armor", "bare"):
            mx, my = (sh[0] + elbow[0]) / 2, (sh[1] + elbow[1]) / 2
            c.drawCircle(mx, my, 9, strokep(GOLD, 5))
        # hand + optional pointing finger / fist
        if finger == "point":
            ang = math.atan2(tgt[1] - elbow[1], tgt[0] - elbow[0])
            c.drawLine(tgt[0], tgt[1], tgt[0] + math.cos(ang) * 52, tgt[1] + math.sin(ang) * 52, strokep(OUT, 17))
            c.drawLine(tgt[0], tgt[1], tgt[0] + math.cos(ang) * 52, tgt[1] + math.sin(ang) * 52, strokep(skin, 9))
        c.drawCircle(*tgt, 17 if finger == "fist" else 15, fillp(skin)); c.drawCircle(*tgt, 17 if finger == "fist" else 15, strokep(OUT, 5))
        return tgt

    # ------------------------------------------------------------------ head
    def _headwear_back(self, c):
        s = self.s
        h = s["headwear"]
        if h in ("jata", "topknot"):
            c.drawCircle(0, HEAD_Y - HR - 22, 42, fillp(s["hair"])); c.drawCircle(0, HEAD_Y - HR - 22, 42, strokep(OUT, 5))
        if s["female"] or s["hair"] and "long_hair" in s["extras"]:
            pass
        # hair mass behind the head
        if h not in ("helmet", "turban"):
            hs = smooth([(-HR - 12, HEAD_Y), (-HR - 8, HEAD_Y - 80), (0, HEAD_Y - HR - 14), (HR + 8, HEAD_Y - 80), (HR + 12, HEAD_Y)])
            outlined(c, hs, s["hair"], 6)
            if s["female"]:
                outlined(c, poly([(-HR - 14, HEAD_Y - 10), (HR + 14, HEAD_Y - 10), (HR + 4, HEAD_Y + 190), (-HR - 4, HEAD_Y + 190)]), s["hair"], 6)

    def _headwear_front(self, c, t):
        s = self.s
        h = s["headwear"]
        top = HEAD_Y - HR
        if h == "sun_crown":
            outlined(c, poly([(-70, top + 20), (70, top + 20), (62, top - 76), (-62, top - 76)]), GOLD, 6)
            c.drawLine(-70, top + 4, 70, top + 4, strokep(shade(GOLD, 0.7), 6))
            c.drawCircle(0, top - 28, 21, fillp((240, 120, 40))); c.drawCircle(0, top - 28, 21, strokep(OUT, 4))
            for k in range(8):
                a = k * math.pi / 4
                c.drawLine(math.cos(a) * 24, top - 28 + math.sin(a) * 24, math.cos(a) * 34, top - 28 + math.sin(a) * 34, strokep((240, 120, 40), 4))
        elif h == "kirita":
            outlined(c, poly([(-84, top + 30), (-62, top - 62), (-30, top - 20), (0, top - 104), (30, top - 20), (62, top - 62), (84, top + 30)]), GOLD, 6)
            c.drawLine(-84, top + 20, 84, top + 20, strokep(shade(GOLD, 0.7), 8))
            for x in (-48, 0, 48):
                c.drawCircle(x, top + 6, 9, fillp((220, 40, 70))); c.drawCircle(x, top + 6, 9, strokep(OUT, 3))
        elif h == "crown_tall":
            outlined(c, poly([(-76, top + 30), (-70, top - 54), (-38, top - 14), (-22, top - 110), (0, top - 40), (22, top - 110), (38, top - 14), (70, top - 54), (76, top + 30)]), GOLD, 6)
            for x, y in ((-22, top - 108), (22, top - 108), (0, top - 40)):
                c.drawCircle(x, y, 9, fillp((80, 170, 240))); c.drawCircle(x, y, 9, strokep(OUT, 3))
            c.drawLine(-76, top + 22, 76, top + 22, strokep(shade(GOLD, 0.7), 8))
        elif h == "turban":
            outlined(c, smooth([(-HR, HEAD_Y - 18), (-HR + 14, top - 36), (0, top - 70), (HR - 14, top - 36), (HR, HEAD_Y - 18), (0, HEAD_Y - 70)]), s["top"], 6)
            c.drawLine(-HR + 8, HEAD_Y - 50, HR - 8, HEAD_Y - 78, strokep(s["top2"], 8))
        elif h == "helmet":
            outlined(c, smooth([(-HR - 6, HEAD_Y - 8), (-HR + 8, top - 26), (0, top - 64), (HR - 8, top - 26), (HR + 6, HEAD_Y - 8), (0, HEAD_Y - 66)]), (150, 150, 165), 6)
        elif h == "jata":
            c.drawPath(smooth([(-HR + 10, HEAD_Y - 40), (-30, top - 4), (30, top - 4), (HR - 10, HEAD_Y - 40), (0, HEAD_Y - 78)]), fillp(s["hair"]))
            for k in range(-2, 3):
                c.drawLine(k * 24, top + 2, k * 30, HEAD_Y - 40, strokep(shade(s["hair"], 1.6), 4))
        elif h == "hood":
            outlined(c, smooth([(-HR - 14, HEAD_Y + 60), (-HR, top - 20), (0, top - 70), (HR, top - 20), (HR + 14, HEAD_Y + 60), (0, HEAD_Y - 52)]), s["top"], 6)
        if "feather" in s["extras"]:
            p = skia.Path(); p.moveTo(60, top - 10); p.quadTo(100, top - 100, 70, top - 170)
            c.drawPath(p, strokep(OUT, 9)); c.drawPath(p, strokep((60, 130, 80), 5))
            c.drawCircle(70, top - 170, 14, fillp((40, 120, 200))); c.drawCircle(70, top - 170, 14, strokep(OUT, 4))
            c.drawCircle(70, top - 170, 6, fillp((90, 200, 170)))

    def _face(self, c, st, t):
        s = self.s
        skin = s["skin"]
        emo = EMO.get(st.get("emotion", "neutral"), EMO["neutral"])
        lid_slant, lid_cover, brow_slant, brow_lift, pup_r, smile = emo
        look = max(-1.0, min(1.0, st.get("look", 0.0)))
        c.save()
        c.translate(look * 10, 0)                                    # whole face shifts a little toward who they look at
        outlined(c, skia.Path().addCircle(0, HEAD_Y, HR), skin, 6)
        # ears + earrings
        for sx in (-1, 1):
            oval(c, sx * (HR + 2), HEAD_Y + 12, 17, 24, skin, 5)
            if "earrings" in s["extras"] or s["outfit"] in ("armor", "bare") or s["female"]:
                c.drawCircle(sx * (HR + 6), HEAD_Y + 44, 13, strokep(OUT, 9)); c.drawCircle(sx * (HR + 6), HEAD_Y + 44, 13, strokep(GOLD, 5))
        # cheeks
        for sx in (-1, 1):
            oval(c, sx * 66, HEAD_Y + 46, 18, 11, mix(skin, (235, 90, 90), 0.5), 0, alpha=90)
        blink = st.get("blink", 0.0)
        for sx in (-1, 1):
            ex, ey = sx * 44, HEAD_Y - 6
            c.drawCircle(ex, ey, 34, fillp((255, 255, 255))); c.drawCircle(ex, ey, 34, strokep(OUT, 6))
            pr = pup_r * (1.15 if st.get("speak", 0) > 0.6 and st.get("emotion") == "angry" else 1.0)
            px, py = ex + look * 13, ey + 2 + st.get("pup_dy", 0) * 8
            c.drawCircle(px, py, pr, fillp(OUT)); c.drawCircle(px - pr * 0.3, py - pr * 0.35, pr * 0.28, fillp((255, 255, 255)))
            cover = max(lid_cover, blink)
            if cover > 0.01:
                c.save()
                clip = skia.Path().addCircle(ex, ey, 33)
                c.clipPath(clip, skia.ClipOp.kIntersect, True)
                slant = lid_slant * (-sx)
                ytop = ey - 36 + cover * 70
                lid = poly([(ex - 40, ytop - slant * 0.5 - 4), (ex + 40, ytop + slant * 0.5 - 4), (ex + 40, ey - 50), (ex - 40, ey - 50)])
                c.drawPath(lid, fillp(skin)); c.drawLine(ex - 40, ytop - slant * 0.5 - 4, ex + 40, ytop + slant * 0.5 - 4, strokep(OUT, 6))
                c.restore()
            # eyebrows
            by = ey - 48 - brow_lift
            ang = math.radians(brow_slant * -sx)
            c.drawLine(ex - math.cos(ang) * 26, by + math.sin(ang) * 26, ex + math.cos(ang) * 26, by - math.sin(ang) * 26,
                       strokep(s["hair"] if sum(s["hair"]) > 120 else OUT, 9))
        # nose hint
        p = skia.Path(); p.moveTo(2, HEAD_Y + 20); p.quadTo(14, HEAD_Y + 34, 2, HEAD_Y + 40)
        c.drawPath(p, strokep(shade(skin, 0.65), 4))
        self._mouth(c, st, smile)
        self._face_extras(c, st)
        c.restore()

    def _mouth(self, c, st, smile):
        y = HEAD_Y + 78
        m = st.get("speak", 0.0)
        if m < 0.12:
            p = skia.Path(); p.moveTo(-26, y); p.quadTo(0, y + 26 * smile, 26, y)
            c.drawPath(p, strokep(OUT, 7))
            return
        w = 20 + 16 * m
        h = 8 + 36 * m
        path = skia.Path(); path.moveTo(-w, y - 2); path.quadTo(0, y - 10 + 18 * smile * (1 - m), w, y - 2)
        path.quadTo(0, y + h * 1.7, -w, y - 2)
        c.drawPath(path, fillp((70, 22, 30))); c.drawPath(path, strokep(OUT, 6))
        if m > 0.55:
            c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
            oval(c, 0, y + h * 0.85, w * 0.6, h * 0.4, (220, 90, 100), 0)
            c.drawRect(skia.Rect.MakeLTRB(-w, y - 4, w, y + 7), fillp((250, 250, 250)))
            c.restore()

    def _face_extras(self, c, st):
        s = self.s
        ex = s["extras"]
        y = HEAD_Y + 62
        if "moustache" in ex:
            for sx in (-1, 1):
                p = skia.Path(); p.moveTo(0, y - 6); p.cubicTo(sx * 20, y - 22, sx * 52, y - 12, sx * 66, y + 6)
                c.drawPath(p, strokep(OUT, 12)); c.drawPath(p, strokep(shade(s["hair"], 1.2), 7))
        if "beard" in ex or "long_beard" in ex:
            ln = 150 if "long_beard" in ex else 70
            col_ = mix(s["hair"], (240, 240, 240), 0.55) if "long_beard" in ex else s["hair"]
            outlined(c, smooth([(-86, y - 30), (-60, y + ln * 0.6), (0, y + ln), (60, y + ln * 0.6), (86, y - 30), (0, y - 14)]), col_, 6)
            self._mouth(c, st, 0.3)
        if "tilak" in ex:
            c.drawLine(0, HEAD_Y - 78, 0, HEAD_Y - 52, strokep((220, 50, 50), 8)); c.drawLine(-14, HEAD_Y - 82, 14, HEAD_Y - 82, strokep((250, 245, 235), 4))
        if "bindi" in ex or s["female"]:
            c.drawCircle(0, HEAD_Y - 62, 7, fillp((200, 30, 50)))
        if "third_eye" in ex:
            oval(c, 0, HEAD_Y - 66, 7, 14, (255, 255, 255), 3); c.drawCircle(0, HEAD_Y - 66, 4, fillp((200, 30, 50)))
        if "fangs" in ex:
            for sx in (-1, 1):
                c.drawPath(poly([(sx * 16, y + 4), (sx * 26, y + 4), (sx * 21, y + 24)]), fillp((255, 255, 255)))
        if "ash" in ex:
            for k in range(3):
                c.drawLine(-30, HEAD_Y - 90 + k * 9, 30, HEAD_Y - 90 + k * 9, strokep((240, 240, 235), 4))
        if "horns" in ex:
            for sx in (-1, 1):
                c.drawPath(poly([(sx * 60, HEAD_Y - HR + 14), (sx * 98, HEAD_Y - HR - 70), (sx * 36, HEAD_Y - HR + 4)]), fillp((240, 230, 210)))

    # ------------------------------------------------------------------ whole character
    def draw(self, c, x, gy, facing, st, t, prop_draw=None):
        """st: emotion, speak(0..1), look(-1..1), gesture, gprog(0..1 within the gesture), blink, bob, tilt, mood."""
        s = self.s
        sc = s["scale"]
        c.save()
        c.translate(x, gy)
        c.scale(sc * (1 if facing >= 0 else -1), sc)
        if s["aura"]:
            c.drawCircle(0, HEAD_Y + 120, 330, rad_paint(0, HEAD_Y + 120, 330, [(*s["aura"], 150), (*s["aura"], 50), (*s["aura"], 0)], [0, .55, 1]))
        # ground shadow
        oval(c, 0, 4, 120, 20, (0, 0, 0), 0, alpha=60)
        bob = st.get("bob", 0.0)
        c.translate(0, bob)
        self._cape(c, t, st.get("mood", 0.0))
        self._legs(c, t, st.get("walk", 0.0))
        self._lower(c)
        # back arm first
        g = POSE.get(st.get("gesture", "idle"), POSE["idle"])
        k = ease(min(1.0, st.get("gprog", 1.0) * 3.0))
        idle = POSE["idle"]
        sway = math.sin(t * 1.7) * 6
        fh = (idle[0][0] + (g[0][0] - idle[0][0]) * k + sway, idle[0][1] + (g[0][1] - idle[0][1]) * k + math.sin(t * 2.1) * 5)
        bh = (idle[1][0] + (g[1][0] - idle[1][0]) * k - sway, idle[1][1] + (g[1][1] - idle[1][1]) * k)
        wob = st.get("speak", 0.0) * 14 * math.sin(t * 9)
        fh = (fh[0], fh[1] + wob)
        self._arm(c, -1, bh, None, None, t)
        self._torso(c)
        c.save()
        c.translate(0, st.get("tilt_y", 0))
        c.translate(st.get("tilt_x", 0), 0)
        c.rotate(st.get("tilt", 0.0), 0, HEAD_Y + HR)
        self._headwear_back(c)
        # neck
        c.drawRect(skia.Rect.MakeLTRB(-26, SH_Y - 52, 26, SH_Y + 4), fillp(s["skin"])); c.drawRect(skia.Rect.MakeLTRB(-26, SH_Y - 52, 26, SH_Y + 4), strokep(OUT, 5))
        self._face(c, st, t)
        self._headwear_front(c, t)
        c.restore()
        hand = self._arm(c, 1, fh, g[2], s["holds"], t)
        if s["holds"] != "none" and prop_draw:
            prop_draw(c, s["holds"], hand, st.get("gesture", "idle"))
        c.restore()
        return hand
