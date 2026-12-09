# Long-form devotional videos

`python -m devotional.main` makes a 16:9 retro slideshow (slow zoom, soft blur/bloom, warm faded colour, film grain,
crossfades) with looping devotional music, then uploads it. Existing Shorts code (`talebot/`) is untouched.

Layouts (see `devotional/config.py`, add your own themes there):
- `words`  - full-frame art + a big serif word that changes (FAITH -> SURRENDER -> DESTINY)
- `framed` - art in a centre panel over a blurred lotus background + corner text (11:11)

Images: Wikimedia Commons + Openverse (no key). Optional secrets `PIXABAY_API_KEY`, `PEXELS_API_KEY` add more.
Adobe Stock has no free API, so it is not used. Credits are added to the video description automatically.

Workflow: copy `devotional/workflow/devotional-long.yml` to `.github/workflows/devotional-long.yml` (the push token had no `workflow` scope, so it could not be added there directly).

Music: put mp3s in `music/devotional/` (one picked at random, looped, faded in/out).

Local test without internet/upload: `IMAGES_DIR=./some_pics VIDEO_SECONDS=20 DRY_RUN=1 python -m devotional.main`
