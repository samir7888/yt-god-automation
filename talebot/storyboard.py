"""Script agent: Gemini writes the Hindi narration AND the animation direction: the cast (as puppet specs),
and per scene the background, actors, actions, emotions, effects, camera and transition."""
import re
from . import llm
from .anim.actions import ACTIONS
from .anim.characters import HEADS, CROWNS, PROPS, EXTRAS, EMOTIONS, BUILD, normalize
from .anim.world import TYPES, MOODS, EFFECTS
from .anim.engine import CAMERAS
from .anim.symbols import SYMBOLS

TRANS = ["fade", "fadeblack", "fadewhite", "wipeleft", "wiperight", "slideleft", "slideright", "slideup",
         "slidedown", "circleopen", "dissolve"]
DEV = re.compile(r"[\u0900-\u097F]")

PROMPT = """You are the head writer and animation director of "Taleworn", a Hindi YouTube Shorts channel about Hindu mythology. The channel is small, so EVERY video must win the first 2 seconds and hold attention to the last frame: viewers swipe away unless something new happens every 2-4 seconds. The video is rendered by a 2D PUPPET ANIMATION ENGINE with on-screen Hindi captions: you design the cast and direct every scene using ONLY the options listed below.

TOPIC: {topic}

Create a 60-70 second Short of 16 to 22 scenes. Pace it like a calm, clear storyteller: the viewer must be able to read and absorb each line.

STORY SHAPE (this is what makes people watch to the end)
1. HOOK (scene 1, max 10 words): a startling question or claim with real stakes, aimed at the viewer ("सबसे ताकतवर अवतार कौन सा है?", "इस वरदान ने भगवान को भी हरा दिया"). Never a greeting, never "आज हम".
2. OPEN LOOP (scene 2): promise the payoff in one short line ("जवाब आख़िर में चौंका देगा").
3. ESCALATION (scenes 3 to ~15): 4-6 beats, each stronger than the last. Each beat has a concrete fact: a name, a number, a weapon, a boon, a place. One idea per scene. No filler, no recap, no abstract moralising.
4. TWIST (around 70-80%): something the viewer did not expect ("लेकिन असली खेल अब शुरू हुआ").
5. PAYOFF: answer the hook clearly.
6. LOOP + CTA (last 2 scenes): a line that echoes the hook so the video loops, then max 7 words asking to follow for more forgotten legends.

NARRATION (Hindi)
- Devanagari script ONLY (no English letters, no Roman Hindi). Write Sanskrit names as they are pronounced.
- Each scene 7-12 words, one clear sentence in a gripping but unhurried storyteller voice. Total 130-170 words.
- Reverent toward deities and scriptures; no mockery, no communal or political commentary. Say "कथाओं के अनुसार" when stating story details and "कुछ कथाओं में" where traditions differ. Do not invent scriptural claims. No graphic gore.

PACING AND LOOK (the 'new thing every 3 seconds' rule)
- Change something visible in EVERY scene: a new background type or time of day, a new camera move, new actors or positions, or a symbol medallion. Never repeat the same bg type three scenes in a row.
- Use a "symbol" (a glowing gold medallion) for abstract beats: a boon, a curse, a number, time, a question, a weapon. Use it in roughly one scene out of three, and ALWAYS in scene 1 or 2. For symbol-only scenes leave "actors" empty.
- "label": a 2-4 word Hindi chapter header shown at the top ("नरसिंह अवतार", "वरदान की शर्तें"). Give the same label to every scene of that chapter and a new label when the chapter changes. Use labels in most scenes.
- "keywords": 1-3 words copied EXACTLY from that scene's narration (names, numbers, power words) to be highlighted in gold in the caption.
- Deities and heroes: emotion "serene" or "neutral" when calm, "angry" only in battle. Never use "awe" or "fear" for gods.

CAST: "characters" maps a name to a puppet spec. Allowed fields (use only these):
- gender: male|female
- head: human|vanara|demon|lion|elephant|bird
- skin, hair, outfit, outfit2: hex colours like "#3E7CE0" (outfit = main clothing, outfit2 = lower cloth/sash)
- crown: kirita|jata|horns|turban|hair_bun|none
- upper: bare|tunic|armor      lower: dhoti|skirt|none      build: slim|normal|heavy|giant
- prop (held weapon): none|sword|mace|bow|trident|chakra|flute|spear|axe|shield|conch|lotus|mountain
- heads: 1-10 (Ravana = 10)   arms: 2|4|6|8|10   extra_props: list of props for the extra arms
- extras: list from tail, wings, snake, halo, garland, tilak, third_eye, moustache, beard, fangs, ash
- size: 0.7-1.5   aura: hex colour. ALWAYS set aura (gold "#FFD36B") on gods and goddesses: it draws their glowing sun-ring.
Look guide: Vishnu/Rama/Krishna = blue skin "#3E7CE0", crown kirita, yellow dhoti, garland, aura; Vishnu arms 4 with extra_props conch,mace,lotus and prop chakra. Shiva = pale blue-white skin "#B7C6EA", crown jata, extras third_eye,snake,ash, tiger-skin brown dhoti, aura. Hanuman = head vanara, orange skin "#E8832A", crown kirita, prop mace, extras tail, build heavy. Ravana = head demon, green skin "#3F7A52", heads 10, crown kirita, upper armor, prop sword, build heavy. Durga = gender female, arms 8, lower skirt, red outfit, extra_props sword,trident,chakra,mace, aura. Narasimha = head lion, upper bare, build heavy, aura orange. Ganesha = head elephant, aura. Garuda = head bird with wings. Demons = head demon, red/purple/dark skin, crown horns, extras fangs. Sages = crown jata or hair_bun, extras beard, white or saffron cloth, upper bare. Warriors = upper armor or tunic, crown turban or kirita. Give every character a distinct colour palette. Use at most 5 characters, and keep their looks identical in every scene.

SCENES: each scene object has:
- "narration": Hindi text.
- "label": optional chapter header (see above).   - "keywords": list (see above).
- "symbol": optional, one of %SYMBOLS%.
- "bg": {"type": one of %TYPES%, "time": dawn|day|dusk|night, "mood": one of %MOODS%}
- "actors": 0-2 items {"id": a name from characters, "x": 0-1 screen position (0.5 centre; two actors: about 0.3 and 0.7), "facing": left|right (face each other in dialogue/battle), "action": one of %ACTIONS%, "emotion": one of %EMOTIONS%, "depth": front|back, "x_end": optional 0-1 target position for walk/run/fly}. Prefer ONE large actor per scene; use two only for a confrontation.
- "effects": up to 3 from %EFFECTS% (embers/sparks/smoke for war, rain/lightning for dark omens, petals/rays/mist for divine, stars for night, shockwave for impacts, fire for burning).
- "camera": one of %CAMERAS% ; "focus": [x, y] fractions 0-1 of the key point (characters stand around y=0.6).
- "transition": how the scene is entered: one of %TRANS%.
- "shake": true only for battle impacts and explosions (these get a boom sound).
Direct like a film: match each action and emotion to the narration moment (attack for fights, pray/meditate for penance, fly for Hanuman's leaps, fall for defeat, kneel for surrender, cast for divine power, point for commands, roar for rage).

OUTPUT: JSON only with keys: "title" (Hindi, max 60 chars, a question or a surprising number, may include one emoji; it must make a stranger tap), "thumb_text" (2-4 Hindi words), "description" (Hindi, 2 sentences that restate the hook), "description_en" (one English sentence with the main keywords, e.g. names of the gods and story), "sources" (list of source texts), "tags" (10 tags: 5 English like "hindu mythology", "vishnu avatars", plus Hindi ones), "characters" (object), "scenes" (list)."""


def _prompt(topic):
    return (PROMPT.replace("{topic}", topic).replace("%TYPES%", "|".join(TYPES)).replace("%MOODS%", "|".join(MOODS))
            .replace("%ACTIONS%", "|".join(ACTIONS)).replace("%EMOTIONS%", "|".join(EMOTIONS))
            .replace("%EFFECTS%", "|".join(EFFECTS)).replace("%CAMERAS%", "|".join(CAMERAS))
            .replace("%TRANS%", "|".join(TRANS)).replace("%SYMBOLS%", "|".join(SYMBOLS)))


def _narration(s):
    s = re.sub(r"[A-Za-z]+", " ", str(s))
    s = re.sub(r"[*_#`\[\]]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def _num(v, d, lo=-0.3, hi=1.3):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:
        return d


def _validate(d):
    chars_in = d.get("characters") or {}
    if not isinstance(chars_in, dict) or not chars_in:
        raise ValueError("no characters")
    chars = {str(k): normalize(dict(v, name=str(k))) for k, v in list(chars_in.items())[:6] if isinstance(v, dict)}
    lower = {k.lower(): k for k in chars}
    scenes = d.get("scenes") or []
    if not 12 <= len(scenes) <= 28:
        raise ValueError(f"bad scene count {len(scenes)}")
    out = []
    for i, s in enumerate(scenes):
        nar = _narration(s.get("narration", ""))
        if len(DEV.findall(nar)) < max(5, len(nar) * 0.5):
            raise ValueError(f"scene {i} narration is not Devanagari Hindi")
        bg = s.get("bg") or {}
        bg = {"type": bg.get("type") if bg.get("type") in TYPES else TYPES[i % len(TYPES)],
              "time": bg.get("time") if bg.get("time") in ("dawn", "day", "dusk", "night") else "dusk",
              "mood": bg.get("mood") if bg.get("mood") in MOODS else "calm"}
        actors = []
        for a in (s.get("actors") or [])[:2]:
            key = lower.get(str(a.get("id", "")).lower())
            if not key:
                continue
            act = a.get("action") if a.get("action") in ACTIONS else "idle"
            fac = a.get("facing") if a.get("facing") in ("left", "right") else None
            x = _num(a.get("x"), 0.5)
            item = {"id": key, "x": x, "facing": (1 if fac == "right" else -1) if fac else 0,
                    "action": act, "emotion": a.get("emotion") if a.get("emotion") in EMOTIONS else "neutral",
                    "depth": "back" if a.get("depth") == "back" else "front"}
            if a.get("x_end") is not None:
                item["x_end"] = _num(a.get("x_end"), x)
            actors.append(item)
        for k, a in enumerate(actors):      # default facing: towards the others / the centre
            if a["facing"] == 0:
                if "x_end" in a and abs(a["x_end"] - a["x"]) > 0.02:
                    a["facing"] = 1 if a["x_end"] > a["x"] else -1
                elif len(actors) > 1:
                    others = [b["x"] for j, b in enumerate(actors) if j != k]
                    a["facing"] = 1 if sum(others) / len(others) >= a["x"] else -1
                else:
                    a["facing"] = 1 if a["x"] < 0.5 else -1
        f = s.get("focus") or [0.5, 0.6]
        cam = s.get("camera") if s.get("camera") in CAMERAS else CAMERAS[1 + i % (len(CAMERAS) - 1)]
        kws = [str(k).strip() for k in (s.get("keywords") or []) if str(k).strip() and str(k).strip() in nar][:3]
        label = re.sub(r"[A-Za-z]+", " ", str(s.get("label") or "")).strip()[:28]
        sym = s.get("symbol") if s.get("symbol") in SYMBOLS else None
        if sym and actors and cam in ("push_in", "zoom_in", "tilt_down", "tilt_up", "pan_left", "pan_right"):
            cam = "zoom_out"          # keeps the medallion in frame instead of cropping it away
        out.append({"narration": nar, "label": label, "keywords": kws, "symbol": sym, "bg": bg, "actors": actors,
                    "effects": [e for e in (s.get("effects") or []) if e in EFFECTS][:3],
                    "camera": cam,
                    "focus": [_num(f[0] if len(f) > 0 else 0.5, 0.5, 0.2, 0.8), _num(f[1] if len(f) > 1 else 0.6, 0.6, 0.3, 0.8)],
                    "transition": s.get("transition") if s.get("transition") in TRANS else TRANS[i % len(TRANS)],
                    "shake": bool(s.get("shake"))})
    if not (out[0]["actors"] or out[0]["symbol"]):
        raise ValueError("hook scene has neither actor nor symbol")
    if len(out[0]["narration"].split()) > 14:
        raise ValueError("hook is too long")
    if sum(1 for o in out if o["symbol"]) < 3:     # abstract beats need medallions; give a few if the model forgot
        for o in out[1::4]:
            if not o["symbol"] and not o["actors"]:
                o["symbol"] = "question"
    # never let a scene run long: a screen that sits still for >5 s loses viewers
    longest = max(len(o["narration"].split()) for o in out)
    if longest > 16:
        raise ValueError(f"scene too long ({longest} words)")
    words = sum(len(s["narration"].split()) for s in out)
    if not 100 <= words <= 220:
        raise ValueError(f"narration length {words} words")
    d["scenes"], d["characters"] = out, chars
    d["title"] = re.sub(r"\s+", " ", str(d.get("title", ""))).strip()[:95]
    d["thumb_text"] = re.sub(r"[A-Za-z]+", " ", str(d.get("thumb_text", ""))).strip() or d["title"][:20]
    d["description"] = str(d.get("description", "")).strip()
    d["description_en"] = str(d.get("description_en", "")).strip()
    d["sources"] = [str(x) for x in (d.get("sources") or [])][:5]
    d["tags"] = [str(t) for t in (d.get("tags") or [])][:10]
    if not d["title"]:
        raise ValueError("missing title")
    return d


def write(topic):
    prompt = _prompt(topic)
    err = None
    for attempt in range(3):
        try:
            return _validate(llm.generate_json(prompt))
        except Exception as e:
            err = e
            print(f"storyboard attempt {attempt + 1} failed: {e}")
    raise RuntimeError(f"storyboard failed: {err}")
