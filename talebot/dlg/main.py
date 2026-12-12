"""English POV-dialogue Shorts: python -m talebot.main  (STYLE=classic runs the old Hindi narration pipeline)."""
import os, re
from pathlib import Path
from . import script, voices, render, topics
from .. import thumbnail

DRY = os.environ.get("DRY_RUN") == "1"
BASE_TAGS = ["shorts", "mahabharata", "ramayana", "hindu mythology", "indian mythology", "mythology stories", "epic stories",
             "animated story", "dharma", "krishna", "hindu gods"]


def build_metadata(sb):
    title = sb["title"].strip()
    if "#shorts" not in title.lower() and len(title) <= 90:
        title += " #shorts"
    cast = ", ".join(sb["cast"])
    first = sb["scenes"][0]["lines"][0]
    tags, seen = [], set()
    for t in sb["tags"] + BASE_TAGS + [n.lower() for n in sb["cast"]]:
        k = t.lower().strip()
        if k and k not in seen and sum(len(x) + 1 for x in tags) + len(k) < 470:
            seen.add(k); tags.append(t.strip())
    hashtags = list(dict.fromkeys(sb["hashtags"] + ["#Shorts", "#HinduMythology", "#IndianMythology"]))[:6]
    desc = (f"{sb['description']}\n\n"
            f"\U0001F3AD Characters: {cast}\n"
            f"\U0001F4DC Source: {'; '.join(sb['sources']) or 'Indian epics'} (dramatised retelling)\n\n"
            f"\U0001F449 New epic face-off every day - subscribe so you don't miss the next one.\n"
            f"\U0001F4AC Who was right? Drop your take in the comments.\n\n"
            f"{' '.join(hashtags)}\n\n"
            "Animation and voices are AI-generated. Dialogue is a dramatised retelling of the traditional stories; "
            "versions differ across texts and traditions.")
    return title[:100], desc[:4900], tags


def main():
    work = Path("work")
    work.mkdir(exist_ok=True)
    topic = topics.pick_topic()
    print(f"[topic]   {topic}")
    sb = script.write(topic)
    lines = [dict(speaker=l["speaker"], text=l["text"], emotion=l["emotion"]) for s in sb["scenes"] for l in s["lines"]]
    words = sum(len(l["text"].split()) for l in lines)
    print(f"[script]  {sb['title']} | {len(lines)} lines, {words} words, cast: {', '.join(sb['cast'])}")
    print(f"[hook]    {lines[0]['speaker']}: {lines[0]['text']}")
    tts = voices.synthesize(lines, sb["cast"], str(work / "tts"))
    film = render.Film(sb, tts, res_w=int(os.environ.get("DLG_WIDTH", "1080")))
    final = str(work / "final.mp4")
    total = film.render(final, str(work / "tmp"))
    print(f"[video]   {total:.1f}s -> {final}")
    hero, thumb = str(work / "hero.jpg"), str(work / "thumb.jpg")
    film.thumb_shot(hero)
    thumbnail.make(hero, sb["thumb_text"], thumb)
    title, desc, tags = build_metadata(sb)
    print(f"[meta]    {title}\n[tags]    {', '.join(tags[:8])}...")
    if DRY:
        print("DRY_RUN: skipping upload")
        return
    from .. import uploader
    uploader.upload(final, thumb, title, desc, tags, lang="en")
    topics.mark_used(topic)


if __name__ == "__main__":
    main()
