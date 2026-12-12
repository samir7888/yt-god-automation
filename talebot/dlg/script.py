"""Script writer: English POV dialogue Shorts with full scene direction. Calls the free LLM, validates and repairs."""
import json, re
from .. import llm
from . import toon, env as envmod, props as propmod, voices, score

PROP_NAMES = [n for n in propmod.LIB]
TOPIC_HINT = ""

PROMPT = r'''You are the head writer and director of a hit YouTube Shorts channel that retells Hindu epics as short animated DIALOGUE scenes with different voices (think: two characters in a tense, funny or devastating face-off, POV style). Your scripts must make a stranger STOP scrolling in 2 seconds, stay to the last word, and feel goosebumps at the end.

TOPIC: {topic}

=== THE SCRIPT (this is 80% of the video) ===
FORMAT: a spoken DIALOGUE between 2-3 characters (optionally one "Narrator" with at most 2 short lines: an opener and/or a closer). 13-18 lines. 120-160 words in total (about 50-60 seconds spoken). Every line is a SHOT.
HOOK (line 1, max 12 words): an accusation, threat, shocking confession or impossible situation, said by a character - never narration, never "Once upon a time", never a greeting. It must create a question in the viewer's head. e.g. "You dare lecture ME about dharma, Madhav?"
ESCALATION: every line raises the stakes or changes the power balance. Rule of three. Short lines (3-16 words), strong verbs, concrete details (names, numbers, objects, places), no exposition dumps, no lines that merely agree or repeat. Let characters interrupt, mock, plead, bargain.
VOICES: each character has a distinct diction and attitude (e.g. Karna: proud, bitter, formal; Krishna: calm, wry, devastating - he answers with questions; Arjuna: torn, young; Ravana: booming arrogance; Hanuman: fierce, devoted, funny; Draupadi: fiery; Bhishma: weary and regal; Duryodhana: smug). Nobody speaks like a textbook.
TURN: around 60-70% a reversal or a question the other side cannot answer.
THE KNIFE: one devastating line, short and quotable.
ENDING (last line, max 8 words): a mic-drop with irony, prophecy or cost. It should land like a bell: silence after it. No moral lecture, no "and that's why...", no "follow for more", no question to the viewer.
ACCURACY: use the real, well-known story beats of the epic (mention the parva/kanda in "sources"). Dramatise the words, but never invent plot facts. Reverent toward gods and scriptures; no mockery of faith, no politics, no graphic gore.
TEXT: plain English, spoken style. Use "!" and "?" and CAPS on one key word for emphasis sparingly. No stage directions or names inside "text". No emojis.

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
Each shot (line): {{"speaker": name or "Narrator", "text": "...", "emotion": one of {emotions}, "gesture": one of {gestures}, "frame": "close|medium|wide|over", "react": {{"name": listener, "emotion": ...}} (optional), "tension": 0-1, "impact": true only on 1-3 big reveal lines, "pause": seconds of silence after the line (0.1-0.7; longer before the knife/ending), "sfx": [{{"name": one of {sfx}, "at_word": w}}] (optional), "props": [timed event props like the set items]}}
Direction rules: frame "close" for emotional / confrontational lines, "wide" for the first line of a scene and for reveals, "medium"/"over" otherwise. Vary gestures (point, raise_finger, fist, shrug, hands_up, chest, spread, pray, clutch, point_up, hold, head_down). The first line should be "close" or "medium" with a high tension (0.6+). tension should rise toward the end and drop only in the last line.

=== SEO ===
"title": max 68 chars. Front-load the main keywords (character names + epic, e.g. "Karna vs Krishna: ...Mahabharata") then a curiosity hook; honest, no lies; 1 emoji at most.
"pov": the on-screen caption, reference style: "POV: Karna lectures Krishna about rules" (max 60 chars).
"description": 3 short paragraphs: (1) a hook line + what happens, with the keywords naturally; (2) the story context in 2 sentences (which parva/kanda); (3) one line inviting comments (a question about who was right).
"tags": 12-15 search tags (mix of short and long-tail, English). "hashtags": 3-5 like "#Mahabharata". "sources": list of the source texts. "thumb_text": 2-4 words in CAPS for the thumbnail, the biggest tension of the story (e.g. "HE KNEW. HE GAVE.").

OUTPUT: JSON only with keys: title, pov, thumb_text, description, tags, hashtags, sources, cast, custom_props, scenes.'''


def _prompt(topic):
    return PROMPT.format(topic=topic, kinds="|".join(envmod.KINDS), times="|".join(envmod.TIMES), fx="|".join(envmod.FX),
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
    if not 1 <= len(scenes_in) <= 4:
        raise ValueError("scene count")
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
        lines = []
        raw_lines = [l for l in (s.get("lines") or []) if isinstance(l, dict) and str(l.get("text", "")).strip()]
        for l in raw_lines:
            sp = str(l.get("speaker", "")).strip()
            if sp != "Narrator" and sp not in cast:
                raise ValueError(f"unknown speaker {sp}")
            text = re.sub(r"\s+", " ", str(l["text"]).strip())
            text = re.sub(r"[^\x20-\x7E\u2018\u2019\u201C\u201D\u2014\u2013\u2026]", "", text)
            n = len(text.split())
            if n < 2 or n > 24:
                raise ValueError(f"line length {n}: {text[:40]}")
            emo = l.get("emotion") if l.get("emotion") in (list(toon.EMO) + list(voices.EMO)) else "neutral"
            react = l.get("react") if isinstance(l.get("react"), dict) and l["react"].get("name") in cast else None
            lines.append(dict(
                speaker=sp, text=text, emotion=emo, gesture=l.get("gesture") if l.get("gesture") in toon.GESTURES else "idle",
                frame=l.get("frame") if l.get("frame") in ("close", "medium", "wide", "over") else None,
                react=dict(name=react["name"], emotion=react.get("emotion", "neutral")) if react else None,
                tension=_num(l.get("tension"), 0, 1, -1), impact=bool(l.get("impact")), pause=_num(l.get("pause"), 0.0, 1.2, 0.22),
                sfx=[dict(name=x["name"], at_word=int(_num(x.get("at_word"), 0, 30, 0))) for x in (l.get("sfx") or [])
                     if isinstance(x, dict) and x.get("name") in score.SFX][:3],
                props=[q for q in (_prop(p, len(raw_lines)) for p in (l.get("props") or [])[:4]) if q]))
            words += n
        if not lines:
            raise ValueError(f"scene {si} has no lines")
        nl += len(lines)
        scenes.append(dict(env=env, flashback=bool(s.get("flashback")), chars=chars,
                           set=[q for q in (_prop(p, len(lines)) for p in (s.get("set") or [])[:8]) if q], lines=lines))
    if not 9 <= nl <= 24:
        raise ValueError(f"line count {nl}")
    if not 70 <= words <= 230:
        raise ValueError(f"word count {words}")
    first = scenes[0]["lines"][0]
    if first["speaker"] == "Narrator" and len(first["text"].split()) > 14:
        raise ValueError("hook too long")
    if len(first["text"].split()) > 16:
        raise ValueError("hook too long")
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
    hashtags = [("#" + re.sub(r"\W", "", str(h))) for h in (d.get("hashtags") or []) if re.sub(r"\W", "", str(h))][:5]
    tt = re.sub(r"[^A-Za-z0-9?!.' ]", "", str(d.get("thumb_text") or "")).strip().upper()
    tt = " ".join(tt.split()[:4]) or "WHO WAS RIGHT?"
    return dict(title=title, pov=pov, thumb_text=tt, description=str(d.get("description", "")).strip(), tags=tags, hashtags=hashtags,
                sources=[str(x) for x in (d.get("sources") or [])][:4], cast=cast, custom_props=custom, scenes=scenes)


def write(topic, tries=4):
    last = None
    for a in range(tries):
        try:
            prompt = _prompt(topic) + (f"\n\nYour previous attempt was rejected: {last}. Fix exactly that." if last else "")
            d = llm.generate_json(prompt)
            return validate(d)
        except Exception as e:
            last = str(e)[:200]
            print(f"[script] attempt {a + 1} failed: {last}")
    raise RuntimeError(f"script failed: {last}")
