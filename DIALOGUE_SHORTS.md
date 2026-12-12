# English POV-dialogue Shorts (new default for `python -m talebot.main`)

`tale-shorts.yml` already runs `python -m talebot.main`, which now builds the new format. `STYLE=classic` restores the old
Hindi narration pipeline. No workflow change is needed (fonts-noto-core and ffmpeg are already installed there).

Pipeline (`talebot/dlg/`):
| step | file | what it does |
|---|---|---|
| topic | `topics.py` | 40 two/three-person confrontations from the Mahabharata, Ramayana and Puranas, no repeats |
| script | `script.py` | LLM writes the dialogue AND the direction (cast looks, scenes, framing, gestures, props pinned to words). Strict validation + retries |
| voices | `voices.py` | one neural voice per character (edge-tts), per-line emotion (rate/pitch/volume), divine/dark voice FX, word timings, lip-sync envelope |
| look | `toon.py`, `env.py`, `props.py` | big-head characters (googly eyes, lip-sync, gestures), 9 layered environments x 6 times of day with particles, 44 built-in SVG props + SVGs invented by the writer |
| music | `score.py` | original procedural score that follows the story tension: drone, choir pad, heartbeat, dhol, sitar motif, risers, braams on reveals, gong; plus synthesized SFX |
| film | `render.py` | shot-per-line timeline, camera framing (wide/medium/over/close), word-by-word captions, POV title, flashback sepia, mix at -16 LUFS with ducking |

Env knobs: `DLG_WIDTH` (render width, default 1080), `DRY_RUN=1`, `STYLE=classic`, `YT_CATEGORY`.
Offline test without LLM/TTS: see `talebot/dlg/samples.py` (a full example script).
