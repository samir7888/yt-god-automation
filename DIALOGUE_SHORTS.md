# Hindi POV-dialogue Shorts (default for `python -m talebot.main`)

`tale-shorts.yml` already runs `python -m talebot.main`, which now builds the new format. `STYLE=classic` restores the old
Hindi narration pipeline. No workflow change is needed (fonts-noto-core and ffmpeg are already installed there).

Pipeline (`talebot/dlg/`):
| step | file | what it does |
|---|---|---|
| topic | `topics.py` | 40 two/three-person confrontations from the Mahabharata, Ramayana and Puranas, no repeats |
| script | `script.py` | LLM writes the dialogue AND the direction (cast looks, scenes, framing, gestures, props pinned to words). Strict validation + retries |
| voices | `voices.py` | Hindi voices per character (native Madhur/Swara + multilingual voices; `HINDI_NATIVE=1` = native only), per-line emotion (rate/pitch/volume), divine/dark voice FX, word timings, lip-sync envelope |
| look | `toon.py`, `env.py`, `props.py` | big-head characters (googly eyes, lip-sync, gestures), 9 layered environments x 6 times of day with particles, 44 built-in SVG props + SVGs invented by the writer |
| music | `score.py` | original procedural score that follows the story tension: drone, choir pad, heartbeat, dhol, sitar motif, risers, braams on reveals, gong; plus synthesized SFX |
| film | `render.py` | shot-per-line timeline, camera framing (wide/medium/over/close), word-by-word captions, POV title, flashback sepia, mix at -16 LUFS with ducking |

Scripts are Hindi (Devanagari), 3-5 scenes, 10-14 short lines (~32-45 s), with "cutaway" shots of key objects.
Animation: walk-ins, lunge/hop/tremble acting, comic emotes, speed lines, scene-change punches, cutaway reveals.

## Why views were low (audit, Dec 2026)
1. Uploads have failed since 20 Dec 16:20 UTC, 7 days after the last token test: very likely the OAuth app is in "Testing"
   mode (refresh token dies after 7 days). Publish the consent screen, create a new REFRESH_TOKEN.
2. Videos opened with a black fade and silence, ended with a fade and dead tail. Fixed: instant hook, loop-friendly cut.
3. Several formats/languages on one channel give YouTube no clear audience. Keep this channel to one format.

Env knobs: `DLG_WIDTH` (render width, default 1080), `DRY_RUN=1`, `STYLE=classic`, `YT_CATEGORY`.
Offline test without LLM/TTS: see `talebot/dlg/samples.py` (a full example script).
