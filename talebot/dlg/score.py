"""Original cinematic score + sound effects generated in numpy (no samples, no copyright).

Follows the story's tension curve:  sub drone -> choir pad -> heartbeat -> dhol rhythm -> riser -> BRAAM on reveals,
with a sitar-like motif in D Phrygian-dominant for the Indian-epic feel, and a bell/gong tail.
"""
import math, wave
import numpy as np

SR = 44100
RNG = np.random.default_rng(7)


def _t(n):
    return np.arange(n, dtype=np.float64) / SR


def _env(n, a, r):
    t = _t(n)
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / r)


def _lp(x, k):                      # cheap moving-average low-pass
    k = max(1, int(k))
    return np.convolve(x, np.ones(k) / k, mode="same") if k > 1 else x


def _reverb(x, seconds=2.2, wet=0.3, seed=1):
    r = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = _t(n)
    ir = np.stack([r.normal(0, 1, n) * np.exp(-t * 2.6), r.normal(0, 1, n) * np.exp(-t * 2.6)])
    ir[:, :int(SR * 0.012)] = 0
    out = []
    size = 1 << int(math.ceil(math.log2(x.shape[1] + n)))
    X = np.fft.rfft(x, size, axis=1)
    for ch in range(2):
        out.append(np.fft.irfft(X[ch] * np.fft.rfft(ir[ch], size), size)[:x.shape[1]])
    wetsig = np.stack(out)
    wetsig *= (np.abs(x).max() / (np.abs(wetsig).max() + 1e-9)) * 0.9
    return x * (1 - wet * 0.5) + wetsig * wet


def _stereo(m, pan=0.0):
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    return np.stack([m * l, m * r])


# ------------------------------------------------------------------ instruments
def choir(freqs, dur, vib=5.3):
    n = int(dur * SR)
    t = _t(n)
    out = np.zeros(n)
    for f in freqs:
        ph = 2 * np.pi * f * (t + 0.0012 * np.sin(2 * np.pi * vib * t + f))
        for h in range(1, 15):
            fh = f * h
            A = (math.exp(-((fh - 650) / 260) ** 2) + 0.8 * math.exp(-((fh - 1100) / 320) ** 2)
                 + 0.45 * math.exp(-((fh - 2600) / 520) ** 2)) / h ** 0.7
            if A > 0.01:
                out += A * np.sin(h * ph + h)
    a = min(1.8, dur / 2)
    env = np.minimum(t / a, 1) * np.minimum((dur - t) / a, 1)
    return out * env / max(1, len(freqs))


def drone(f, dur):
    t = _t(int(dur * SR))
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.003 * t) + 0.25 * np.sin(2 * np.pi * f * 3.01 * t + 1)
    return x * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t))


def boom(dur=1.3, f0=130, f1=40):
    n = int(dur * SR)
    t = _t(n)
    f = f1 + (f0 - f1) * np.exp(-t * 7)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 3.2) + 0.35 * RNG.normal(0, 1, n) * np.exp(-t * 40)
    return x


def dhol(dur=0.5, f=95):
    n = int(dur * SR)
    t = _t(n)
    ph = 2 * np.pi * np.cumsum(f * (1 + 1.4 * np.exp(-t * 28))) / SR
    return (np.sin(ph) * np.exp(-t * 9) + 0.5 * _lp(RNG.normal(0, 1, n), 6) * np.exp(-t * 55)) * 0.9


def pluck(freq, dur, bright=0.5):
    """Karplus-Strong string (sitar-ish with a touch of buzz)."""
    n = int(dur * SR)
    N = max(2, int(SR / freq))
    buf = RNG.uniform(-1, 1, N)
    buf = _lp(buf, 3)
    out = np.empty(n)
    d = 0.996 - 0.002 * (1 - bright)
    for i in range(n):
        j = i % N
        out[i] = buf[j]
        buf[j] = d * 0.5 * (buf[j] + buf[(j + 1) % N])
    t = _t(n)
    return out * np.exp(-t * 1.1) + 0.12 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 3)


def riser(dur=3.0):
    n = int(dur * SR)
    t = _t(n)
    nz = RNG.normal(0, 1, n)
    hp = nz - _lp(nz, 30)
    k = (t / dur) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(180 + 1800 * (t / dur) ** 2) / SR)
    return (hp * 0.5 + tone * 0.25) * k


def braam(dur=3.2, f=36.71):
    n = int(dur * SR)
    t = _t(n)
    x = np.zeros(n)
    for d, a in ((0.99, 1.0), (1.0, 1.0), (1.012, 0.9), (2.0, 0.6), (3.01, 0.35)):
        ph = 2 * np.pi * f * d * t
        x += a * (2 * ((ph / (2 * np.pi)) % 1) - 1)                    # saw
    x = _lp(x, 6) * 1.6
    return (x * np.exp(-t * 1.15) + boom(dur, 120, 34)[:n] * 0.9) * np.minimum(t / 0.015, 1)


def gong(dur=5.0, f=146.83):
    n = int(dur * SR)
    t = _t(n)
    x = sum(a * np.sin(2 * np.pi * f * r * t + k) * np.exp(-t / d)
            for k, (r, a, d) in enumerate(((1, 1, 2.6), (1.51, .6, 2.0), (2.04, .5, 1.6), (2.76, .35, 1.2), (4.1, .2, .8), (5.4, .12, .6))))
    return x * np.minimum(t / 0.004, 1)


# ------------------------------------------------------------------ sfx
def whoosh(d=0.6):
    n = int(SR * d)
    x = RNG.normal(0, 1, n)
    k = np.exp(-((np.arange(n) / n - 0.45) ** 2) / 0.04)
    sweep = np.linspace(0, 1, n)
    return (_lp(x, 38) * (1 - sweep) * 2.0 + (x - _lp(x, 6)) * sweep * 0.5) * k * 0.6


def clang(d=1.1):
    n = int(SR * d)
    t = _t(n)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in ((1180, 1, 6), (1730, .8, 7), (2410, .6, 9), (3350, .5, 12), (4620, .3, 16)))
    return (x + 0.4 * RNG.normal(0, 1, n) * np.exp(-t * 60)) * 0.5


def thud(d=0.6):
    return boom(d, 90, 38) * 1.1


def wind(d=3.0):
    n = int(SR * d)
    nz = _lp(RNG.normal(0, 1, n), 60)
    t = _t(n)
    return nz * (0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * t)) * np.minimum(t / 0.8, 1) * np.minimum((d - t) / 0.8, 1) * 3.0


def gasp(d=1.2):
    n = int(SR * d)
    t = _t(n)
    nz = RNG.normal(0, 1, n)
    band = _lp(nz, 5) - _lp(nz, 40)
    return band * _env(n, 0.25, 0.4) * 3.0


def murmur(d=3.0):
    n = int(SR * d)
    t = _t(n)
    nz = RNG.normal(0, 1, n)
    band = _lp(nz, 6) - _lp(nz, 30)
    return band * (0.6 + 0.4 * np.sin(2 * np.pi * 5.5 * t + np.sin(t * 3))) * np.minimum(t / 0.6, 1) * np.minimum((d - t) / 0.6, 1) * 2.0


def twang(d=0.9):
    return pluck(196, d, 0.9) * 0.9 + whoosh(0.35)[: int(SR * d)].tolist().__len__() * 0 if False else pluck(196, d, 0.9) * 0.9


def sparkle(d=1.2):
    n = int(SR * d)
    t = _t(n)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-(t - o) * 5) * (t > o) for f, o in ((1568, 0), (2093, .08), (2637, .16), (3136, .24), (3951, .32)))
    return x * 0.25


def heartbeat(d=1.0):
    h = np.zeros(int(SR * d))
    for o, a in ((0.0, 1.0), (0.26, 0.7)):
        b = boom(0.4, 85, 45) * a
        i = int(o * SR); h[i:i + len(b)] += b[:len(h) - i]
    return h


SFX = dict(whoosh=whoosh, clang=clang, thud=thud, wind=wind, gasp=gasp, murmur=murmur, twang=twang, sparkle=sparkle,
           heartbeat=heartbeat, boom=lambda: boom(1.4), gong=gong, bell=lambda: gong(3.0, 440) * 0.5, braam=braam,
           drumroll=lambda: np.concatenate([dhol(0.12, 100 + 4 * k) * (0.4 + 0.1 * k) for k in range(12)]))
SFX_NAMES = sorted(SFX)


def sfx_track(events, total):
    """events: [(time_s, name, gain)] -> stereo float32 array."""
    buf = np.zeros((2, int(total * SR) + SR * 4), np.float32)
    cache = {}
    for t, name, g in events:
        if name not in SFX:
            continue
        if name not in cache:
            cache[name] = np.asarray(SFX[name](), np.float64)
        w = cache[name] * g
        i = int(max(0.0, t) * SR)
        j = min(buf.shape[1], i + len(w))
        pan = ((hash(name) % 7) - 3) / 8.0
        buf[:, i:j] += (_stereo(w[:j - i], pan)).astype(np.float32)
    return np.tanh(buf[:, :int(total * SR)] * 0.9) * 1.0


# ------------------------------------------------------------------ the score
CHORDS = [(146.83, 174.61, 220.0, 293.66), (116.54, 146.83, 174.61, 233.08),
          (98.0, 146.83, 196.0, 233.08), (110.0, 138.59, 164.81, 220.0)]       # Dm Bb Gm A
SCALE = [293.66, 311.13, 369.99, 392.0, 440.0, 466.16, 523.25]                  # D phrygian dominant (D4 up)
MOTIFS = [[(4, .55), (5, .35), (4, .35), (3, .5), (2, .35), (3, .35), (4, 1.2)],
          [(4, .5), (4, .25), (5, .5), (6, .5), (5, .35), (4, .35), (3, .35), (2, 1.2)],
          [(2, .6), (3, .3), (4, .6), (3, .3), (2, .3), (1, .3), (0, 1.4)]]


def tension_at(curve, t):
    xs, ys = zip(*curve)
    return np.interp(t, xs, ys)


def compose(total, curve, impacts=(), seed=7):
    """curve: [(time, tension 0..1)], impacts: [(time, strength)] -> stereo float32 (2, n)."""
    global RNG
    RNG = np.random.default_rng(seed)
    n = int(total * SR)
    t = _t(n)
    tn = np.interp(t, [p[0] for p in curve], [p[1] for p in curve]).astype(np.float64)
    tn = _lp(tn, SR // 2)
    mix = np.zeros((2, n))
    # 1. drone
    d = (drone(36.71, total) * 0.55 + drone(73.42, total) * 0.3 + drone(110.0, total) * 0.14)[:n]
    mix += _stereo(d * (0.11 + 0.17 * tn))
    # 2. choir pad on a chord progression (8 s each, 1.5 s overlap)
    seg, i = 8.0, 0
    while i * seg < total:
        s0 = i * seg
        c = choir(CHORDS[i % 4], seg + 1.5)
        a, b = int(s0 * SR), min(n, int((s0 + seg + 1.5) * SR))
        env = (0.42 + 0.85 * tn[a:b]) if b > a else 0
        mix[:, a:b] += _stereo(c[:b - a] * env, -0.15 + 0.3 * (i % 2)) * 0.9
        i += 1
    # 3. heartbeat while tension > .25 (speeds up with tension) + dhol rhythm when high
    tt = 1.0
    while tt < total - 1:
        k = float(tn[min(n - 1, int(tt * SR))])
        if k > 0.22:
            hb = heartbeat() * (0.16 + 0.30 * k)
            a = int(tt * SR); mix[:, a:a + len(hb)] += _stereo(hb[:n - a])[:, :max(0, min(len(hb), n - a))]
        if k > 0.62:
            for q in (0.5, 0.75):
                dh = dhol() * 0.12 * k
                a = int((tt + q * 1.0) * SR)
                if a + len(dh) < n:
                    mix[:, a:a + len(dh)] += _stereo(dh, 0.2)
        tt += 1.25 - 0.5 * k
    # 4. sitar motif in the calmer/mid sections
    mt, m_i = 4.0, 0
    while mt < total - 6:
        k = float(tn[int(mt * SR)])
        if 0.12 < k < 0.85:
            at = mt
            for deg, dur in MOTIFS[m_i % len(MOTIFS)]:
                p = pluck(SCALE[deg], dur + 1.4, 0.6) * 0.9
                a = int(at * SR)
                if a + len(p) < n:
                    mix[:, a:a + len(p)] += _stereo(p, 0.35)
                at += dur
            m_i += 1
        mt += 10.5
    # 5. risers + braams on impacts
    for tm, st in impacts:
        r = riser(2.6) * 0.9 * st
        a = int(max(0, tm - 2.6) * SR)
        mix[:, a:a + len(r)] += _stereo(r)[:, :max(0, min(len(r), n - a))]
        b = braam() * (0.30 + 0.22 * st)
        a = int(tm * SR)
        if a < n:
            mix[:, a:a + len(b)] += _stereo(b[:n - a])[:, :min(len(b), n - a)]
    # 6. closing gong
    g = gong(5.0) * 0.28
    a = max(0, n - int(5.0 * SR) - int(0.2 * SR))
    mix[:, a:a + len(g)] += _stereo(g)[:, :n - a]
    mix = _reverb(mix, 2.4, 0.34, seed)
    fade = np.minimum(1.0, np.minimum(t / 1.2, (total - t) / 2.0))
    mix *= fade
    mix *= 0.9 / (np.abs(mix).max() + 1e-9)
    return mix.astype(np.float32)


def write_wav(path, stereo):
    x = np.clip(stereo.T, -1, 1)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype(np.int16).tobytes())
