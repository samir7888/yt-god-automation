# Shorts upgrade: what changed and why

Reference style: Hindi narrated explainer, flat vector scenes, recurring character designs, glowing gold ring, gold chapter title,
caption box with gold keywords, a new visual every 2-4 seconds.

| Problem in the old Shorts | Fix |
|---|---|
| No on-screen text at all | `talebot/captions.py`: Hindi caption box synced to the voice, gold keywords, gold chapter header (`label`) |
| 0.5 s of dead air per scene + TTS silence | tighter padding (`audio.PRE/POST`), `voice._trim` cuts silence, voice rate +7 % |
| One static shot per 5-6 s scene | scenes are 5-10 words (20-26 per video); `Stage.plan_cuts` adds a hard re-framing cut to every scene >= 3.2 s |
| Scenes without actors were empty skies | `anim/symbols.py`: glowing medallions (20 icons: chakra, trident, lotus, question, hourglass...) |
| Gods looked shocked / generic | new `serene` emotion, spiky sun-ring (prabhamandal) behind any character with `aura`, characters 12 % bigger |
| Silent transitions | whoosh on cuts, boom on impacts, shimmer on medallion pops (`audio.build_sfx_track`, generated, no copyright) |
| Script: slow, generic | new prompt: hook -> open loop -> escalating beats -> twist -> payoff -> loop-back + CTA, "change something every scene" |
| Topics | 20 curiosity-format topics (rankings, "who was stronger", mysteries) added to `topics.py` |
| Metadata | description starts with the hook, adds an English keyword line and follow CTA |

Test offline: see `/talebot` modules; captions need `fonts-noto-core` + `libraqm0` (already in `tale-shorts.yml`).

## Round 2: music level, thumbnail, puppet polish
- **Music:** one random track from `music/` (or force one with `MUSIC_FILE="name.mp3"`), loudness-normalised to `MUSIC_LUFS` (default -27, about 11 dB under the voice) and ducked further while the voice speaks.
- **Thumbnail** (`talebot/thumbnail.py`, `Stage.thumb_shot/pick_hero`): tight head-and-shoulders shot of the hero character in a face-forward pose, glowing rays, giant yellow/white outlined Hindi headline, red "अनसुनी कथा" badge, vignette. Always < 2 MB.
- **Puppets:** shaded limbs with highlights, bangles/anklets/thumbs, gradient skin and cloth, jewelled necklace and belt, blush, earrings, tilak, eyelids, taller multi-tier jewelled kirita crown.

## Round 3: pacing and medallion size
- Voice back to normal speed (`TTS_RATE` default `+0%`), more breathing room between scenes (`PRE/POST` 0.12 s / 0.32 s).
- Script prompt now asks for 16-22 scenes of 7-12 words (130-170 words, ~60-70 s) in an unhurried storyteller voice.
- Re-framing jump-cuts only on scenes longer than ~4.6 s (was 3.2 s), so shots last longer.
- Medallions shrunk (r 290 -> 185 alone, 235 -> 165 behind a character).
