"""Hindi voice-over, one clip per scene (so visuals can be timed exactly to the narration)."""
import asyncio, os, subprocess
import edge_tts

VOICE = os.environ.get("TTS_VOICE", "hi-IN-MadhurNeural")   # deep male. Alternative: hi-IN-SwaraNeural
FALLBACK = "hi-IN-SwaraNeural" if "Madhur" in VOICE else "hi-IN-MadhurNeural"
RATE = os.environ.get("TTS_RATE", "-3%")
PITCH = os.environ.get("TTS_PITCH", "-2Hz")


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=nw=1:nk=1", path])
    return float(out.decode().strip())


def _one(text, path):
    async def go(voice):
        await edge_tts.Communicate(text, voice, rate=RATE, pitch=PITCH).save(path)
    last = None
    for voice in (VOICE, VOICE, FALLBACK):
        try:
            asyncio.run(go(voice))
            if os.path.getsize(path) > 2000:
                return
        except Exception as e:
            last = e
    raise RuntimeError(f"TTS failed: {last}")


def synthesize_scenes(narrations, outdir):
    os.makedirs(outdir, exist_ok=True)
    paths = []
    for i, t in enumerate(narrations):
        p = os.path.join(outdir, f"voice{i:02d}.mp3")
        _one(t, p)
        paths.append(p)
    return paths
