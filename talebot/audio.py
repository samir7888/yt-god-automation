"""Audio: voice track assembly + music mix with ducking."""
import glob, math, os, random, subprocess, wave
import numpy as np
from .voice import duration

PRE, POST = 0.06, 0.14
MUSIC_LUFS = os.environ.get("MUSIC_LUFS", "-27")   # background music loudness; voice is -16 LUFS, so music sits ~11 dB below it
MUSIC_FILE = os.environ.get("MUSIC_FILE", "")      # optional: force one track from music/


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-800:])


def build_voice_track(audio_paths, seg_lens, workdir):
    os.makedirs(workdir, exist_ok=True)
    padded = []
    for i, (a, seg) in enumerate(zip(audio_paths, seg_lens)):
        o = os.path.join(workdir, f"pad{i:02d}.wav")
        run(["ffmpeg", "-y", "-v", "error", "-i", a, "-af",
             f"aformat=sample_rates=44100:channel_layouts=stereo,adelay={int(PRE*1000)}|{int(PRE*1000)},"
             f"apad=whole_dur={seg:.3f}", "-t", f"{seg:.3f}", o])
        padded.append(o)
    lst = os.path.join(workdir, "voice_list.txt")
    with open(lst, "w") as f:
        for p in padded:
            f.write(f"file '{os.path.abspath(p)}'\n")
    out = os.path.join(workdir, "voice_full.wav")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    return out


def pick_music(music_dir="music"):
    tracks = [p for ext in ("mp3", "wav", "m4a", "ogg") for p in glob.glob(os.path.join(music_dir, f"*.{ext}"))]
    if MUSIC_FILE:
        forced = [t for t in tracks if os.path.basename(t) == MUSIC_FILE]
        if forced:
            return forced[0]
    return random.choice(tracks) if tracks else None


def audio_inputs_and_filter(voice, total, music_dir="music", sfx=None):
    """Returns (extra ffmpeg input args after the video input, filter_complex string, audio input index base)."""
    music = pick_music(music_dir)
    if music:
        mdur = duration(music)
        start = random.uniform(0, max(0.0, mdur - total - 1))
        inputs = ["-i", voice, "-ss", f"{start:.2f}", "-i", music] + (["-i", sfx] if sfx else [])
        mix_in = "[v1][duck]" + ("[fx]" if sfx else "")
        n_in = 3 if sfx else 2
        fc = (f"[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=0:{total:.3f},asplit=2[v1][v2];"
              f"[2:a]loudnorm=I={MUSIC_LUFS}:TP=-3:LRA=7,aloop=loop=-1:size=2000000000,atrim=0:{total:.3f},"
              f"afade=t=in:d=1.5,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5[m];"
              f"[m][v2]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=400[duck];"
              + (f"[3:a]volume=0.8[fx];" if sfx else "")
              + f"{mix_in}amix=inputs={n_in}:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        print("[audio] no music found in music/ - voice only")
        inputs = ["-i", voice] + (["-i", sfx] if sfx else [])
        fc = (f"[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=0:{total:.3f}[v1];"
              + (f"[2:a]volume=0.8[fx];[v1][fx]amix=inputs=2:duration=first:normalize=0[a]" if sfx else "[v1]anull[a]"))
    return inputs, fc


# ----------------------------------------------------------------------------- sound effects
SR = 44100


def _env(n, a=0.01, r=0.3):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / r)


def _whoosh(d=0.55):
    n = int(SR * d)
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, n)
    k = np.exp(-((np.arange(n) / n - 0.5) ** 2) / 0.05)           # swell in the middle
    # crude moving band: mix of low-passed (slow) and high-passed noise
    lo = np.convolve(x, np.ones(40) / 40, mode="same")
    hi = x - np.convolve(x, np.ones(6) / 6, mode="same")
    sweep = np.linspace(0, 1, n)
    return (lo * (1 - sweep) * 2.2 + hi * sweep * 0.5) * k * 0.55


def _boom(d=1.1):
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 95 * np.exp(-t * 3.2) + 38
    ph = 2 * np.pi * np.cumsum(f) / SR
    rng = np.random.default_rng(2)
    return (np.sin(ph) * 0.95 + rng.normal(0, 0.25, n) * np.exp(-t * 14)) * _env(n, 0.003, 0.38)


def _shimmer(d=0.9):
    n = int(SR * d)
    t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1318, .5), (1760, .4), (2349, .3), (3136, .2)))
    return y * _env(n, 0.02, 0.28) * 0.28


SFX = {"whoosh": _whoosh, "boom": _boom, "shimmer": _shimmer}


def build_sfx_track(events, total, path):
    """events: [(time_s, name, gain)] -> mono 44.1 kHz wav the length of the video."""
    buf = np.zeros(int(total * SR) + SR)
    cache = {}
    for t, name, g in events:
        if name not in cache:
            cache[name] = SFX[name]()
        a = int(max(0, t) * SR)
        w = cache[name] * g
        buf[a:a + len(w)] += w[:len(buf) - a]
    buf = np.tanh(buf) * 0.9
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((buf * 32767).astype(np.int16).tobytes())
    return path
