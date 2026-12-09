"""Long-form devotional slideshow: python -m devotional.main

Env: THEME=<id> force a theme | VIDEO_SECONDS | IMAGES_DIR=<dir> use local images (offline test) | DRY_RUN=1 skip upload
"""
import json, math, os, random
from pathlib import Path
from PIL import Image
from . import config, images
from .render import Slideshow


def pick_theme():
    forced = os.environ.get("THEME")
    if forced:
        return next(t for t in config.THEMES if t["id"] == forced)
    p = Path(config.STATE_FILE)
    used = json.loads(p.read_text()) if p.exists() else []
    # least-recently-used theme first
    order = {tid: i for i, tid in enumerate(used)}
    return min(config.THEMES, key=lambda t: order.get(t["id"], -1))


def mark_used(tid):
    p = Path(config.STATE_FILE)
    p.parent.mkdir(exist_ok=True)
    used = json.loads(p.read_text()) if p.exists() else []
    used = [u for u in used if u != tid] + [tid]
    p.write_text(json.dumps(used, indent=1))


def pick_music():
    files = sorted(Path(config.MUSIC_DIR).glob("*.mp3"))
    if not files:
        raise SystemExit(f"No mp3 files in {config.MUSIC_DIR}/")
    return random.choice(files)


def load_art(theme, need):
    local = os.environ.get("IMAGES_DIR")
    if local:
        ims = [(Image.open(f).convert("RGB"), "local") for f in sorted(Path(local).glob("*.[jp][pn]g"))]
        return ims, None
    got = images.fetch(theme["queries"], need)
    bg = None
    if theme.get("bg_queries"):
        b = images.fetch(theme["bg_queries"], 1)
        bg = b[0][0] if b else None
    return got, bg


def main():
    work = Path("work")
    work.mkdir(exist_ok=True)
    theme = pick_theme()
    D = config.DURATION
    need = math.ceil(D / config.SECONDS_PER_IMAGE)
    print(f"[theme] {theme['id']} ({theme['layout']}) {D}s, {need} images")

    got, bg = load_art(theme, need)
    if len(got) < 5:
        raise SystemExit(f"Only {len(got)} usable images found; need at least 5")
    ims = [g[0] for g in got]
    credits = list(dict.fromkeys(g[1] for g in got))
    random.shuffle(ims)
    ims = (ims * math.ceil(need / len(ims)))[:need] if len(ims) < need else ims[:need]
    # avoid the same art twice in a row when cycling
    for i in range(1, len(ims)):
        if ims[i] is ims[i - 1]:
            j = (i + 2) % len(ims)
            ims[i], ims[j] = ims[j], ims[i]

    music = pick_music()
    print(f"[music] {music.name}")
    show = Slideshow(theme, ims, D, bg_image=bg, seed=random.randrange(1 << 30))
    final, thumb = str(work / "long.mp4"), str(work / "long_thumb.jpg")
    show.thumbnail(thumb)
    show.render(final, music)

    desc = (theme["description"] + "\n\n🙏 Like, share and subscribe for daily blessings.\n\n"
            "🖼️ Artwork credits:\n" + "\n".join("• " + c for c in credits[:25]) +
            "\n\n#hindugod #bhakti #sanatandharma #divine #blessings")
    tags = list(dict.fromkeys(theme["tags"] + ["hindu god", "bhakti", "blessings", "sanatan dharma"]))
    if os.environ.get("DRY_RUN") == "1":
        print("DRY_RUN: skipping upload")
        return
    from . import uploader  # lazy: google libs only needed when uploading
    uploader.upload(final, thumb, theme["title"], desc, tags)
    mark_used(theme["id"])


if __name__ == "__main__":
    main()
