"""Voice casting + per-line TTS with prosody, word timings (for captions and prop sync) and a lip-sync envelope.

Every character gets its own neural voice; each line is delivered with its emotion (rate / pitch / volume),
then an ffmpeg voice FX is applied for gods (aura), demons (low + gritty) or narrators.
"""
import asyncio, os, subprocess, json
import numpy as np
import edge_tts

# archetype -> candidate voices (first one that works is used).
# Edge TTS has only two native Hindi voices (Madhur, Swara). The "Multilingual" voices also speak Hindi and give other
# characters their own timbre; they may carry a slight accent. HINDI_NATIVE=1 forces Madhur/Swara only (pitch-varied).
_M, _F = "hi-IN-MadhurNeural", "hi-IN-SwaraNeural"
VOICES = {
    "narrator":   [_F],
    "hero":       [_M],
    "proud":      [_M],
    "calm_god":   ["en-US-BrianMultilingualNeural", _M],
    "villain":    ["de-DE-FlorianMultilingualNeural", _M],
    "elder":      ["en-US-AndrewMultilingualNeural", _M],
    "young":      ["en-AU-WilliamMultilingualNeural", _M],
    "woman":      [_F],
    "queen":      ["en-US-EmmaMultilingualNeural", _F],
    "wise_woman": ["en-US-AvaMultilingualNeural", _F],
    "default":    [_M],
}
if os.environ.get("HINDI_NATIVE") == "1":
    VOICES = {k: [v[-1]] for k, v in VOICES.items()}
# archetype -> (base rate %, base pitch Hz, ffmpeg fx)
PROFILE = {
    "narrator": (2, -4, ""), "hero": (4, 0, ""), "proud": (2, -7, ""), "calm_god": (-2, -6, "divine"),
    "villain": (-2, -12, "dark"), "elder": (-4, -8, ""), "young": (8, 8, ""), "woman": (4, 0, ""),
    "queen": (0, -4, ""), "wise_woman": (-2, -2, "divine"), "default": (4, 0, ""),
}
# emotion -> (rate delta %, pitch delta Hz, volume delta %)
EMO = {
    "neutral": (0, 0, 0), "calm": (-6, -3, -4), "angry": (8, 6, 12), "shout": (10, 8, 20), "sad": (-14, -8, -10),
    "grief": (-18, -10, -14), "smug": (-6, -2, 0), "mock": (-2, 4, 0), "shock": (10, 12, 8), "fear": (14, 12, -4),
    "joy": (8, 8, 6), "determined": (-4, -4, 8), "whisper": (-12, -6, -45), "awe": (-14, 2, -6), "joy_loud": (10, 10, 12),
}
FPS = 30


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path])
    return float(out.decode().strip())


def casting(cast):
    """cast: {name: {voice: archetype, ...}} -> {name: archetype} making sure no two speakers share a voice."""
    out, used = {}, {}
    for name, spec in cast.items():
        a = spec.get("voice") if spec.get("voice") in VOICES else ("woman" if spec.get("gender") == "female" else "hero")
        # different people must sound different: rotate to a sibling archetype if the voice is already taken
        pool = VOICES[a]
        if pool[0] in used and used[pool[0]] != name:
            for alt in ("hero", "young", "proud", "elder", "villain", "calm_god"):
                if VOICES[alt][0] not in used and not (spec.get("gender") == "female"):
                    a = alt
                    break
        used[VOICES[a][0]] = name
        out[name] = a
    return out


def _fmt(v, unit):
    return f"{'+' if v >= 0 else ''}{int(round(v))}{unit}"


async def _synth(text, voice, rate, pitch, vol, path):
    com = edge_tts.Communicate(text, voice, rate=_fmt(rate, "%"), pitch=_fmt(pitch, "Hz"), volume=_fmt(vol, "%"),
                               boundary="WordBoundary")
    words = []
    with open(path, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append((ch["offset"] / 1e7, ch["duration"] / 1e7, ch["text"]))
    return words


def _trim_fx(src, dst, fx):
    chain = ["silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.02",
             "areverse", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05", "areverse"]
    if fx == "divine":
        chain += ["aecho=0.8:0.6:70|140:0.28|0.16", "equalizer=f=3500:t=q:w=1.2:g=2.5", "highpass=f=90"]
    elif fx == "dark":
        chain += ["equalizer=f=110:t=q:w=1:g=5", "aecho=0.8:0.5:40:0.22", "lowpass=f=7500"]
    elif fx == "far":
        chain += ["lowpass=f=2600", "aecho=0.8:0.7:120|240:0.35|0.2", "volume=0.8"]
    chain.append("loudnorm=I=-16:TP=-1.5:LRA=9")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", ",".join(chain), "-ar", "44100", "-ac", "1", dst], check=True)


def envelope(path):
    """Mouth-openness 0..1 per video frame from the audio's loudness (cheap but convincing lip-sync)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32)
    hop = 16000 // FPS
    n = len(x) // hop
    if n == 0:
        return np.zeros(1)
    e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1))
    e = e / (np.percentile(e, 92) + 1e-6)
    e = np.clip(e, 0, 1.0) ** 0.8
    e = np.convolve(e, [0.25, 0.5, 0.25], mode="same")         # soften flapping
    return np.where(e < 0.08, 0, e)


def _fallback_words(text, dur):
    ws = text.split()
    tot = sum(len(w) + 1 for w in ws)
    t, out = 0.0, []
    for w in ws:
        d = dur * (len(w) + 1) / tot
        out.append((t, d, w)); t += d
    return out


def line_words(text, words, dur):
    """Align the TTS word boundaries to the visible words of the script text (keeps punctuation for captions)."""
    vis = text.split()
    if len(words) == len(vis):
        return [(w[0], w[1], v) for w, v in zip(words, vis)]
    if words and abs(len(words) - len(vis)) <= max(2, len(vis) // 4):         # near-miss: spread proportionally
        return _spread(vis, words)
    return _fallback_words(text, dur)


def _spread(vis, words):
    out = []
    for i, v in enumerate(vis):
        j = min(len(words) - 1, int(i * len(words) / len(vis)))
        out.append((words[j][0], words[j][1], v))
    return out


def synthesize(lines, cast, outdir):
    """lines: [{speaker, text, emotion}] -> list of dict(path, dur, words, env). Raises if TTS keeps failing."""
    os.makedirs(outdir, exist_ok=True)
    cs = casting(cast)
    res = []
    for i, ln in enumerate(lines):
        arch = cs.get(ln["speaker"], "narrator" if ln["speaker"] == "Narrator" else "default")
        if ln["speaker"] == "Narrator":
            arch = "narrator"
        rate0, pitch0, fx = PROFILE[arch]
        er, ep, ev = EMO.get(ln.get("emotion", "neutral"), EMO["neutral"])
        raw, fin = os.path.join(outdir, f"l{i:02d}.mp3"), os.path.join(outdir, f"l{i:02d}.wav")
        fxn = ln.get("fx") or fx
        words, last = None, None
        for voice in VOICES[arch] + VOICES["default"]:
            for attempt in range(2):
                try:
                    words = asyncio.run(_synth(ln["text"], voice, rate0 + er, pitch0 + ep, ev, raw))
                    if os.path.getsize(raw) > 1500:
                        break
                    words = None
                except Exception as e:
                    last = e
                    words = None
            if words is not None:
                break
        if words is None:
            raise RuntimeError(f"TTS failed for line {i}: {last}")
        _trim_fx(raw, fin, fxn)
        d = duration(fin)
        # word times were measured on the untrimmed clip: shift by the leading silence we removed
        lead = max(0.0, (words[0][0] if words else 0.0) - 0.02)
        words = [(max(0.0, w[0] - lead), w[1], w[2]) for w in words]
        res.append(dict(path=fin, dur=d, words=line_words(ln["text"], words, d), env=envelope(fin), voice=voice, arch=arch))
        print(f"[tts] {i:02d} {ln['speaker']:<10} {arch:<9} {voice:<22} {d:4.1f}s  {ln['text'][:50]}")
    return res
