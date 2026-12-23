"""Script writer: Hindi POV dialogue Shorts with full scene direction. Calls the free LLM, validates and repairs."""
import json, re
from .. import llm
from . import toon, env as envmod, props as propmod, voices, score

PROP_NAMES = [n for n in propmod.LIB]
TOPIC_HINT = ""

PROMPT = r'''You are the head writer and director of a hit YouTube Shorts channel that retells Hindu epics as short animated DIALOGUE scenes with different voices (think: two characters in a tense, funny or devastating face-off, POV style). Your scripts must make a stranger STOP scrolling in 2 seconds, stay to the last word, and feel goosebumps at the end.

TOPIC: {topic}
STYLE: {style}

=== THE SCRIPT (this is 80% of the video) ===
LANGUAGE: every spoken "text" is natural, powerful HINDI in Devanagari script only (no English words, no Roman Hindi). Speak like a great mythological TV serial crossed with a sharp modern writer: short, punchy, emotional. "pov", "thumb_text", "end_card", "title" and "description" are Hindi too.
FORMAT: a spoken DIALOGUE between 2-3 characters (optionally a "Narrator" with at most 2 short lines). 10-14 lines, 75-120 words = 32-45 seconds. Every line is a SHOT of at most 11 words (most 3-8).
SCENES: 3 to 5 different scenes (locations or moments), e.g. the confrontation -> a flashback -> the decision -> the consequence. Change the place, time of day or sky in every scene so the eye gets something new every 6-10 seconds.
HOOK (line 1, max 9 words): the video starts MID-ARGUMENT, at the loudest moment: a demand, threat, accusation or shocking confession by a character - never narration, never "एक समय की बात है", never a greeting. e.g. "कर्ण! अपना कवच मुझे दे दो। अभी!"
ESCALATION: every line raises the stakes or flips the power. Concrete details (weapon, boon, name, number). No filler, no line that merely agrees.
VOICES: each character has a distinct diction and attitude (e.g. Karna: proud, bitter, formal; Krishna: calm, wry, devastating - he answers with questions; Arjuna: torn, young; Ravana: booming arrogance; Hanuman: fierce, devoted, funny; Draupadi: fiery; Bhishma: weary and regal; Duryodhana: smug). Nobody speaks like a textbook.
TURN: around 60-70% a reversal or a question the other side cannot answer.
THE KNIFE: one devastating line, short and quotable.
ENDING (last line, max 8 Hindi words): a mic-drop with irony, prophecy or cost. Make it ECHO a phrase or image from the first line so the video loops perfectly when it restarts (the hook asks for the armor -> the ending speaks of the armor). No moral lecture, no "and that's why...", no "follow for more". The video ends the instant the line is spoken, so the last word must be the strongest.
ACCURACY: use the real, well-known story beats of the epic (mention the parva/kanda in "sources"). Dramatise the words, but never invent plot facts. Reverent toward gods and scriptures; no mockery of faith, no politics, no graphic gore.
TEXT: spoken Hindi. Use "!" "?" "..." and "।" for delivery; "!" marks a punched word. No stage directions or names inside "text". No emojis.

=== STYLE NOTES ===
{style_note}

=== THE DIRECTION ===
"cast": 2-4 characters (+ Narrator needs no entry). Build each one visually:
 gender: male|female   voice (how they sound): hero|proud|calm_god|villain|elder|young|woman|queen|wise_woman
 skin, hair, top, top2, bottom, cape: hex colours (top=main clothing, top2=trim/sash colour, bottom=dhoti/trunks colour)
 outfit: armor|bare|robe|kurta|saree        headwear: none|sun_crown|kirita|crown_tall|turban|jata|topknot|helmet|hood
 holds: none|bow|sword|mace|trident|staff|flute|spear|shield|lotus|chakra|conch|scroll
 extras (list): moustache|beard|long_beard|tilak|third_eye|fangs|earrings|garland|cape|feather|sash|armlets|horns|ash|bindi
 aura: hex colour for gods (glow) or omit.   scale: 0.85-1.2 (taller = bigger presence)
 Looks: Krishna = skin "#4C8FE0", outfit bare, headwear kirita, top2/bottom yellow, extras feather,garland,tilak, aura gold. Karna = armor, sun_crown, brown top, red bottom, extras cape,earrings,armlets. Arjuna = armor or kurta, kirita or turban, holds bow. Ravana = villain voice, crown_tall, dark green skin, outfit armor, extras fangs,moustache. Hanuman = orange skin, kirita, holds mace. Shiva = pale blue-white skin, jata, extras third_eye,snake,ash, outfit bare. Sages = robe, jata, long_beard. Distinct colours per character.
"scenes": 1-3 scenes (locations). Each: {{"env": {{"kind": {kinds}, "time": {times}, "fx": [0-2 of {fx}]}}, "flashback": false, "chars": [{{"name","x":0.15-0.85,"facing":"left|right"}}], "set": [props that stay for the whole scene], "lines": [shots]}}
 chars: who is physically on screen for the whole scene (max 3); put them on opposite sides facing each other (x about 0.28 and 0.72). "flashback": true renders sepia silhouettes - use for remembered events.
 Environment: pick the kind that fits the story (battlefield, palace, forest, river, heaven, camp, hermitage, dark, arena) and a time of day that sets the mood (dusk = epic, dawn = sacred, night = dread, storm = doom, gold = divine).
"set"/"props" items: {{"name": <built-in or your custom svg name>, "x": 0-1, "y": 0-1 (screen fractions, y=0.78 is the ground line), "h": height as screen fraction (0.05-0.5), "layer": "back|mid|front", "rot": degrees, "flip": false, "enter": {{"type": "pop|drop|slide_left|slide_right|fade|grow|rise", "line": shot index in this scene, "at_word": word index}}, "do": [{{"type": "fly|move|fall|spin|swing|shake|float|pulse|grow|shrink|flash|blink", "line": n, "at_word": w, "dur": seconds, "to": [x,y] screen fractions (fly/move), "arc": px height for fly, "amp": ..}}], "exit": {{"type": "fade|fall|shrink", "line": n, "at_word": w}}, "attach": "Name.hand|head|chest" (optional: the prop follows that character)}}
 Pin each prop animation to the EXACT word that causes it (at_word = index of the word in that line, starting at 0): the arrow flies on the word "shoot", the crown drops on "king", the tear appears on "mother". Use props to SHOW what is said (the wheel stuck in mud, the bow, the armour glowing, a rising sun, a flame, a snake...). 4-12 prop actions per video. Built-in props: {props}.
 Custom SVG for story-specific objects (max 3 per video, put them in "custom_props": {{"name": "<svg ...>"}}): a self-contained <svg viewBox="0 0 W H" xmlns="http://www.w3.org/2000/svg"> using only path, circle, ellipse, rect, line, polygon, polyline, g, defs, linearGradient, radialGradient, stop. Flat colours, outline stroke "#18142a" width 4-6 with stroke-linejoin="round", under 24 elements, no text, no images, no scripts.
CUTAWAY SHOTS: give 1-3 lines a "cutaway": "<built-in or custom prop name>" (e.g. "kavach", "chakra", "bow", "wheel_mud"). The screen then shows that object HUGE with light bursts instead of the characters - use it for the big reveal, the weapon, the curse, the gift.\nEach shot (line): {{"speaker": name or "Narrator", "cutaway": optional prop name, "text": "...", "emotion": one of {emotions}, "gesture": one of {gestures}, "frame": "close|medium|wide|over", "react": {{"name": listener, "emotion": ...}} (optional), "tension": 0-1, "impact": true only on 1-3 big reveal lines, "pause": seconds of silence after the line (0.05-0.3; up to 0.5 only right before the final line), "sfx": [{{"name": one of {sfx}, "at_word": w}}] (optional), "props": [timed event props like the set items]}}
Direction rules: frame "close" for emotional / confrontational lines, "wide" for the first line of a scene and for reveals, "medium"/"over" otherwise. Vary gestures (point, raise_finger, fist, shrug, hands_up, chest, spread, pray, clutch, point_up, hold, head_down). The FIRST line is always "close" (a big expressive face) with tension 0.7+ and an angry/shout/shock/smug/mock emotion. No establishing shots. tension should rise toward the end and drop only in the last line.

=== SEO ===
"title": Hindi, max 70 chars, may end with "| Mahabharata" or "| Ramayana". Hook first, keywords included: a clash or question with the character names and the epic (e.g. "Karna vs Krishna: Who Broke Dharma? | Mahabharata"). Honest, no lies; 1 emoji at most.
"pov": the on-screen caption, reference style: "POV: Karna lectures Krishna about rules" (max 60 chars).
"end_card": a 3-6 word question for the last 2 seconds that makes people comment, taking a side (e.g. "Karna or Krishna: who was right?"). "description": 3 short paragraphs: (1) a hook line + what happens, with the keywords naturally; (2) the story context in 2 sentences (which parva/kanda); (3) one line inviting comments (a question about who was right).
"tags": 12-15 search tags (mix of Hindi and English). "hashtags": 3-5 like "#Mahabharata". "sources": list of the source texts. "thumb_text": 2-4 Hindi words for the thumbnail, the biggest tension (e.g. "जान या वचन?").

OUTPUT: JSON only with keys: title, pov, thumb_text, end_card, description, tags, hashtags, sources, cast, custom_props, scenes.'''


STYLES = {
    "faceoff": ("face-off", "Serious, tense, cinematic. Two proud people, one truth. Quotable lines, no jokes."),
    "modern": ("modern-twist comedy", "A RESPECTFUL modern parody: the epic's real story beat happens in a modern setting (customer helpline, group chat, job interview, exam hall, review, traffic stop, HR meeting) with sharp, specific jokes and a real emotional or ironic punchline taken from the actual story. Never mock gods, faith or scripture - only the situation. Characters keep their true personalities (Krishna calm and wry, Hanuman devoted and literal, Ravana pompous)."),
}


def _prompt(topic, style="faceoff"):
    st = STYLES.get(style, STYLES["faceoff"])
    return PROMPT.format(topic=topic, style=st[0], style_note=st[1], kinds="|".join(envmod.KINDS), times="|".join(envmod.TIMES), fx="|".join(envmod.FX),
                         emotions="|".join(toon.EMOTIONS + ["shout", "whisper"]), gestures="|".join(toon.GESTURES),
                         sfx="|".join(score.SFX_NAMES), props=", ".join(PROP_NAMES))


def _num(v, lo, hi, d):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:
        return d


def _prop(p, nlines):
    if not isinstance(p, dict) or not p.get("name"):
        return None
    q = dict(name=str(p["name"]), x=_num(p.get("x"), -0.2, 1.2, 0.5), y=_num(p.get("y"), -0.2, 1.3, 0.6),
             h=_num(p.get("h"), 0.03, 0.8, 0.15), layer=p.get("layer") if p.get("layer") in ("back", "mid", "front") else "mid",
             rot=_num(p.get("rot"), -360, 360, 0), flip=bool(p.get("flip")), attach=p.get("attach") if isinstance(p.get("attach"), str) else None)
    for key in ("enter", "exit"):
        e = p.get(key)
        if isinstance(e, dict):
            e = dict(e)
            if e.get("line") is not None:
                e["line"] = int(_num(e["line"], 0, max(0, nlines - 1), 0))
            q[key] = e
    q["do"] = []
    for a in (p.get("do") or [])[:6]:
        if isinstance(a, dict) and a.get("type"):
            a = dict(a)
            if a.get("line") is not None:
                a["line"] = int(_num(a["line"], 0, max(0, nlines - 1), 0))
            q["do"].append(a)
    return q


def validate(d):
    cast = {}
    for name, spec in (d.get("cast") or {}).items():
        if isinstance(spec, dict) and name != "Narrator":
            cast[str(name)] = dict(spec)
    if not 2 <= len(cast) <= 4:
        raise ValueError(f"cast size {len(cast)}")
    custom = {}
    for k, v in (d.get("custom_props") or {}).items():
        clean = propmod.sanitize(v)
        if clean:
            custom[str(k)] = clean
    bank = propmod.Bank(custom)
    custom = {k: v for k, v in custom.items() if k not in bank.bad}
    scenes_in = d.get("scenes") or []
    if not 3 <= len(scenes_in) <= 6:
        raise ValueError(f"need 3 to 5 scenes, got {len(scenes_in)}")
    scenes, words, nl = [], 0, 0
    for si, s in enumerate(scenes_in):
        e = s.get("env") or {}
        env = dict(kind=e.get("kind") if e.get("kind") in envmod.KINDS else "battlefield",
                   time=e.get("time") if e.get("time") in envmod.TIMES else "dusk",
                   fx=[f for f in (e.get("fx") or []) if f in envmod.FX][:2])
        chars = []
        for ch in (s.get("chars") or [])[:3]:
            if isinstance(ch, dict) and ch.get("name") in cast:
                chars.append(dict(name=ch["name"], x=_num(ch.get("x"), 0.1, 0.9, 0.5), facing=1 if ch.get("facing") == "right" else -1))
        if len(chars) < 1:
            raise ValueError(f"scene {si} has no valid chars")
        if len(chars) >= 2 and not any(ch.get("facing") for ch in chars):
            chars[0]["facing"], chars[1]["facing"] = 1, -1
        for l in s.get("lines") or []:                      # a speaker must be on screen
            sp = str((l or {}).get("speaker", "")).strip()
            if sp in cast and all(c["name"] != sp for c in chars) and len(chars) < 3:
                x = 0.72 if not chars or chars[0]["x"] < 0.5 else 0.28
                chars.append(dict(name=sp, x=x, facing=-1 if x > 0.5 else 1))
        lines = []
        raw_lines = [l for l in (s.get("lines") or []) if isinstance(l, dict) and str(l.get("text", "")).strip()]
        for l in raw_lines:
            sp = str(l.get("speaker", "")).strip()
            if sp != "Narrator" and sp not in cast:
                raise ValueError(f"unknown speaker {sp}")
            text = re.sub(r"\s+", " ", str(l["text"]).strip())
            text = re.sub(r"[^\u0900-\u097F0-9 ,.!?'\"\u2018\u2019\u201C\u201D\u2014\u2013\u2026:;-]", "", text).strip()
            if not re.search(r"[\u0900-\u097F]", text) or re.search(r"[A-Za-z]{2,}", str(l["text"])):
                raise ValueError(f"line must be Hindi in Devanagari: {str(l['text'])[:40]}")
            n = len(text.split())
            if n < 2 or n > 16:
                raise ValueError(f"line length {n}: {text[:40]}")
            emo = l.get("emotion") if l.get("emotion") in (list(toon.EMO) + list(voices.EMO)) else "neutral"
            react = l.get("react") if isinstance(l.get("react"), dict) and l["react"].get("name") in cast else None
            cut = str(l.get("cutaway") or "")
            lines.append(dict(
                cutaway=cut if cut and bank.has(cut) else None,
                speaker=sp, text=text, emotion=emo, gesture=l.get("gesture") if l.get("gesture") in toon.GESTURES else "idle",
                frame=l.get("frame") if l.get("frame") in ("close", "medium", "wide", "over") else None,
                react=dict(name=react["name"], emotion=react.get("emotion", "neutral")) if react else None,
                tension=_num(l.get("tension"), 0, 1, -1), impact=bool(l.get("impact")), pause=_num(l.get("pause"), 0.0, 0.8, 0.15),
                sfx=[dict(name=x["name"], at_word=int(_num(x.get("at_word"), 0, 30, 0))) for x in (l.get("sfx") or [])
                     if isinstance(x, dict) and x.get("name") in score.SFX][:3],
                props=[q for q in (_prop(p, len(raw_lines)) for p in (l.get("props") or [])[:4]) if q]))
            words += n
        if not lines:
            raise ValueError(f"scene {si} has no lines")
        nl += len(lines)
        scenes.append(dict(env=env, flashback=bool(s.get("flashback")), chars=chars,
                           set=[q for q in (_prop(p, len(lines)) for p in (s.get("set") or [])[:8]) if q], lines=lines))
    if not 8 <= nl <= 16:
        raise ValueError(f"line count {nl}")
    if not 55 <= words <= 150:
        raise ValueError(f"word count {words}")
    first = scenes[0]["lines"][0]
    if first["speaker"] == "Narrator":
        raise ValueError("the first line must be a character's dramatic line, not narration")
    if len(first["text"].split()) > 11:
        raise ValueError("hook too long (max 9-10 words)")
    first["frame"] = "close"
    if first["tension"] < 0.6:
        first["tension"] = 0.75
    # defaults: tension ramp, framing rhythm, impact on the line before the last if none
    k = 0
    allines = [ln for s in scenes for ln in s["lines"]]
    for i, ln in enumerate(allines):
        if ln["tension"] < 0:
            ln["tension"] = round(0.35 + 0.55 * i / max(1, len(allines) - 1), 2) if i < len(allines) - 1 else 0.3
        if not ln["frame"]:
            ln["frame"] = "wide" if i == 0 or ln["speaker"] == "Narrator" else ("close" if i % 2 else "medium")
    if not any(l["impact"] for l in allines):
        allines[max(0, int(len(allines) * 0.72))]["impact"] = True
    title = re.sub(r"\s+", " ", str(d.get("title", "")).strip())[:95]
    if len(title) < 12:
        raise ValueError("title too short")
    pov = str(d.get("pov") or "").strip()[:64] or title[:60]
    tags = [str(t).strip()[:40] for t in (d.get("tags") or []) if str(t).strip()][:15]
    clean = [re.sub(r"[^A-Za-z0-9_\u0900-\u097F]", "", str(h)) for h in (d.get("hashtags") or [])]    # keep Hindi vowel signs
    hashtags = ["#" + h for h in clean if h][:5]
    ec = re.sub(r"[^\u0900-\u097F0-9?!.,' :]", "", str(d.get("end_card") or "")).strip()[:44] or "कौन सही था? कमेंट करें"
    tt = re.sub(r"[^\u0900-\u097F0-9?!.' ]", "", str(d.get("thumb_text") or "")).strip()
    tt = " ".join(tt.split()[:4]) or "कौन सही था?"
    return dict(title=title, pov=pov, thumb_text=tt, end_card=ec, description=str(d.get("description", "")).strip(), tags=tags, hashtags=hashtags,
                sources=[str(x) for x in (d.get("sources") or [])][:4], cast=cast, custom_props=custom, scenes=scenes)


def write(topic, style="faceoff", tries=4):
    last = None
    for a in range(tries):
        try:
            prompt = _prompt(topic, style) + (f"\n\nYour previous attempt was rejected: {last}. Fix exactly that." if last else "")
            d = llm.generate_json(prompt)
            return validate(d)
        except Exception as e:
            last = str(e)[:200]
            print(f"[script] attempt {a + 1} failed: {last}")
    raise RuntimeError(f"script failed: {last}")
