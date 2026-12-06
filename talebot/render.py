"""Timeline: align animated scenes to the narration, pipe frames to FFmpeg with the audio mix."""
import math, subprocess
from .anim.engine import Stage, blend, FPS
from .anim.world import W, H
from .voice import duration
from . import audio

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

    voice = audio.build_voice_track(audio_paths, seg, workdir)
    inputs, fc = audio.audio_inputs_and_filter(voice, total, music_dir)
    vf = "[0:v]vignette=angle=PI/4.5,eq=contrast=1.05:saturation=1.08,noise=alls=4:allf=t,format=yuv420p[v]"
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
        p.stdin.write(img.tobytes())
        if f % 150 == 0:
            print(f"[render] frame {f}/{frames} (scene {cur + 1}/{n})")
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding")
    return total, starts
