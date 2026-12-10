"""Timeline: align animated scenes to the narration, pipe frames to FFmpeg with the audio mix."""
import math, os, subprocess
import numpy as np
from .anim.engine import Stage, blend, FPS
from .anim.world import W, H
from .voice import duration
from . import audio, captions

T = 0.5       # transition length
TAIL = 1.0    # hold at the end


def render(stage, audio_paths, scenes, out_path, workdir="work/tmp", music_dir="music"):
    durs = [duration(a) for a in audio_paths]
    seg = [audio.PRE + d + audio.POST for d in durs]
    starts = [sum(seg[:i]) for i in range(len(seg))]
    n = len(seg)
    D = [seg[i] + (T if i < n - 1 else TAIL) for i in range(n)]
    total = sum(seg) + TAIL
    frames = int(math.ceil(total * FPS))

    os.makedirs(workdir, exist_ok=True)
    stage.plan_cuts(D)
    caps = captions.Timeline(scenes, durs, audio.PRE)

    events = []
    for i, sc in enumerate(scenes):
        if i > 0:
            events.append((starts[i] - 0.05, "whoosh", 0.45))
        if sc.get("shake"):
            events.append((starts[i] + 0.25, "boom", 0.9))
        if sc.get("symbol"):
            events.append((starts[i] + 0.05, "shimmer", 0.8))
        if sc.get("cut_at"):
            events.append((starts[i] + sc["cut_at"] - 0.04, "whoosh", 0.22))
    sfx = audio.build_sfx_track(events, total, os.path.join(workdir, "sfx.wav"))

    voice = audio.build_voice_track(audio_paths, seg, workdir)
    inputs, fc = audio.audio_inputs_and_filter(voice, total, music_dir, sfx=sfx)
    vf = "[0:v]vignette=angle=PI/4.5,eq=contrast=1.05:saturation=1.08,noise=alls=2:allf=t,format=yuv420p[v]"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"] + inputs + [
           "-filter_complex", vf + ";" + fc, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cur = 0
    for f in range(frames):
        t = f / FPS
        while cur + 1 < n and t >= starts[cur + 1]:
            cur += 1
        lt = t - starts[cur]
        img = stage.frame(cur, lt, D[cur])
        if cur > 0 and lt < T:
            prev = stage.frame(cur - 1, t - starts[cur - 1], D[cur - 1])
            img = blend(prev, img, lt / T, scenes[cur]["transition"])
        img = caps.apply(np.ascontiguousarray(img), cur, lt)
        p.stdin.write(img.tobytes())
        if f % 150 == 0:
            print(f"[render] frame {f}/{frames} (scene {cur + 1}/{n})")
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding")
    return total, starts
