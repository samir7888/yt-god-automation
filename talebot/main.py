import os
from pathlib import Path
from . import topics, storyboard, voice, render, thumbnail, uploader
from .anim.engine import Stage

DRY = os.environ.get("DRY_RUN") == "1"


def classic_main():
    work = Path("work")
    work.mkdir(exist_ok=True)

    topic = topics.pick_topic()
    print(f"[topic]   {topic}")

    sb = storyboard.write(topic)
    scenes = sb["scenes"]
    words = sum(len(s["narration"].split()) for s in scenes)
    print(f"[story]   {sb['title']} | {len(scenes)} scenes, {words} words, cast: {', '.join(sb['characters'])}")
    print(f"[hook]    {scenes[0]['narration']}")

    auds = voice.synthesize_scenes([s["narration"] for s in scenes], str(work / "aud"))
    stage = Stage(sb["characters"], scenes)

    final = str(work / "final.mp4")
    total, _ = render.render(stage, auds, scenes, final, workdir=str(work / "tmp"))
    print(f"[video]   {total:.1f}s -> {final}")

    hero = str(work / "hero.jpg")
    stage.thumb_shot(hero)
    thumb = str(work / "thumb.jpg")
    thumbnail.make(hero, sb["thumb_text"], thumb)

    src = "\n".join(f"• {s}" for s in sb["sources"])
    hook = scenes[0]["narration"]
    en = sb.get("description_en") or ""
    desc = (f"{hook}\n\n{sb['description']}\n{en}\n\n"
            "👉 रोज़ नई अनसुनी पौराणिक कथाओं के लिए फॉलो करें | Follow for a new forgotten legend every day.\n\n"
            f"📜 आधार / Sources:\n{src}\n\n"
            "ℹ️ ये कथाएँ पुराणों और महाकाव्यों पर आधारित हैं; अलग-अलग परंपराओं में अलग संस्करण मिल सकते हैं। "
            "एनिमेशन कंप्यूटर द्वारा बनाया गया है और आवाज़ synthetic (TTS) है।\n\n"
            "#shorts #hindumythology #sanatandharma #mahabharat #ramayan")
    tags = list(dict.fromkeys(["shorts", "hindu mythology", "mythology", "ramayan", "mahabharat"] + sb["tags"]))

    if DRY:
        print("DRY_RUN: skipping upload")
        return
    uploader.upload(final, thumb, sb["title"] + " #shorts", desc, tags)
    topics.mark_used(topic)


def main():
    """Default: English POV-dialogue Shorts (talebot.dlg). STYLE=classic keeps the old Hindi narration pipeline."""
    if os.environ.get("STYLE", "dialogue").lower() == "classic":
        return classic_main()
    from .dlg.main import main as dlg_main
    return dlg_main()


if __name__ == "__main__":
    main()
