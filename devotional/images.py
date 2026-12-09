"""Download Hindu-deity artwork from free/open sources.

Providers (in order):
  * Wikimedia Commons  - no key; lots of public-domain Raja Ravi Varma etc.
  * Openverse          - no key; CC-licensed images (commercial use allowed)
  * Pixabay / Pexels   - optional, only if PIXABAY_API_KEY / PEXELS_API_KEY are set
Adobe Stock has no free API (search needs an approved key, downloads need paid licences) so it is NOT used.
"""
import hashlib, io, os, random, re
import requests
from PIL import Image

UA = {"User-Agent": "yt-god-automation/1.0 (devotional slideshow bot)"}
BAD_WORDS = re.compile(r"\b(map|logo|stamp|coin|flag|diagram|statue of|screenshot|poster|film|movie|actor|actress)\b", re.I)
OK_LICENSE = re.compile(r"(public domain|cc0|pd|cc[- ]by(?!-nc)|cc[- ]by-sa|pixabay|pexels)", re.I)


def _get(url, **kw):
    kw.setdefault("timeout", 30)
    kw.setdefault("headers", UA)
    r = requests.get(url, **kw)
    r.raise_for_status()
    return r


def _commons(query, limit=25):
    j = _get("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": query + " filetype:bitmap", "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920}).json()
    for p in (j.get("query", {}).get("pages", {})).values():
        ii = (p.get("imageinfo") or [None])[0]
        if not ii or ii["mime"] not in ("image/jpeg", "image/png"):
            continue
        meta = ii.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        if not OK_LICENSE.search(lic):
            continue
        title = p["title"]
        if BAD_WORDS.search(title):
            continue
        artist = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "unknown")).strip()
        yield {"url": ii.get("thumburl") or ii["url"], "w": ii["width"], "h": ii["height"],
               "credit": f"{title.replace('File:', '')} - {artist[:60]} ({lic}) via Wikimedia Commons"}


def _openverse(query, limit=20):
    j = _get("https://api.openverse.org/v1/images/", params={
        "q": query, "page_size": limit, "license_type": "commercial,modification", "mature": "false"}).json()
    for it in j.get("results", []):
        if BAD_WORDS.search(it.get("title") or ""):
            continue
        yield {"url": it["url"], "w": it.get("width") or 0, "h": it.get("height") or 0,
               "credit": f"{it.get('title','')} - {it.get('creator','unknown')} ({it.get('license','')}) via Openverse"}


def _pixabay(query, limit=20):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return
    j = _get("https://pixabay.com/api/", params={"key": key, "q": query, "per_page": limit,
                                                  "safesearch": "true", "min_width": 800}).json()
    for it in j.get("hits", []):
        yield {"url": it["largeImageURL"], "w": it["imageWidth"], "h": it["imageHeight"],
               "credit": f"Pixabay user {it.get('user','')} (Pixabay licence)"}


def _pexels(query, limit=20):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return
    j = _get("https://api.pexels.com/v1/search", params={"query": query, "per_page": limit},
             headers={**UA, "Authorization": key}).json()
    for it in j.get("photos", []):
        yield {"url": it["src"]["large2x"], "w": it["width"], "h": it["height"],
               "credit": f"{it.get('photographer','')} (Pexels licence)"}


PROVIDERS = [_commons, _openverse, _pixabay, _pexels]


def _candidates(queries, per_query=12):
    pool = []
    for q in queries:
        for prov in PROVIDERS:
            try:
                got = [c for c in prov(q) if min(c["w"], c["h"]) >= 500 or not c["w"]]
            except Exception as e:  # one dead provider must not kill the run
                print(f"[images] {prov.__name__} '{q}' failed: {e}")
                continue
            random.shuffle(got)
            pool += got[:per_query]
    random.shuffle(pool)
    return pool


def fetch(queries, count, min_short_side=500, max_tries=400):
    """Return [(PIL.Image RGB, credit)] with up to `count` distinct images."""
    out, seen = [], set()
    for c in _candidates(queries):
        if len(out) >= count or max_tries <= 0:
            break
        max_tries -= 1
        if c["url"] in seen:
            continue
        seen.add(c["url"])
        try:
            data = _get(c["url"], timeout=60).content
            im = Image.open(io.BytesIO(data))
            im.load()
            im = im.convert("RGB")
        except Exception as e:
            print(f"[images] skip {c['url'][:80]}: {e}")
            continue
        if min(im.size) < min_short_side:
            continue
        h = hashlib.md5(im.resize((16, 16)).tobytes()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        im.thumbnail((2400, 2400))
        out.append((im, c["credit"]))
        print(f"[images] {len(out)}/{count} {c['credit'][:90]}")
    return out
