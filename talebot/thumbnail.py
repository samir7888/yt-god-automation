"""Click-worthy thumbnail: tight hero close-up, glowing rays, huge outlined Hindi text, 'untold story' badge.
The close-up comes from Stage.thumb_shot (vector-rendered, so it stays crisp)."""
import math, os
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

TW, TH = 1280, 720
LATIN = ["/usr/share/fonts/truetype/noto/NotoSans-Black.ttf", "/usr/share/fonts/truetype/noto/NotoSans-ExtraBold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "C:/Windows/Fonts/impact.ttf"]
FONTS = [os.environ.get("CAPTION_FONT", ""), "fonts/NotoSansDevanagari-Bold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Black.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
         "C:/Windows/Fonts/NirmalaB.ttf", "/System/Library/Fonts/Supplemental/DevanagariSangamMN.ttc"]
YEL, WHITE, RED = (255, 214, 0), (255, 255, 255), (214, 36, 44)


_LATIN_MODE = [False]


def _font(size):
    for p in (LATIN if _LATIN_MODE[0] else FONTS):
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _lines(text, f, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _fit(text, max_w, max_h, start=230, minimum=84, gap=1.22):
    size = start
    while size >= minimum:
        f = _font(size)
        lines = _lines(text, f, max_w)
        if len(lines) <= 3 and len(lines) * size * gap <= max_h and all(f.getlength(l) <= max_w for l in lines):
            return f, lines, size
        size -= 6
    f = _font(minimum)
    return f, _lines(text, f, max_w), minimum


def _rays(size, center, n=18, color=(255, 205, 90), alpha=70):
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    R = math.hypot(*size)
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = a0 + math.pi / n * 0.8
        d.polygon([center, (center[0] + R * math.cos(a0), center[1] + R * math.sin(a0)),
                   (center[0] + R * math.cos(a1), center[1] + R * math.sin(a1))], fill=(*color, alpha))
    return lay.filter(ImageFilter.GaussianBlur(3))


def make(image_path, text, out_path, badge=None):
    _LATIN_MODE[0] = text.isascii()
    src = Image.open(image_path).convert("RGB")                       # 1080x1920 hero close-up
    # ---- background: blown-up, blurred, darkened, warm
    bg = src.resize((TW, int(TW * src.height / src.width)), Image.LANCZOS)
    top = max(0, int(bg.height * 0.18))
    bg = bg.crop((0, top, TW, top + TH)).filter(ImageFilter.GaussianBlur(26))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(1.5)).enhance(0.55).convert("RGBA")
    hero_h = TH
    # ---- hero crop: head + torso region of the close-up
    side = 1000                                                          # head sits at the frame centre
    x0, y0 = (src.width - side) // 2, src.height // 2 - side // 2 - 170
    crop = src.crop((x0, y0, x0 + side, y0 + side))
    hero_w = int(crop.width * hero_h / crop.height)
    hero = ImageEnhance.Contrast(ImageEnhance.Color(crop.resize((hero_w, hero_h), Image.LANCZOS)).enhance(1.25)).enhance(1.12)
    hx = TW - hero_w + 24
    cx, cy = hx + hero_w // 2, int(TH * 0.5)
    bg = Image.alpha_composite(bg, _rays((TW, TH), (cx, cy)))
    glow = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((cx - 330, cy - 330, cx + 330, cy + 330), fill=(255, 190, 70, 160))
    bg = Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(70)))
    # feathered left edge so the hero melts into the background
    mask = Image.new("L", hero.size, 255)
    md = ImageDraw.Draw(mask)
    fe = int(hero_w * 0.26)
    for x in range(fe):
        md.line([(x, 0), (x, hero_h)], fill=int(255 * (x / fe) ** 1.4))
    layer = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    layer.paste(hero.convert("RGBA"), (hx, 0), mask)
    # soft outer glow behind the hero silhouette
    canvas = Image.alpha_composite(bg, layer)
    # ---- left shade for legibility
    shade = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for x in range(hx + 60):
        sd.line([(x, 0), (x, TH)], fill=(0, 0, 0, int(190 * max(0, 1 - x / (hx + 60)) ** 0.8)))
    canvas = Image.alpha_composite(canvas, shade)
    # ---- headline
    max_w = hx + 150 if hx + 150 < 760 else 760
    f, lines, size = _fit(text, min(max_w, 700), 480)
    gap = int(size * 1.22)
    y = (TH - len(lines) * gap) // 2 + 20
    txt = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    for i, ln in enumerate(lines):
        col = YEL if i % 2 == 0 else WHITE
        td.text((46, y), ln, font=f, fill=(0, 0, 0, 255), stroke_width=22, stroke_fill=(0, 0, 0, 255))
        y += gap
    shadow = txt.filter(ImageFilter.GaussianBlur(10))
    canvas = Image.alpha_composite(canvas, ImageChops.offset(shadow, 6, 10))
    txt = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    y = (TH - len(lines) * gap) // 2 + 20
    for i, ln in enumerate(lines):
        col = YEL if i % 2 == 0 else WHITE
        td.text((46, y), ln, font=f, fill=col, stroke_width=11, stroke_fill=(10, 6, 4, 255))
        y += gap
    canvas = Image.alpha_composite(canvas, txt)
    # ---- badge
    d = ImageDraw.Draw(canvas)
    bf = _font(46)
    label = badge or ("UNTOLD STORY" if text.isascii() else "अनसुनी कथा")
    bw = int(bf.getlength(label)) + 56
    d.rounded_rectangle((34, 30, 34 + bw, 104), 18, fill=RED, outline=(255, 255, 255), width=4)
    d.text((34 + 28, 38), label, font=bf, fill=WHITE)
    # ---- vignette + frame
    vg = Image.new("L", (TW, TH), 0)
    vd = ImageDraw.Draw(vg)
    for i in range(60):
        vd.rectangle((i, i, TW - i, TH - i), outline=int(130 * (1 - i / 60) ** 2))
    black = Image.new("RGBA", (TW, TH), (0, 0, 0, 255))
    canvas = Image.composite(black, canvas, vg.filter(ImageFilter.GaussianBlur(20)))
    out = canvas.convert("RGB")
    out.save(out_path, "JPEG", quality=90)
    if os.path.getsize(out_path) > 1_900_000:      # YouTube limit is 2 MB
        out.save(out_path, "JPEG", quality=78)
