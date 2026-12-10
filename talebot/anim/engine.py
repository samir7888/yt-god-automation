"""Scene composer: camera, actors, world, transitions -> frames."""
import math
import numpy as np
import skia
from .characters import Character
from . import actions
from .world import World, W, H, GY
from .skx import ease
from . import symbols

FPS = 30
CAMERAS = ["static", "zoom_in", "zoom_out", "pan_left", "pan_right", "tilt_up", "tilt_down", "push_in"]
_X, _Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def blend(A, B, p, kind):
    p = float(max(0.0, min(1.0, p)))
    if kind in ("fadeblack", "fadewhite"):
        fill = 0 if kind == "fadeblack" else 255
        q = p * 2
        if q < 1:
            return (A.astype(np.float32) * (1 - q) + fill * q).astype(np.uint8)
        q -= 1
        return (B.astype(np.float32) * q + fill * (1 - q)).astype(np.uint8)
    if kind == "wipeleft":
        x = int(W * (1 - p)); o = A.copy(); o[:, x:] = B[:, x:]; return o
    if kind == "wiperight":
        x = int(W * p); o = A.copy(); o[:, :x] = B[:, :x]; return o
    if kind in ("slideleft", "smoothleft"):
        s = int(W * p); o = np.empty_like(A); o[:, :W - s] = A[:, s:]; o[:, W - s:] = B[:, :s]; return o
    if kind in ("slideright", "smoothright"):
        s = int(W * p); o = np.empty_like(A); o[:, s:] = A[:, :W - s]; o[:, :s] = B[:, W - s:]; return o
    if kind == "slideup":
        s = int(H * p); o = np.empty_like(A); o[:H - s] = A[s:]; o[H - s:] = B[:s]; return o
    if kind == "slidedown":
        s = int(H * p); o = np.empty_like(A); o[s:] = A[:H - s]; o[:s] = B[H - s:]; return o
    if kind in ("circleopen", "circleclose"):
        r = p * math.hypot(W, H) / 2
        m = ((_X - W / 2) ** 2 + (_Y - H / 2) ** 2) < r * r
        o = A.copy(); o[m] = B[m]; return o
    return (A.astype(np.uint16) * int((1 - p) * 256) + B.astype(np.uint16) * int(p * 256) >> 8).astype(np.uint8)


class Stage:
    def __init__(self, characters, scenes):
        self.chars = {k: Character(v) for k, v in characters.items()}
        self.scenes = scenes
        self.worlds = [World(s["bg"], s["effects"], seed=i + 1) for i, s in enumerate(scenes)]
        self.surface = skia.Surface(W, H)

    # ---------------------------------------------------------------- camera
    def camera(self, sc, lt, D):
        e = ease(lt / max(0.1, D))
        fx, fy = sc["focus"]
        mv = sc["camera"]
        z, cx, cy = 1.0, W / 2, H / 2
        cut = sc.get("cut_at")
        if cut and lt >= cut:        # hard cut to a tighter re-frame: new shot every ~2-3 s keeps the eye busy
            e2 = ease((lt - cut) / max(0.1, D - cut))
            tx, ty = sc.get("cut_focus", (W / 2, GY - 330))
            z = sc.get("cut_zoom") or (1.5 + 0.22 * e2)
            cx, cy = tx, ty
            cx = max(W / (2 * z), min(W - W / (2 * z), cx))
            cy = max(H / (2 * z), min(H - H / (2 * z), cy))
            if sc.get("shake"):
                cx += 8 * math.sin(lt * 61); cy += 8 * math.cos(lt * 53)
            return z, cx, cy
        if mv in ("zoom_in", "push_in"):
            z = 1 + (0.65 if mv == "push_in" else 0.32) * e
            cx, cy = W / 2 + (fx * W - W / 2) * e, H / 2 + (fy * H - H / 2) * e
        elif mv == "zoom_out":
            z = 1.35 - 0.35 * e
            cx, cy = fx * W + (W / 2 - fx * W) * e, fy * H + (H / 2 - fy * H) * e
        elif mv in ("pan_left", "pan_right"):
            z = 1.28
            a, b = (0.66, 0.34) if mv == "pan_left" else (0.34, 0.66)
            cx, cy = W * (a + (b - a) * e), fy * H
        elif mv in ("tilt_up", "tilt_down"):
            z = 1.28
            a, b = (0.74, 0.46) if mv == "tilt_up" else (0.46, 0.74)
            cx, cy = fx * W, H * (a + (b - a) * e)
        cx = max(W / (2 * z), min(W - W / (2 * z), cx))
        cy = max(H / (2 * z), min(H - H / (2 * z), cy))
        if sc.get("shake"):
            cx += 11 * math.sin(lt * 61); cy += 11 * math.cos(lt * 53)
        return z, cx, cy

    # ---------------------------------------------------------------- frame
    def plan_cuts(self, durs):
        """Called once the real scene lengths are known: add a re-framing hard cut to every scene longer than ~3.2 s."""
        for sc, D in zip(self.scenes, durs):
            sc.pop("cut_at", None)
            if D >= 3.2:
                sc["cut_at"] = D * 0.52
                if sc["actors"]:
                    a = sc["actors"][0]
                    xs = [b["x"] for b in sc["actors"]]
                    sc["cut_focus"] = (min(max(sum(xs) / len(xs), 0.3), 0.7) * W if len(xs) > 1 else a["x"] * W, GY - 360)
                elif sc.get("symbol"):
                    sc["cut_focus"] = (W / 2, 800)
                else:
                    sc["cut_at"] = None

    def frame(self, i, lt, D):
        sc, world = self.scenes[i], self.worlds[i]
        c = self.surface.getCanvas()
        z, cx, cy = self.camera(sc, lt, D)
        camx = cx - W / 2
        c.save()
        c.translate(W / 2, H / 2)
        c.scale(z, z)
        c.translate(-cx, -cy)
        world.draw_back(c, lt, camx)
        sym = sc.get("symbol")
        if sym:
            alone = not sc["actors"]
            symbols.draw(c, sym, W / 2, 880 if alone else 640, 290 if alone else 235, lt,
                         icon_dy=0 if alone else -0.3, icon_k=0.62 if alone else 0.36)
        items = []
        n = len(sc["actors"])
        for k, a in enumerate(sc["actors"]):
            ch = self.chars.get(a["id"])
            if ch is None:
                continue
            at = lt + 0.37 * k
            ps = actions.pose(a["action"], at)
            X0 = a["x"] * W
            x1 = a.get("x_end")
            if x1 is not None:
                X = X0 + (x1 * W - X0) * min(1.0, lt / max(0.8, D - 0.4))
            elif a["action"] in actions.MOVING:
                X = X0 + (1 if a["facing"] > 0 else -1) * ps["speed"] * lt
            else:
                X = X0
            back = a["depth"] == "back"
            items.append((1 if back else 0, k, ch, X, GY - (62 if back else 0), (0.82 if back else 1.0) * 1.12, a, ps, at))
        xs = [it[3] for it in items]
        world.fp = (sum(xs) / len(xs), GY - 300) if xs else (W / 2, GY - 300)
        for _, k, ch, X, gy, sca, a, ps, at in sorted(items, key=lambda it: (-it[0], it[1])):
            ch.ring = not sc.get("symbol")        # the medallion replaces the character's own sun-ring
            ch.draw(c, X, gy, sca, a["facing"], ps, at, a["emotion"])
        world.draw_front(c, lt, camx)
        c.restore()
        arr = self.surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
        return np.ascontiguousarray(arr[:, :, :3])

    FACE_POSES = ("roar", "cast", "idle", "pray", "laugh", "meditate", "point", "shoot", "grow", "bless")
    BAD_POSES = ("attack", "fall", "kneel", "run", "walk", "fly", "sleep", "cry", "bow")

    def pick_hero(self):
        """Best thumbnail scene: one clear, face-forward main character (not a flailing attack pose)."""
        best, score = (0, 0), -99
        for i, sc in enumerate(self.scenes):
            for k, a in enumerate(sc["actors"]):
                v = (3 if a["action"] in self.FACE_POSES else 0) - (4 if a["action"] in self.BAD_POSES else 0)
                v += 2 if a["emotion"] in ("angry", "serene") else 0
                v += 2 if self.chars[a["id"]].s.get("aura") else 0
                v += 1 if len(sc["actors"]) == 1 else 0
                v += 1 if i < 3 else 0                       # the hook usually shows the star of the story
                if v > score:
                    best, score = (i, k), v
        return best

    def thumb_shot(self, path, pick=None):
        """Tight head-and-shoulders shot of the hero character (vector-rendered, so it stays crisp)."""
        from PIL import Image
        i, k = pick or self.pick_hero()
        sc = self.scenes[i]
        keep = {kk: sc.get(kk) for kk in ("camera", "cut_at", "cut_focus", "cut_zoom", "symbol", "shake")}
        actor = sc["actors"][k] if sc["actors"] else None
        x = actor["x"] if actor else 0.5
        sc.update(camera="static", cut_at=0.0, symbol=None, shake=False, cut_zoom=2.15,
                  cut_focus=(x * W, GY - 600))
        try:
            img = self.frame(i, 1.2, 3.0)
        finally:
            sc.update(keep)
        Image.fromarray(img).save(path, "JPEG", quality=95)
        return path

    def still(self, i, lt, path):
        from PIL import Image
        Image.fromarray(self.frame(i, lt, 6.0)).save(path, "JPEG", quality=92)
