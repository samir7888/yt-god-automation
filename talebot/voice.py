"""Hindi voice-over, one clip per scene (so visuals can be timed exactly to the narration)."""
import asyncio, os, subprocess
import edge_tts

VOICE = os.environ.get("TTS_VOICE", "hi-IN-MadhurNeural")   # deep male. Alternative: hi-IN-SwaraNeural
FALLBACK = "hi-IN-SwaraNeural" if "Madhur" in VOICE else "hi-IN-MadhurNeural"
RATE = os.environ.get("TTS_RATE", "+0%")
PITCH = os.environ.get("TTS_PITCH", "-2Hz")


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=nw=1:nk=1", path])
    return float(out.decode().strip())


def _trim(path):
    """Cut the silence edge-tts leaves before/after speech (it adds dead air to every scene)."""
    tmp = path + ".trim.mp3"
    af = ("silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.03,"
          "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06,areverse")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-af", af, "-c:a", "libmp3lame", "-q:a", "3", tmp])
    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 1500:
        os.replace(tmp, path)


def _one(text, path):
    async def go(voice):
        await edge_tts.Communicate(text, voice, rate=RATE, pitch=PITCH).save(path)
    last = None
    for voice in (VOICE, VOICE, FALLBACK):
        try:
            asyncio.run(go(voice))
            if os.path.getsize(path) > 2000:
                _trim(path)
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
