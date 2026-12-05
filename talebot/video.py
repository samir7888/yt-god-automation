"""Video agent: cinematic camera moves on each illustration, timed to the narration,
transitions between scenes, colour grade + vignette + grain, and music ducked under the voice."""
import glob, math, os, random, subprocess
from .voice import duration

FPS, W, H = 30, 1080, 1920
T = 0.5        # transition length
PRE, POST = 0.30, 0.20   # silence before / after each scene's narration
TAIL = 0.9     # hold on the last frame


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-800:])


def cam_filter(camera, fx, fy, n, shake):
    e = f"(1-cos(PI*on/{n}))/2"            # ease in-out 0..1
    fx, fy = f"{fx:.3f}", f"{fy:.3f}"
    amp = 14
    if camera in ("zoom_in", "push_in"):
        k = 0.55 if camera == "push_in" else 0.30
        z = f"(1+{k}*{e})"
        cx, cy = f"(0.5+({fx}-0.5)*{e})", f"(0.5+({fy}-0.5)*{e})"
        x, y = f"{cx}*iw-iw/{z}/2", f"{cy}*ih-ih/{z}/2"
    elif camera == "zoom_out":
        z = f"(1.30-0.30*{e})"
        cx, cy = f"({fx}+(0.5-{fx})*{e})", f"({fy}+(0.5-{fy})*{e})"
        x, y = f"{cx}*iw-iw/{z}/2", f"{cy}*ih-ih/{z}/2"
    elif camera in ("pan_left", "pan_right"):
        z = "1.40"
        p = f"(1-{e})" if camera == "pan_left" else e
        x, y = f"(iw-iw/{z})*{p}", f"{fy}*ih-ih/{z}/2"
    else:  # tilt_up / tilt_down
        z = "1.40"
        p = f"(1-{e})" if camera == "tilt_up" else e
        x, y = f"{fx}*iw-iw/{z}/2", f"(ih-ih/{z})*{p}"
    if shake:
        x += f"+{amp}*sin(on*1.9)"
        y += f"+{amp}*cos(on*2.3)"
    x = f"clip({x},0,iw-iw/{z})"
    y = f"clip({y},0,ih-ih/{z})"
    return (f"scale={W*2}:{H*2}:flags=lanczos,setsar=1,"
            f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS},format=yuv420p")


def render_clip(img, out, length, scene):
    n = int(math.ceil(length * FPS))
    run(["ffmpeg", "-y", "-v", "error", "-i", img, "-vf",
         cam_filter(scene["camera"], scene["focus"][0], scene["focus"][1], n, scene["shake"]),
         "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
         "-pix_fmt", "yuv420p", "-r", str(FPS), out])


def build_voice_track(audio_paths, seg_lens, workdir):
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
    return random.choice(tracks) if tracks else None


def render(images, audio_paths, scenes, out_path, workdir="work", music_dir="music"):
    os.makedirs(workdir, exist_ok=True)
    durs = [duration(a) for a in audio_paths]
    seg = [PRE + d + POST for d in durs]
    n = len(images)

    clips = []
    for i, (img, sc) in enumerate(zip(images, scenes)):
        length = seg[i] + (T if i < n - 1 else TAIL)
        c = os.path.join(workdir, f"clip{i:02d}.mp4")
        render_clip(img, c, length, sc)
        clips.append(c)
        print(f"[clip {i + 1}/{n}] {sc['camera']} {length:.1f}s")

    # chain of crossfades
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for c in clips:
        cmd += ["-i", c]
    graph, prev, cum = [], "[0:v]", 0.0
    for i in range(1, n):
        cum += seg[i - 1]
        lab = f"[x{i}]"
        graph.append(f"{prev}[{i}:v]xfade=transition={scenes[i]['transition']}:duration={T}:offset={cum:.3f}{lab}")
        prev = lab
    graph.append(f"{prev}vignette=angle=PI/4.5,eq=contrast=1.06:saturation=1.10,noise=alls=5:allf=t,"
                 f"format=yuv420p[vout]")
    silent = os.path.join(workdir, "silent.mp4")
    cmd += ["-filter_complex", ";".join(graph), "-map", "[vout]", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS), silent]
    run(cmd)
    total = duration(silent)
    print(f"[video] {total:.1f}s")

    voice = build_voice_track(audio_paths, seg, workdir)
    music = pick_music(music_dir)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", voice]
    if music:
        mdur = duration(music)
        start = random.uniform(0, max(0.0, mdur - total - 1))
        cmd += ["-ss", f"{start:.2f}", "-i", music]
        fc = (f"[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=0:{total:.3f},asplit=2[v1][v2];"
              f"[2:a]aloop=loop=-1:size=2000000000,atrim=0:{total:.3f},volume=0.55,"
              f"afade=t=in:d=1.5,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5[m];"
              f"[m][v2]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=400[duck];"
              f"[v1][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        print("[audio] no music found in music/ - voice only")
        fc = f"[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=0:{total:.3f}[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "192k", "-movflags", "+faststart", out_path]
    run(cmd)
    return total
