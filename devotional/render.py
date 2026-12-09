"""Retro / dreamy slideshow renderer (PIL + numpy frames piped into ffmpeg)."""
import math, random, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from .config import WIDTH as W, HEIGHT as H, FPS, CROSSFADE

PANEL_W = 830  # width of the centred art panel in the "framed" layout
SERIF = ["/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf", "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"]
SERIF_BOLD = [SERIF[1], SERIF[3], SERIF[0], SERIF[2]]


def font(size, bold=False):
    for p in (SERIF_BOLD if bold else SERIF):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ---------- retro look -------------------------------------------------------
def retro(im: Image.Image) -> Image.Image:
    """Slightly blurred, soft-bloom, warm, faded-black 'old VCD' look."""
    s = im.size[0] / 1280
    base = im.filter(ImageFilter.GaussianBlur(1.1 * s))
    bloom = im.filter(ImageFilter.GaussianBlur(14 * s))
    a = np.asarray(base, np.float32)
    b = np.asarray(bloom, np.float32)
    a = a * 0.80 + b * 0.20                       # glow
    a = a * np.array([1.04, 1.0, 0.93], np.float32)  # warm tint
    a = 18 + a * (235 / 255)                      # lifted blacks / soft whites
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out = ImageEnhance.Color(out).enhance(0.92)
    return ImageEnhance.Contrast(out).enhance(1.04)


def cover(im, tw, th, focus=(0.5, 0.5), face_at=0.5):
    """Scale to cover tw x th, cropping so the focus point stays in frame.
    The focus lands at the horizontal centre and `face_at` of the height (when the crop allows)."""
    sc = max(tw / im.width, th / im.height)
    r = im.resize((max(tw, round(im.width * sc)), max(th, round(im.height * sc))), Image.LANCZOS)
    fx, fy = focus[0] * r.width, focus[1] * r.height
    x = min(max(fx - tw / 2, 0), r.width - tw)
    y = min(max(fy - th * face_at, 0), r.height - th)
    return r.crop((round(x), round(y), round(x) + tw, round(y) + th)), (fx - round(x), fy - round(y))


class Layer:
    """One artwork. Starts on the face and slowly pulls out (or pushes in towards it), never losing it."""
    HEAD = 1.22
    ZOOM = 0.20   # extra zoom range on top of the base framing

    def __init__(self, im, tw, th, flip, focus=(0.5, 0.3)):
        self.tw, self.th, self.flip = tw, th, flip
        crop, (px, py) = cover(im, round(tw * self.HEAD), round(th * self.HEAD), focus, face_at=0.46)
        self.p = retro(crop)
        self.f = (px, py)  # face position inside self.p

    def at(self, u):  # u in 0..1
        u = min(max(u, 0.0), 1.0)
        e = u * u * (3 - 2 * u)
        k = (1 - e) if self.flip else e            # 1 = tightest on the face
        zz = 1.0 + self.ZOOM * k
        pw, ph = self.p.size
        cw, ch = pw / self.HEAD / zz, ph / self.HEAD / zz
        # view centre slides from the frame centre to (just above) the face as we zoom in
        cx = pw / 2 + (self.f[0] - pw / 2) * k * 0.9
        cy = ph / 2 + (self.f[1] - ph * 0.50) * k * 0.9 + ch * 0.06 * k
        x0 = min(max(cx - cw / 2, 0), pw - cw)
        y0 = min(max(cy - ch / 2, 0), ph - ch)
        return np.asarray(self.p.resize((self.tw, self.th), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)


# ---------- text -------------------------------------------------------------
def text_overlay(text, size, anchor_xy, anchor="mm", bold=False, spacing=0.0):
    """Return (x0, y0, rgb_float, alpha_float) of white text with a soft shadow."""
    f = font(size, bold)
    pad = size
    canvas = Image.new("L", (W + 2 * pad, H + 2 * pad), 0)
    d = ImageDraw.Draw(canvas)
    if spacing:
        widths = [d.textlength(c, font=f) for c in text]
        total = sum(widths) + spacing * size * (len(text) - 1)
        x = anchor_xy[0] + pad - total / 2 if anchor[0] == "m" else anchor_xy[0] + pad
        for c, w in zip(text, widths):
            d.text((x, anchor_xy[1] + pad), c, font=f, fill=255, anchor="l" + anchor[1])
            x += w + spacing * size
    else:
        d.text((anchor_xy[0] + pad, anchor_xy[1] + pad), text, font=f, fill=255, anchor=anchor)
    bbox = canvas.getbbox()
    if not bbox:
        return None
    m = 14
    box = (max(bbox[0] - m, 0), max(bbox[1] - m, 0), min(bbox[2] + m, canvas.width), min(bbox[3] + m, canvas.height))
    t = canvas.crop(box)
    shadow = t.filter(ImageFilter.GaussianBlur(size * 0.04)).point(lambda v: int(v * 0.65))
    ta = np.asarray(t, np.float32) / 255
    sa = np.asarray(shadow, np.float32) / 255
    alpha = np.clip(ta + sa * (1 - ta), 0, 1)
    rgb = np.repeat((ta / np.maximum(alpha, 1e-3))[..., None] * 255, 3, axis=2)
    x0, y0 = box[0] - pad, box[1] - pad
    # clip to frame
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x0 + alpha.shape[1], W), min(y0 + alpha.shape[0], H)
    if cx1 <= cx0 or cy1 <= cy0:
        return None
    sl = (slice(cy0 - y0, cy1 - y0), slice(cx0 - x0, cx1 - x0))
    return cx0, cy0, rgb[sl], alpha[sl]


def blend_text(frame, ov, k=1.0):
    if ov is None or k <= 0:
        return
    x0, y0, rgb, a = ov
    h, w = a.shape
    reg = frame[y0:y0 + h, x0:x0 + w]
    a3 = (a * k)[..., None]
    reg[:] = reg * (1 - a3) + rgb * a3


# ---------- the video --------------------------------------------------------
class Slideshow:
    def __init__(self, theme, images, duration, bg_image=None, seed=None, foci=None):
        rnd = random.Random(seed)
        self.theme, self.duration = theme, duration
        self.n = len(images)
        self.seg = duration / self.n
        self.xf = min(CROSSFADE, self.seg / 2)
        self.framed = theme["layout"] == "framed"
        tw, th = (PANEL_W, H) if self.framed else (W, H)
        foci = foci or [(0.5, 0.3)] * len(images)
        self.layers = [Layer(im, tw, th, flip=(i % 2 == 1), focus=foci[i]) for i, im in enumerate(images)]
        self.px = (W - PANEL_W) // 2

        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        self.vig = (1 - 0.30 * np.clip(d - 0.55, 0, 1) ** 1.5)[..., None]
        self.grain = [np.random.default_rng(rnd.randrange(1 << 30)).normal(0, 4.5, (H, W, 1)).astype(np.float32)
                      for _ in range(6)]
        self.rnd = rnd

        if self.framed:
            src = bg_image or images[0]
            bg = retro(cover(src, W, H)[0]).filter(ImageFilter.GaussianBlur(3 if bg_image else 28))
            self.bg = np.asarray(bg, np.float32) * 0.9
            ct = theme.get("corner_text", "")
            self.corners = [text_overlay(ct, 110, (14, 100), "lm", bold=True),
                            text_overlay(ct, 110, (W - 14, H - 95), "rm", bold=True)]
        else:
            words = theme["words"]
            self.word_ov = {w: text_overlay(w, 92, (W // 2, H // 2), "mm", spacing=0.12) for w in words}

    def _group(self, i):
        w = self.theme["words"]
        return w[min(i * len(w) // self.n, len(w) - 1)]

    def _art(self, t):
        i = min(int(t / self.seg), self.n - 1)
        s = i * self.seg
        u = (t - s + (self.xf if i else 0)) / (self.seg + self.xf)
        cur = self.layers[i].at(u)
        if i and t - s < self.xf:
            a = (t - s) / self.xf
            a = a * a * (3 - 2 * a)
            prev = self.layers[i - 1].at((t - (s - self.seg)) / (self.seg + self.xf))
            cur = prev * (1 - a) + cur * a
        return cur, i, s

    def frame(self, t, grade=True):
        art, i, s = self._art(t)
        if self.framed:
            f = self.bg.copy()
            f[:, self.px:self.px + PANEL_W] = art
        else:
            f = art
        if grade:
            f = f * self.vig + self.grain[int(t * FPS) % len(self.grain)]
        np.clip(f, 0, 255, out=f)
        if self.framed:
            for ov in self.corners:
                blend_text(f, ov)
        else:
            g = self._group(i)
            k_in = min(1.0, (t - s) / self.xf) if (i and self._group(i - 1) != g) else 1.0
            if t < 1.0:
                k_in = min(k_in, t / 1.0)
            if i and k_in < 1.0 and self._group(i - 1) != g:
                blend_text(f, self.word_ov[self._group(i - 1)], 1 - k_in)
            blend_text(f, self.word_ov[g], k_in)
        return f.astype(np.uint8)

    def thumbnail(self, path):
        t = min(self.seg * 0.6 + (self.seg if self.n > 1 else 0), self.duration - 0.1)
        Image.fromarray(self.frame(t)).save(path, quality=92)

    def render(self, out, music, progress=True):
        D = self.duration
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-stream_loop", "-1", "-i", str(music),
               "-map", "0:v", "-map", "1:a", "-t", str(D),
               "-af", f"afade=t=in:st=0:d=2,afade=t=out:st={max(D - 3, 0)}:d=3",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        total = int(D * FPS)
        for k in range(total):
            p.stdin.write(self.frame(k / FPS).tobytes())
            if progress and k % (FPS * 15) == 0:
                print(f"[render] {k / FPS:5.0f}s / {D}s", flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError("ffmpeg failed")
