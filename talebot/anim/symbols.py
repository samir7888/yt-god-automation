"""Glowing gold medallions with a simple icon (the 'ring of avatars' look of the reference Short).
Used for abstract beats: boon, curse, time, question, power... so scenes without actors still look designed."""
import math
import skia
from .skx import fillp, strokep, rad_paint, blur_paint, poly, smooth, ease

GOLD = (236, 190, 84)
PALE = (255, 236, 170)
SYMBOLS = ["chakra", "trident", "lotus", "conch", "mace", "sun", "moon", "fire", "bolt", "om", "question",
           "skull", "crown", "hourglass", "eye", "fish", "turtle", "bow", "mountain", "sword"]


def _stroke(c, path, w=14, col=GOLD):
    c.drawPath(path, strokep(col, w))


def _fill(c, path, col=GOLD):
    c.drawPath(path, fillp(col))


def _icon(c, name, r, t):
    s = r / 100.0
    c.save()
    c.scale(s, s)                      # icons are drawn in a 100-unit radius space
    if name == "chakra":
        c.rotate(t * 40)
        c.drawCircle(0, 0, 62, strokep(GOLD, 11)); c.drawCircle(0, 0, 14, fillp(GOLD))
        for k in range(12):
            a = k * math.pi / 6
            c.drawLine(math.cos(a) * 14, math.sin(a) * 14, math.cos(a) * 62, math.sin(a) * 62, strokep(GOLD, 7))
            c.drawPath(poly([(math.cos(a - .1) * 62, math.sin(a - .1) * 62), (math.cos(a) * 88, math.sin(a) * 88),
                             (math.cos(a + .1) * 62, math.sin(a + .1) * 62)]), fillp(GOLD))
    elif name == "trident":
        c.drawLine(0, -10, 0, 82, strokep(GOLD, 11))
        p = skia.Path(); p.moveTo(-44, -62); p.lineTo(-44, -14); p.quadTo(-44, 14, 0, 14); p.quadTo(44, 14, 44, -14); p.lineTo(44, -62)
        _stroke(c, p, 11)
        for x in (-44, 0, 44):
            _fill(c, poly([(x - 11, -50 if x else -70), (x, -88 if x else -96), (x + 11, -50 if x else -70)]))
        c.drawLine(0, 14, 0, -70, strokep(GOLD, 11))
    elif name == "lotus":
        for ang, ln in ((-62, 66), (62, 66), (-32, 80), (32, 80), (0, 92)):
            c.save(); c.translate(0, 56); c.rotate(ang)
            _fill(c, smooth([(0, 0), (-22, -ln * .5), (0, -ln), (22, -ln * .5)]), GOLD if ang else PALE)
            c.restore()
        c.drawOval(skia.Rect.MakeLTRB(-70, 52, 70, 74), fillp(GOLD))
    elif name == "conch":
        c.rotate(-30)
        _fill(c, smooth([(-60, 20), (-30, -50), (30, -66), (70, -10), (40, 56), (-20, 66)]))
        p = skia.Path(); p.moveTo(-34, 26); p.quadTo(-6, -30, 34, -4); p.quadTo(14, 28, -14, 30)
        _stroke(c, p, 7, (120, 80, 20))
        _fill(c, poly([(60, -20), (96, -44), (88, 0)]))
    elif name == "mace":
        c.rotate(35)
        c.drawLine(0, 20, 0, 92, strokep(GOLD, 13))
        c.drawCircle(0, -26, 44, fillp(GOLD))
        for k in range(8):
            a = k * math.pi / 4
            _fill(c, poly([(math.cos(a - .25) * 44, -26 + math.sin(a - .25) * 44), (math.cos(a) * 62, -26 + math.sin(a) * 62),
                           (math.cos(a + .25) * 44, -26 + math.sin(a + .25) * 44)]))
    elif name == "sun":
        c.rotate(t * 20)
        c.drawCircle(0, 0, 38, fillp(PALE))
        for k in range(16):
            a = k * math.pi / 8
            r2 = 84 if k % 2 == 0 else 66
            _fill(c, poly([(math.cos(a - .12) * 50, math.sin(a - .12) * 50), (math.cos(a) * r2, math.sin(a) * r2),
                           (math.cos(a + .12) * 50, math.sin(a + .12) * 50)]))
    elif name == "moon":
        c.drawCircle(-8, 0, 66, fillp(PALE))
        c.drawCircle(22, -12, 56, fillp((12, 16, 36)))
    elif name == "fire":
        _fill(c, smooth([(0, -92), (34, -34), (52, 20), (30, 70), (0, 84), (-30, 70), (-52, 20), (-30, -20), (-10, -40)]), (255, 150, 40))
        _fill(c, smooth([(0, -30), (20, 10), (24, 46), (0, 68), (-24, 46), (-18, 6)]), (255, 226, 120))
    elif name == "bolt":
        _fill(c, poly([(14, -92), (-44, 8), (-6, 8), (-22, 92), (50, -22), (8, -22)]), PALE)
    elif name == "om":
        f = _om_font()
        if f:
            tb = skia.TextBlob.MakeFromString("ॐ", f)
            b = f.measureText("ॐ")
            c.drawTextBlob(tb, -b / 2, 40, fillp(GOLD))
        else:
            c.drawCircle(0, 0, 50, strokep(GOLD, 12))
    elif name == "question":
        p = skia.Path(); p.moveTo(-36, -44); p.cubicTo(-36, -94, 40, -94, 40, -44); p.cubicTo(40, -12, 0, -14, 0, 24)
        _stroke(c, p, 16); c.drawCircle(0, 62, 11, fillp(GOLD))
    elif name == "skull":
        c.drawCircle(0, -10, 56, fillp(PALE)); _fill(c, poly([(-30, 30), (30, 30), (24, 74), (-24, 74)]), PALE)
        for x in (-22, 22):
            c.drawCircle(x, -8, 14, fillp((20, 14, 30)))
        _fill(c, poly([(0, 14), (-7, 30), (7, 30)]), (20, 14, 30))
    elif name == "crown":
        _fill(c, poly([(-74, 46), (-74, -34), (-38, 6), (0, -62), (38, 6), (74, -34), (74, 46)]))
        c.drawRect(skia.Rect.MakeLTRB(-74, 46, 74, 66), fillp(PALE))
        for x in (-74, 0, 74):
            c.drawCircle(x, -40 if x else -70, 9, fillp(PALE))
    elif name == "hourglass":
        _stroke(c, poly([(-52, -78), (52, -78), (-52, 78), (52, 78)]), 12)
        _fill(c, poly([(-30, -62), (30, -62), (0, -10)]), PALE); _fill(c, poly([(-36, 70), (36, 70), (0, 30)]), PALE)
    elif name == "eye":
        p = skia.Path(); p.moveTo(-86, 0); p.quadTo(0, -86, 86, 0); p.quadTo(0, 86, -86, 0)
        _stroke(c, p, 12); c.drawCircle(0, 0, 30, fillp(PALE)); c.drawCircle(0, 0, 13, fillp((20, 14, 30)))
    elif name == "fish":
        _fill(c, smooth([(-70, 0), (-20, -44), (46, -26), (60, 0), (46, 26), (-20, 44)]))
        _fill(c, poly([(52, 0), (92, -34), (92, 34)])); c.drawCircle(-38, -8, 7, fillp((20, 14, 30)))
        _fill(c, poly([(-70, -2), (-96, -22), (-84, 2)]))
    elif name == "turtle":
        _fill(c, smooth([(-72, 24), (-60, -30), (0, -58), (60, -30), (72, 24)]))
        c.drawRect(skia.Rect.MakeLTRB(-76, 22, 76, 38), fillp(PALE))
        c.drawCircle(90, 10, 16, fillp(GOLD))
        for x in (-40, 0, 40):
            c.drawLine(x, -44, x, 20, strokep((120, 80, 20), 5))
    elif name == "bow":
        p = skia.Path(); p.moveTo(-30, -88); p.quadTo(80, 0, -30, 88)
        _stroke(c, p, 12); c.drawLine(-30, -88, -30, 88, strokep(PALE, 4))
        c.drawLine(-70, 0, 78, 0, strokep(GOLD, 7)); _fill(c, poly([(78, -12), (100, 0), (78, 12)]))
    elif name == "mountain":
        _fill(c, poly([(-92, 62), (-30, -50), (6, 10), (34, -26), (92, 62)]))
        _fill(c, poly([(-44, -22), (-30, -50), (-16, -22), (-30, -30)]), (255, 250, 240))
    elif name == "sword":
        c.rotate(40)
        _fill(c, poly([(-9, 62), (-9, -76), (0, -94), (9, -76), (9, 62)]), PALE)
        c.drawRect(skia.Rect.MakeLTRB(-36, 58, 36, 72), fillp(GOLD)); c.drawRect(skia.Rect.MakeLTRB(-7, 72, 7, 100), fillp(GOLD))
    c.restore()


_OM = {}


def _om_font():
    if "f" not in _OM:
        import os
        _OM["f"] = None
        for p in (os.environ.get("CAPTION_FONT", ""), "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
                  "fonts/NotoSansDevanagari-Bold.ttf"):
            if p and os.path.exists(p):
                tf = skia.Typeface.MakeFromFile(p)
                if tf:
                    _OM["f"] = skia.Font(tf, 120)
                    break
    return _OM["f"]


def draw(c, name, cx, cy, r, lt, pop_at=0.0, icon_dy=0.0, icon_k=0.62):
    """Medallion with pop-in (overshoot), slow spin of the spiky ring and a soft glow."""
    p = ease((lt - pop_at) / 0.45)
    if p <= 0 or name not in SYMBOLS:
        return
    over = 1 + 0.12 * math.sin(min(1.0, (lt - pop_at) / 0.45) * math.pi)
    k = p * over
    R = r * k
    pulse = 1 + 0.04 * math.sin(lt * 3)
    c.save(); c.translate(cx, cy)
    c.drawCircle(0, 0, R * 1.9 * pulse, rad_paint(0, 0, R * 1.9 * pulse, [(255, 200, 90, 120), (255, 180, 60, 40), (255, 160, 40, 0)], [0, .5, 1]))
    c.save(); c.rotate(lt * 12)
    pts = []
    n = 36
    for i in range(n * 2):
        a = i * math.pi / n
        rr = R * (1.22 if i % 2 == 0 else 1.06)
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    c.drawPath(poly(pts), fillp(GOLD))
    c.restore()
    c.drawCircle(0, 0, R * 1.02, rad_paint(0, 0, R, [(58, 40, 30, 240), (34, 24, 30, 245)], [0, 1]))
    c.drawCircle(0, 0, R * 0.92, strokep((240, 200, 120), max(2.0, R * 0.025), 200))
    c.translate(0, R * icon_dy)
    _icon(c, name, R * icon_k, lt)
    c.restore()
