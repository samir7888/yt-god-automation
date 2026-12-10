"""On-screen Hindi captions + chapter header (the reference Short shows a caption box the whole time).

* Narration is split into short chunks (<= 6 words, 2 lines max) that pop up in sync with the voice.
* Key words are painted gold. The writer supplies "keywords"; if it doesn't, the longest word is used.
* Rendered with PIL + libraqm so Devanagari conjuncts shape correctly (apt: libraqm0, fonts-noto-core).
"""
import os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

W, H = 1080, 1920
CAP_Y = 1470                      # centre of caption box (clear of the Shorts UI at the bottom)
HEAD_Y = 175                      # centre of chapter header
GOLD, WHITE = (255, 212, 92), (255, 255, 255)
FONTS = [os.environ.get("CAPTION_FONT", ""), "fonts/NotoSansDevanagari-Bold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansDevanagari-SemiBold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"]
_cache = {}


def font(size):
    for p in FONTS:
        if p and os.path.exists(p):
            if (p, size) not in _cache:
                eng = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
                _cache[(p, size)] = ImageFont.truetype(p, size, layout_engine=eng)
            return _cache[(p, size)]
    return ImageFont.load_default()


def _clean(w):
    return re.sub(r"[।,?!.…\"'“”‘’:;()\-—]", "", w)


def split_chunks(text, max_words=6):
    """Break at sentence punctuation first, then into <= max_words pieces of similar size."""
    parts = [p.strip() for p in re.split(r"(?<=[।?!…,.])\s+", text) if p.strip()]
    out = []
    for p in parts:
        ws = p.split()
        if len(ws) <= max_words:
            out.append(p)
            continue
        n = -(-len(ws) // max_words)
        size = -(-len(ws) // n)
        out += [" ".join(ws[i:i + size]) for i in range(0, len(ws), size)]
    # merge a dangling 1-word chunk into its neighbour
    merged = []
    for c in out:
        if merged and len(c.split()) == 1 and len(merged[-1].split()) < max_words:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged or [text]


def _is_key(word, keys):
    w = _clean(word)
    return bool(w) and any(k and (w == k or (len(k) >= 3 and (k in w or w in k and len(w) >= 3))) for k in keys)


def _wrap(words, fnt, max_w):
    sp = fnt.getlength(" ")
    lines, cur, cw = [], [], 0
    for w in words:
        l = fnt.getlength(w)
        if cur and cw + sp + l > max_w:
            lines.append(cur); cur, cw = [], 0
        cur.append(w); cw += (sp if len(cur) > 1 else 0) + l
    if cur:
        lines.append(cur)
    return lines


def render_chunk(text, keys, size=64):
    """-> (RGBA uint8 array of the caption box, top y)"""
    fnt = font(size)
    words = text.split()
    if not any(_is_key(w, keys) for w in words):                 # fallback: highlight the longest word
        cand = [w for w in words if len(_clean(w)) >= 4]
        if cand:
            keys = keys + [_clean(max(cand, key=lambda w: len(_clean(w))))]
    lines = _wrap(words, fnt, 840)
    lh = int(size * 1.55)
    sp = fnt.getlength(" ")
    bw = int(max(sum(fnt.getlength(w) for w in ln) + sp * (len(ln) - 1) for ln in lines)) + 90
    bh = lh * len(lines) + 50
    pad = 30
    img = Image.new("RGBA", (bw + 2 * pad, bh + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    box = (pad, pad, pad + bw, pad + bh)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + 8, box[2], box[3] + 8), 34, fill=(0, 0, 0, 120))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, 34, fill=(10, 14, 32, 215), outline=(255, 214, 120, 110), width=3)
    y = pad + 25
    for ln in lines:
        tw = sum(fnt.getlength(w) for w in ln) + sp * (len(ln) - 1)
        x = pad + (bw - tw) / 2
        for w in ln:
            col = GOLD if _is_key(w, keys) else WHITE
            d.text((x, y), w, font=fnt, fill=col, stroke_width=1, stroke_fill=(0, 0, 0, 140))
            x += fnt.getlength(w) + sp
        y += lh
    return np.asarray(img), CAP_Y - img.height // 2


def render_header(text, size=64):
    fnt = font(size)
    tw = int(fnt.getlength(text)) + 80
    img = Image.new("RGBA", (tw, int(size * 2.2)), (0, 0, 0, 0))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((40, int(size * 0.5)), text, font=fnt, fill=(255, 190, 60, 230))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(img)
    d.text((40, int(size * 0.5)), text, font=fnt, fill=GOLD, stroke_width=3, stroke_fill=(30, 18, 4, 255))
    return np.asarray(img), HEAD_Y - img.height // 2


def _blit(frame, rgba, top, alpha=1.0, dy=0):
    h, w = rgba.shape[:2]
    x0 = (W - w) // 2
    y0 = top + dy
    ys, ye = max(y0, 0), min(y0 + h, H)
    xs, xe = max(x0, 0), min(x0 + w, W)
    if ye <= ys or xe <= xs or alpha <= 0:
        return
    src = rgba[ys - y0:ye - y0, xs - x0:xe - x0]
    a = (src[..., 3:4].astype(np.float32) / 255.0) * alpha
    reg = frame[ys:ye, xs:xe].astype(np.float32)
    frame[ys:ye, xs:xe] = (reg * (1 - a) + src[..., :3].astype(np.float32) * a).astype(np.uint8)


class Timeline:
    """Caption/header overlays for every scene, timed from the real voice-over durations."""

    def __init__(self, scenes, voice_durs, pre):
        self.scenes, self.pre, self.dur = scenes, pre, voice_durs
        self.chunks, self.headers = [], []
        for s, d in zip(scenes, voice_durs):
            keys = [_clean(k) for k in (s.get("keywords") or [])]
            cs = split_chunks(s["narration"])
            tot = sum(len(c) for c in cs) or 1
            t, items = pre, []
            for c in cs:
                span = d * len(c) / tot
                items.append((t, t + span, *render_chunk(c, keys)))
                t += span
            self.chunks.append(items)
            lab = (s.get("label") or "").strip()
            self.headers.append((lab, *render_header(lab)) if lab else None)

    def apply(self, frame, i, lt):
        hdr = self.headers[i]
        if hdr:
            same = i > 0 and self.headers[i - 1] and self.headers[i - 1][0] == hdr[0]
            a = 1.0 if same else min(1.0, lt / 0.35)
            _blit(frame, hdr[1], hdr[2], a, int((1 - a) * -24))
        items = self.chunks[i]
        cur = items[0]
        for it in items:
            if lt >= it[0] - 0.02:
                cur = it
        if lt >= items[0][0] - 0.02 or i == 0:
            k = min(1.0, max(0.0, (lt - cur[0]) / 0.14))
            k = k * k * (3 - 2 * k)
            _blit(frame, cur[2], cur[3], k, int((1 - k) * 26))
        return frame
