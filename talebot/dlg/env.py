"""Layered, time-of-day lit environments (parallax-free, camera does the work) + particles."""
import math, random
import skia
from ..anim.skx import fillp, strokep, lin_paint, rad_paint, blur_paint, poly, smooth, mix, shade

W, H = 1080, 1920
HORIZON = 1020
GY = 1500          # feet line for characters

KINDS = ["battlefield", "palace", "forest", "river", "heaven", "camp", "hermitage", "dark", "arena"]
TIMES = ["dawn", "day", "dusk", "night", "storm", "gold"]
FX = ["embers", "dust", "petals", "sparks", "snow", "ash", "rays", "fog", "smoke", "birds"]

# sky top, sky mid, sky horizon, ground far, ground near, sun colour, sun glow alpha
PAL = {
    "dawn":  ((246, 170, 150), (255, 206, 160), (255, 232, 190), (206, 158, 120), (150, 104, 80), (255, 226, 160)),
    "day":   ((90, 160, 232), (160, 208, 245), (232, 242, 250), (196, 170, 120), (140, 114, 80), (255, 252, 230)),
    "dusk":  ((226, 128, 84), (246, 168, 104), (252, 204, 138), (214, 150, 96), (150, 96, 60), (255, 214, 140)),
    "night": ((10, 16, 42), (26, 34, 78), (62, 66, 118), (52, 50, 76), (26, 24, 44), (236, 240, 255)),
    "storm": ((44, 34, 52), (88, 56, 62), (150, 88, 76), (96, 64, 56), (56, 36, 36), (255, 150, 100)),
    "gold":  ((255, 206, 112), (255, 228, 160), (255, 244, 208), (246, 214, 150), (214, 170, 100), (255, 250, 220)),
}
INTERIOR = {"palace", "arena"}


def _rng(seed, k):
    return random.Random(seed * 1000 + k)


def _grad_rect(c, x0, y0, x1, y1, cols, pos=None):
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), lin_paint(0, y0, 0, y1, cols, pos))


def _blob(c, x, y, r, col, a, blur=0):
    p = fillp(col, a)
    if blur:
        p = blur_paint(col, blur, a)
    c.drawCircle(x, y, r, p)


class Env:
    def __init__(self, kind="battlefield", time="dusk", fx=None, seed=1):
        self.kind = kind if kind in KINDS else "battlefield"
        self.time = time if time in PAL else "dusk"
        self.fx = [f for f in (fx or []) if f in FX]
        self.seed = seed
        self.pal = PAL[self.time]

    # ---------------------------------------------------------------- sky + sun
    def _sky(self, c, t, y1=HORIZON + 120):
        top, mid, hor = self.pal[0], self.pal[1], self.pal[2]
        _grad_rect(c, -200, -200, W + 200, y1, [top, mid, hor], [0, .55, 1])
        sun = self.pal[5]
        if self.time == "night":
            r = _rng(self.seed, 1)
            for _ in range(70):
                x, y, s = r.uniform(0, W), r.uniform(0, HORIZON - 120), r.uniform(1.2, 3.6)
                a = 120 + 110 * math.sin(t * r.uniform(1, 3) + x)
                c.drawCircle(x, y, s, fillp((255, 255, 255), max(40, min(255, int(a)))))
            sx, sy, sr = 790, 360, 62
            c.drawCircle(sx, sy, sr * 3.6, rad_paint(sx, sy, sr * 3.6, [(*sun, 90), (*sun, 0)]))
            c.drawCircle(sx, sy, sr, fillp((246, 246, 235)))
            c.drawCircle(sx + 22, sy - 10, sr * 0.88, fillp(mix(self.pal[1], self.pal[0], 0.4)))
            return
        sx, sy = {"dawn": (270, 930), "day": (800, 330), "dusk": (780, 800), "storm": (800, 700), "gold": (540, 520)}.get(self.time, (780, 800))
        sr = 120 if self.time in ("dusk", "dawn") else 84
        c.drawCircle(sx, sy, sr * 4.4, rad_paint(sx, sy, sr * 4.4, [(*sun, 150), (*sun, 56), (*sun, 0)], [0, .4, 1]))
        c.drawCircle(sx, sy, sr, fillp(mix(sun, (255, 255, 255), 0.55)))
        self.sun = (sx, sy)

    def _smoke(self, c, t, n=6, col=(150, 120, 96), a=120):
        r = _rng(self.seed, 7)
        for i in range(n):
            bx = r.uniform(-80, W + 80)
            for k in range(7):
                ph = (t * 0.045 + k * 0.17 + i * 0.31) % 1.0
                y = HORIZON + 40 - ph * 1100
                rr = 70 + 120 * ph + 16 * k
                x = bx + 70 * math.sin(ph * 5 + i) + 40 * k * (1 if i % 2 else -1) * ph
                c.drawCircle(x, y, rr, blur_paint(col, 34, int(a * (1 - ph) * 0.9)))

    def _army(self, c, t, y, scale=1.0, dark=0.45):
        r = _rng(self.seed, 3)
        col = shade(self.pal[3], dark)
        x = -30
        while x < W + 30:
            h = r.uniform(30, 52) * scale
            c.drawRect(skia.Rect.MakeLTRB(x, y - h, x + 9 * scale, y), fillp(col))
            c.drawCircle(x + 4.5 * scale, y - h - 5 * scale, 5 * scale, fillp(col))
            if r.random() < 0.55:
                c.drawLine(x + 11 * scale, y - h - 18 * scale, x + 11 * scale, y, strokep(col, 2.2 * scale))
            if r.random() < 0.06:                                     # a banner
                bh = 90 * scale
                c.drawLine(x, y - bh, x, y, strokep(col, 3))
                w = 22 * math.sin(t * 3 + x * 0.1)
                c.drawPath(poly([(x, y - bh), (x + 34 + w, y - bh + 11), (x, y - bh + 24)]), fillp((190, 50, 40)))
            x += r.uniform(9, 17) * scale

    def _ground(self, c, y0=HORIZON, y1=H + 100, near=None, far=None):
        far = far or self.pal[3]
        near = near or self.pal[4]
        _grad_rect(c, -200, y0, W + 200, y1, [far, mix(far, near, .6), near], [0, .45, 1])

    def _dunes(self, c, y, amp, col, seed):
        r = _rng(self.seed, seed)
        pts = [(-200, H + 200)]
        for i in range(0, 14):
            pts.append((-200 + i * 120, y + r.uniform(-amp, amp)))
        pts.append((W + 200, H + 200))
        c.drawPath(smooth(pts), fillp(col))

    # ---------------------------------------------------------------- kinds
    def _battlefield(self, c, t):
        self._sky(c, t)
        self._smoke(c, t, 5, mix(self.pal[1], (120, 96, 84), .55), 135)
        self._ground(c, HORIZON + 6)
        self._army(c, t, HORIZON + 14, 0.7, 0.62)
        self._dunes(c, HORIZON + 70, 26, mix(self.pal[3], self.pal[4], .5), 11)
        self._army(c, t, HORIZON + 120, 1.15, 0.42)
        self._dunes(c, 1330, 30, self.pal[4], 12)
        self._dunes(c, 1640, 40, shade(self.pal[4], 0.78), 13)
        r = _rng(self.seed, 5)
        for _ in range(9):                                            # wheel ruts / debris
            y = r.uniform(1380, 1800)
            c.drawLine(r.uniform(-50, 700), y, r.uniform(500, 1200), y + r.uniform(-14, 14), strokep(shade(self.pal[4], 0.7), 5, 120))
        for px, py in ((120, 1360), (900, 1400), (610, 1330)):         # standing flags near the camera
            c.drawLine(px, py - 220, px, py, strokep((60, 40, 30), 7))
            w = 26 * math.sin(t * 3 + px)
            c.drawPath(poly([(px, py - 220), (px + 96 + w, py - 196), (px, py - 164)]), fillp((200, 52, 42)))

    def _palace(self, c, t):
        wall = mix(self.pal[2], (120, 70, 40), 0.55) if self.time != "night" else (46, 34, 56)
        _grad_rect(c, -100, -100, W + 100, 1350, [shade(wall, 0.7), wall, shade(wall, 1.15)])
        for i in range(4):                                            # arches
            x = -60 + i * 380
            p = skia.Path(); p.moveTo(x, 1150); p.lineTo(x, 540); p.quadTo(x + 160, 330, x + 320, 540); p.lineTo(x + 320, 1150); p.close()
            c.drawPath(p, fillp(mix(self.pal[1], (255, 220, 160), .25) if self.time != "night" else (20, 14, 40), 190))
            c.drawPath(p, strokep((236, 190, 90), 12))
        for i in range(5):                                            # pillars
            x = -100 + i * 320
            c.drawRect(skia.Rect.MakeLTRB(x, 430, x + 74, 1260), lin_paint(x, 0, x + 74, 0, [(236, 196, 120), (170, 112, 56), (236, 196, 120)]))
            c.drawRect(skia.Rect.MakeLTRB(x - 14, 430, x + 88, 470), fillp((246, 206, 110)))
            c.drawRect(skia.Rect.MakeLTRB(x - 14, 1220, x + 88, 1270), fillp((246, 206, 110)))
        _grad_rect(c, -100, 1260, W + 100, H + 100, [(150, 74, 46), (86, 40, 30)])
        c.drawPath(poly([(380, 1260), (700, 1260), (980, H), (100, H)]), fillp((176, 38, 46)))
        c.drawPath(poly([(380, 1260), (700, 1260), (980, H), (100, H)]), strokep((236, 190, 90), 6))
        for lx in (160, 540, 920):                                    # hanging lamps
            c.drawLine(lx, -20, lx, 330, strokep((90, 60, 30), 4))
            fl = 0.85 + 0.15 * math.sin(t * 9 + lx)
            c.drawCircle(lx, 350, 190, rad_paint(lx, 350, 190, [(255, 190, 90, int(120 * fl)), (255, 170, 60, 0)]))
            c.drawPath(poly([(lx - 30, 330), (lx + 30, 330), (lx + 20, 380), (lx - 20, 380)]), fillp((236, 190, 90)))

    def _forest(self, c, t):
        self._sky(c, t)
        r = _rng(self.seed, 4)
        for layer, (yb, col, sz) in enumerate(((HORIZON + 40, mix(self.pal[3], self.pal[1], .55), 0.7),
                                                (HORIZON + 130, mix(self.pal[3], (40, 80, 50), .55), 1.0),
                                                (HORIZON + 260, mix(self.pal[4], (24, 60, 38), .6), 1.4))):
            x = -80
            while x < W + 100:
                h = r.uniform(380, 640) * sz
                c.drawRect(skia.Rect.MakeLTRB(x - 16 * sz, yb - h * .5, x + 16 * sz, yb), fillp(shade(col, 0.55)))
                for k in range(3):
                    c.drawCircle(x + r.uniform(-40, 40) * sz, yb - h * (.55 + .15 * k), r.uniform(80, 130) * sz, fillp(col))
                x += r.uniform(170, 280) * sz
        self._ground(c, HORIZON + 250, near=mix(self.pal[4], (40, 70, 36), .5), far=mix(self.pal[3], (70, 100, 50), .5))
        for k in range(3):                                            # light shafts
            x = 160 + k * 340
            c.drawPath(poly([(x, -20), (x + 90, -20), (x + 330, 1500), (x + 120, 1500)]), fillp((255, 240, 190), 26 + int(10 * math.sin(t + k))))
        self._dunes(c, 1640, 30, shade(self.pal[4], 0.7), 21)

    def _river(self, c, t):
        self._sky(c, t)
        self._dunes(c, HORIZON - 20, 60, mix(self.pal[3], self.pal[1], .6), 31)
        _grad_rect(c, -100, HORIZON + 40, W + 100, 1420, [mix(self.pal[1], (60, 120, 160), .5), mix(self.pal[2], (110, 170, 200), .4)])
        sx = getattr(self, "sun", (780, 800))[0]
        for k in range(14):                                            # sun glitter on the water
            y = HORIZON + 80 + k * 26
            w = 160 - k * 6 + 30 * math.sin(t * 2 + k)
            c.drawLine(sx - w / 2, y, sx + w / 2, y, strokep((255, 240, 200), 6, 130))
        for k in range(9):
            y = HORIZON + 60 + k * 44
            c.drawLine(80 + 90 * math.sin(t + k), y, 330 + 90 * math.sin(t + k), y, strokep((255, 255, 255), 3, 60))
        self._ground(c, 1380, near=shade(self.pal[4], 0.9), far=self.pal[3])
        r = _rng(self.seed, 6)
        for _ in range(26):                                            # reeds
            x = r.uniform(-20, W + 20); h = r.uniform(120, 300)
            p = skia.Path(); p.moveTo(x, 1700); p.quadTo(x + 20 * math.sin(t * 1.6 + x), 1700 - h / 2, x + 30, 1700 - h)
            c.drawPath(p, strokep(shade((90, 120, 60), r.uniform(.7, 1.1)), 7))

    def _heaven(self, c, t):
        self._sky(c, t)
        for k in range(9):
            x = (k * 260 + t * 14 * (1 + k % 3 * .4)) % (W + 500) - 250
            y = 300 + k * 140
            for j in range(5):
                c.drawCircle(x + j * 54, y + (j % 2) * 20, 70 + 14 * j % 40, fillp((255, 255, 255), 150))
        for k in range(7):
            a = -0.9 + k * 0.3
            ray = skia.Path(); ray.moveTo(540, 420)
            ray.lineTo(540 + math.cos(a + 1.57) * 1500, 420 + math.sin(a + 1.57) * 1500)
            ray.lineTo(540 + math.cos(a + 1.67) * 1500, 420 + math.sin(a + 1.67) * 1500); ray.close()
            c.drawPath(ray, fillp((255, 240, 180), 40))
        _grad_rect(c, -100, 1380, W + 100, H + 100, [(255, 244, 214), (255, 214, 150)])
        for k in range(12):
            c.drawCircle(-20 + k * 100, 1400 + 20 * math.sin(k + t), 90, fillp((255, 255, 255), 200))

    def _camp(self, c, t):
        self._sky(c, t)
        self._ground(c, HORIZON + 30)
        for i, tx in enumerate((120, 520, 920)):
            c.drawPath(poly([(tx - 190, 1250 + i * 18), (tx, 960 + i * 18), (tx + 190, 1250 + i * 18)]), fillp(mix(self.pal[4], (110, 90, 70), .4)))
            c.drawPath(poly([(tx - 40, 1250 + i * 18), (tx, 1130 + i * 18), (tx + 40, 1250 + i * 18)]), fillp((18, 14, 22)))
        fl = 0.8 + 0.2 * math.sin(t * 11) + 0.1 * math.sin(t * 17)
        c.drawCircle(540, 1420, 420, rad_paint(540, 1420, 420, [(255, 150, 60, int(120 * fl)), (255, 120, 40, 0)]))
        self._dunes(c, 1560, 30, shade(self.pal[4], 0.8), 41)

    def _hermitage(self, c, t):
        self._forest(c, t)
        c.drawPath(poly([(60, 1280), (230, 1020), (400, 1280)]), fillp((170, 130, 70))); c.drawPath(poly([(60, 1280), (230, 1020), (400, 1280)]), strokep((40, 28, 20), 6))
        c.drawRect(skia.Rect.MakeLTRB(120, 1180, 340, 1290), fillp((196, 150, 90))); c.drawRect(skia.Rect.MakeLTRB(190, 1210, 270, 1290), fillp((50, 30, 24)))

    def _dark(self, c, t):
        _grad_rect(c, -100, -100, W + 100, H + 100, [(10, 8, 22), (34, 18, 44), (12, 8, 20)], [0, .6, 1])
        for k in range(6):
            _blob(c, 200 + k * 160 + 60 * math.sin(t * .4 + k), 1100 + 60 * math.cos(t * .3 + k), 240, (110, 40, 70), 40, 60)

    def _arena(self, c, t):
        self._sky(c, t)
        for k in range(2):                                             # spectator stands
            x0 = -40 if k == 0 else 700
            c.drawPath(poly([(x0, 1100), (x0 + 420, 1100), (x0 + 420, 760), (x0, 880)] if k == 0 else [(x0, 760), (x0 + 420, 880), (x0 + 420, 1100), (x0, 1100)]), fillp(shade(self.pal[4], 0.7)))
        self._army(c, t, 1010, 0.9, 0.5)
        self._ground(c, HORIZON + 40)
        self._dunes(c, 1500, 24, shade(self.pal[4], 0.85), 51)

    # ---------------------------------------------------------------- particles
    def _particles(self, c, t):
        for fx in self.fx:
            r = _rng(self.seed, hash(fx) % 97)
            if fx in ("embers", "sparks"):
                for i in range(34):
                    ph = (t * r.uniform(.12, .3) + r.random()) % 1
                    x = (r.uniform(0, W) + 40 * math.sin(t + i)) % W
                    y = H - ph * (H + 100)
                    c.drawCircle(x, y, r.uniform(2, 5.5), fillp((255, 170 if fx == "embers" else 220, 70), int(230 * (1 - ph))))
            elif fx in ("dust", "ash", "snow"):
                col = {"dust": (255, 240, 205), "ash": (200, 196, 200), "snow": (255, 255, 255)}[fx]
                for i in range(46):
                    ph = (t * r.uniform(.05, .13) + r.random()) % 1
                    x = (r.uniform(-60, W) + ph * (260 if fx == "dust" else 60)) % W
                    y = ph * H if fx != "dust" else (r.uniform(700, 1700) + 30 * math.sin(t * 2 + i))
                    c.drawCircle(x, y, r.uniform(2, 5), fillp(col, 110))
            elif fx == "petals":
                for i in range(22):
                    ph = (t * r.uniform(.06, .12) + r.random()) % 1
                    x = (r.uniform(0, W) + 90 * math.sin(t * .9 + i)) % W
                    c.save(); c.translate(x, ph * H); c.rotate(t * 90 + i * 40)
                    c.drawOval(skia.Rect.MakeLTRB(-9, -5, 9, 5), fillp((250, 150, 180), 210)); c.restore()
            elif fx == "rays":
                sx = getattr(self, "sun", (780, 500))
                for k in range(7):
                    a = 1.2 + k * 0.28 + 0.03 * math.sin(t + k)
                    c.drawPath(poly([sx, (sx[0] + math.cos(a) * 2400, sx[1] + math.sin(a) * 2400),
                                     (sx[0] + math.cos(a + .08) * 2400, sx[1] + math.sin(a + .08) * 2400)]), fillp((255, 236, 170), 30))
            elif fx in ("fog", "smoke"):
                for i in range(7):
                    x = (r.uniform(-200, W) + t * (14 + 3 * i)) % (W + 500) - 250
                    _blob(c, x, 1180 + 120 * (i % 3), 260, (235, 225, 215) if fx == "fog" else (110, 100, 100), 40, 50)
            elif fx == "birds":
                for i in range(7):
                    x = (t * 60 + i * 190) % (W + 300) - 150; y = 330 + 50 * i + 30 * math.sin(t * 2 + i)
                    wv = 12 * math.sin(t * 9 + i)
                    p = skia.Path(); p.moveTo(x - 24, y + wv); p.quadTo(x - 8, y - 10, x, y); p.quadTo(x + 8, y - 10, x + 24, y + wv)
                    c.drawPath(p, strokep((40, 30, 40), 4))

    def draw(self, c, t):
        getattr(self, "_" + self.kind)(c, t)
        self._particles(c, t)
