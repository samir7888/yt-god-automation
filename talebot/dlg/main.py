"""Hindi POV-dialogue Shorts: python -m talebot.main  (STYLE=classic runs the old Hindi narration pipeline)."""
import os, re
from pathlib import Path
from . import script, voices, render, topics
from .. import thumbnail

DRY = os.environ.get("DRY_RUN") == "1"
BASE_TAGS = ["shorts", "mahabharata", "ramayana", "hindu mythology", "indian mythology", "mythology stories", "epic stories",
             "animated story", "dharma", "krishna", "hindu gods", "महाभारत", "रामायण", "पौराणिक कथा", "कहानी"]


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
            f"\U0001F3AD पात्र: {cast}\n"
            f"\U0001F4DC आधार: {'; '.join(sb['sources']) or 'पौराणिक महाकाव्य'} (नाट्य रूपांतरण)\n\n"
            f"\U0001F4AC आपके हिसाब से कौन सही था? कमेंट में बताइए।\n"
            f"\U0001F449 रोज़ नई कथा के लिए सब्सक्राइब करें।\n\n"
            f"{' '.join(hashtags)}\n\n"
            "एनिमेशन और आवाज़ें AI से बनी हैं। संवाद पारंपरिक कथाओं का नाट्य रूपांतरण है; "
            "अलग-अलग ग्रंथों और परंपराओं में वर्णन भिन्न हो सकता है।")
    return title[:100], desc[:4900], tags


def main():
    work = Path("work")
    work.mkdir(exist_ok=True)
    topic, style = topics.pick_topic()
    print(f"[topic]   ({style}) {topic}")
    if not DRY:
        from .. import uploader
        uploader.preflight()                      # fail in 3 seconds, not after a 7-minute render, if the YouTube token is dead
    sb = script.write(topic, style)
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
    uploader.upload(final, thumb, title, desc, tags, lang="hi")
    topics.mark_used(topic)


if __name__ == "__main__":
    main()
