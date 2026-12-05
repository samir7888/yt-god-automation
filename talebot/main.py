import os
from pathlib import Path
from . import topics, storyboard, images, voice, video, thumbnail, uploader

DRY = os.environ.get("DRY_RUN") == "1"


def main():
    work = Path("work")
    work.mkdir(exist_ok=True)

    topic = topics.pick_topic()
    print(f"[topic]   {topic}")

    sb = storyboard.write(topic)
    scenes = sb["scenes"]
    words = sum(len(s["narration"].split()) for s in scenes)
    print(f"[story]   {sb['title']} | {len(scenes)} scenes, {words} words")
    print(f"[hook]    {scenes[0]['narration']}")

    imgs = images.generate_all(scenes, sb["characters"], str(work / "img"))
    auds = voice.synthesize_scenes([s["narration"] for s in scenes], str(work / "aud"))

    final = str(work / "final.mp4")
    total = video.render(imgs, auds, scenes, final, workdir=str(work / "tmp"))
    print(f"[video]   {total:.1f}s -> {final}")

    thumb = str(work / "thumb.jpg")
    thumbnail.make(imgs[0], sb["thumb_text"], thumb)

    src = "\n".join(f"• {s}" for s in sb["sources"])
    desc = (f"{sb['description']}\n\n"
            f"📜 आधार / Sources:\n{src}\n\n"
            "ℹ️ ये कथाएँ पुराणों और महाकाव्यों पर आधारित हैं; अलग-अलग परंपराओं में अलग संस्करण मिल सकते हैं। "
            "चित्र AI की सहायता से बनाए गए हैं और आवाज़ synthetic (TTS) है।\n\n"
            "⚔️ Epic Mythological Stories | 🔥 Gods, Demons & Legendary Battles | "
            "📜 Untold Ancient Legends | 🕉️ Hindu Mythology & Indian Epics\n\n"
            "#shorts #hindumythology #mythology #ramayan #mahabharat #sanatandharma")
    tags = list(dict.fromkeys(["shorts", "hindu mythology", "mythology", "ramayan", "mahabharat"] + sb["tags"]))

    if DRY:
        print("DRY_RUN: skipping upload")
        return
    uploader.upload(final, thumb, sb["title"] + " #shorts", desc, tags)
    topics.mark_used(topic)


if __name__ == "__main__":
    main()
