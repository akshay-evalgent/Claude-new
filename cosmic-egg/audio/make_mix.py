"""Score, sound design and final mix for The Cosmic Egg. Everything is synthesised here; no samples.

Reads  build/vo_dry.wav, src/timeline.json, src/shots.json
Writes public/audio/mix.mp3 (+ vo.mp3, score.mp3 stems)

Usage: python audio/make_mix.py
"""
import json, re, subprocess
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve

SR = 48000
TL = json.load(open("src/timeline.json"))
SH = json.load(open("src/shots.json"))["shots"]
CUE = {c["id"]: c for c in TL["cues"]}
DUR = TL["duration"]
N = int(DUR * SR) + SR
rs = np.random.RandomState(7)

def at(expr):
    m = re.match(r"^(\w+)\.(start|end)([+-][\d.]+)?$", expr)
    if not m: return float(expr)
    return CUE[m.group(1)][m.group(2)] + float(m.group(3) or 0)
SHOT = {s["id"]: at(s["at"]) for s in SH}
cs = lambda i: CUE[i]["start"]
ce = lambda i: CUE[i]["end"]

# ---------- primitives ----------
def tt(d): return np.arange(int(d * SR)) / SR
def filt(x, kind, f, order=2):
    return sosfilt(butter(order, np.asarray(f) / (SR / 2), kind, output="sos"), x, axis=0)
lp = lambda x, f, o=2: filt(x, "low", f, o)
hp = lambda x, f, o=2: filt(x, "high", f, o)
bp = lambda x, a, b, o=2: filt(x, "band", [a, b], o)
def env(n, a, r, hold=None):
    """attack / release envelope in seconds over n samples"""
    e = np.ones(n); na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na: e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    if nr: e[-nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return e
def stereo(x, pan=0.0):
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l, x * r], axis=1)
class Bus:
    def __init__(self): self.b = np.zeros((N, 2))
    def add(self, sig, t, gain=1.0, pan=0.0):
        if sig.ndim == 1: sig = stereo(sig, pan)
        i = int(max(0, t) * SR); n = min(len(sig), N - i)
        if n > 0: self.b[i:i + n] += sig[:n] * gain
def note(n): return 440.0 * 2 ** ((n - 69) / 12)   # midi → Hz
def curve(points, n_total=N):
    """piecewise-linear automation from [(time, value)]"""
    ts = np.arange(n_total) / SR
    return np.interp(ts, [p[0] for p in points], [p[1] for p in points])

def make_ir(dur, bright, seed):
    r = np.random.RandomState(seed); n = int(dur * SR)
    x = r.randn(n, 2) * np.exp(-np.linspace(0, 6.9, n))[:, None]
    x = lp(x, bright); x[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]
    return x / np.sqrt((x ** 2).sum())
def reverb(x, ir, wet):
    w = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)], axis=1)
    return x + w * wet
HALL = make_ir(4.5, 5200, 1)
ROOM = make_ir(1.1, 7000, 2)

# ---------- instruments ----------
def pad(notes, dur, a, r, bright=1400, detune=0.004, harm=10):
    t = tt(dur); out = np.zeros((len(t), 2))
    for n in notes:
        f = note(n)
        for ch in (0, 1):
            for d in (-detune, 0.0, detune):
                ff = f * (1 + d + (ch - 0.5) * 0.0015)
                ph = rs.rand() * 6.283
                for h in range(1, harm + 1):
                    if ff * h > 9000: break
                    out[:, ch] += np.sin(2 * np.pi * ff * h * t + ph * h) / (h ** 1.25) / 3
    out = lp(out, bright)
    out *= (0.82 + 0.18 * np.sin(2 * np.pi * 0.13 * t + rs.rand() * 6))[:, None]
    return out * env(len(t), a, r)[:, None] / max(1, len(notes)) ** 0.6

def choir(notes, dur, a, r):
    """airy 'ah': filtered noise + sines through vowel formants"""
    t = tt(dur); out = np.zeros((len(t), 2))
    for n in notes:
        f = note(n)
        for ch in (0, 1):
            vib = 1 + 0.004 * np.sin(2 * np.pi * (4.6 + ch * 0.3) * t + rs.rand() * 6)
            ph = np.cumsum(2 * np.pi * f * vib / SR)
            s = sum(np.sin(ph * h) / h for h in range(1, 9))
            s = s + rs.randn(len(t)) * 0.25
            out[:, ch] += bp(s, 600, 1100) * 1.0 + bp(s, 1000, 1500) * 0.6 + bp(s, 2300, 3100) * 0.22
    return out * env(len(t), a, r)[:, None] / len(notes) ** 0.5 * 0.5

def piano(n, vel=1.0, dur=4.0):
    f = note(n); t = tt(dur); s = np.zeros(len(t))
    for h in range(1, 9):
        fh = f * h * np.sqrt(1 + 0.00035 * h * h)
        if fh > 7000: break
        s += np.sin(2 * np.pi * fh * t + rs.rand()) * np.exp(-t * (1.1 + 0.55 * h)) / h ** 1.5
    s *= 1 - np.exp(-t * 180)                       # felt: soft onset
    return lp(s, 2600) * vel * env(len(t), 0.002, 0.3)

def bell(n, dur=5.0, bright=1.0):
    f = note(n); t = tt(dur); s = np.zeros(len(t))
    for ratio, amp, dec in ((1, 1, 1.2), (2.0, 0.5, 1.8), (2.76, 0.35, 2.6), (5.4, 0.18 * bright, 4.0), (8.93, 0.08 * bright, 6.0)):
        s += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t * dec)
    return s * (1 - np.exp(-t * 400))

def drum(vel=1.0, low=52):
    t = tt(0.9)
    f = low + 70 * np.exp(-t * 26)
    s = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 6.5)
    s += lp(rs.randn(len(t)), 900) * np.exp(-t * 55) * 0.5
    return s * vel

def boom(dur=4.0, f0=62, f1=27):
    t = tt(dur); f = f1 + (f0 - f1) * np.exp(-t * 2.2)
    s = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 1.25)
    s += lp(rs.randn(len(t)), 140) * np.exp(-t * 3.0) * 0.8
    return s * (1 - np.exp(-t * 300))

def whoosh(dur, f0, f1, q=1.2, peak=0.6):
    """noise through a swept state-variable band-pass"""
    n = int(dur * SR); x = rs.randn(n); y = np.zeros(n)
    fc = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    g = 2 * np.sin(np.pi * np.minimum(fc, SR / 6.5) / SR)
    lo = bd = 0.0; damp = 1.0 / q
    for i in range(n):
        lo += g[i] * bd; hi = x[i] - lo - damp * bd; bd += g[i] * hi; y[i] = bd
    k = np.linspace(0, 1, n)
    e = np.where(k < peak, (k / peak) ** 2.2, ((1 - k) / (1 - peak)) ** 1.6)
    return y * e / (np.abs(y).max() + 1e-9)

def splash(size=1.0):
    t = tt(2.2); n = rs.randn(len(t))
    body = bp(n, 350, 2600) * np.exp(-t * 7 / size) * (1 - np.exp(-t * 500))
    fizz = hp(rs.randn(len(t)), 3800) * np.exp(-t * 2.6) * (1 - np.exp(-t * 25)) * 0.35
    thump = np.sin(2 * np.pi * (70 * np.exp(-t * 9) + 38) * t) * np.exp(-t * 9) * 0.9 * size
    return (body + fizz + thump) * size

def bubbles(dur, rate, f_lo=350, f_hi=1500):
    out = np.zeros(int(dur * SR)); k = int(dur * rate)
    for _ in range(k):
        t0 = rs.rand() * (dur - 0.2); d = 0.03 + rs.rand() * 0.07; t = tt(d)
        f = (f_lo + rs.rand() ** 2 * (f_hi - f_lo)) * (1 + 1.6 * t / d)
        b = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.sin(np.pi * t / d) ** 2 * (0.3 + rs.rand() * 0.7)
        i = int(t0 * SR); out[i:i + len(b)] += b
    return out

def noise_bed(dur, kind):
    n = int(dur * SR); x = rs.randn(n, 2)
    if kind == "ocean":
        x = lp(x, 700) * 1.6 + bp(x, 1500, 5000) * 0.10
        t = tt(dur)
        sw = 0.55 + 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + 1.0)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.047 * t))
        x *= sw[:, None]
    elif kind == "under":
        x = lp(x, 170, 4) * 6.0
        t = tt(dur); x += (np.sin(2 * np.pi * 41 * t) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t)))[:, None]
    elif kind == "wind":
        t = tt(dur)
        a = bp(x, 250, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.31 * t + 2))[:, None]
        b = bp(x, 900, 2600) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.53 * t))[:, None] * 0.4
        x = a + b
    return x

def chirps(dur, density, seed):
    r = np.random.RandomState(seed); out = np.zeros((int(dur * SR), 2))
    t0 = 0.3
    while t0 < dur - 1:
        base = 2600 + r.rand() * 2600; k = r.randint(2, 6); pan = r.rand() * 1.6 - 0.8; g = 0.3 + r.rand() * 0.7
        for j in range(k):
            d = 0.05 + r.rand() * 0.08; t = tt(d)
            f = base * (1 + (r.rand() - 0.3) * 0.5 * np.sin(np.pi * t / d * (1 + r.randint(0, 2)))) + j * 90
            s = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.sin(np.pi * t / d) ** 1.5 * g
            i = int((t0 + j * (d + 0.03)) * SR)
            out[i:i + len(s)] += stereo(s, pan)[: max(0, len(out) - i)]
        t0 += r.exponential(1.0 / density) + 0.25
    return out

def shimmer(dur, a, r, scale, seed, count=70):
    rr = np.random.RandomState(seed); out = np.zeros((int(dur * SR), 2))
    for _ in range(count):
        n = scale[rr.randint(len(scale))] + 12 * rr.randint(1, 3)
        d = 0.6 + rr.rand() * 1.6; t = tt(d)
        s = np.sin(2 * np.pi * note(n) * t) * np.sin(np.pi * t / d) ** 2 * (0.2 + rr.rand() * 0.8)
        i = int(rr.rand() * (dur - d) * SR); out[i:i + len(s)] += stereo(s, rr.rand() * 2 - 1)
    return out * env(len(out), a, r)[:, None] * 0.25

def heartbeat(vel=1.0):
    """lub-dub, heard from inside"""
    t = tt(0.7); out = np.zeros(len(t))
    for dt, g, f in ((0.0, 1.0, 46), (0.17, 0.65, 54)):
        tl = tt(0.5); s = np.sin(2 * np.pi * (f + 30 * np.exp(-tl * 30)) * tl) * np.exp(-tl * 11) * (1 - np.exp(-tl * 200))
        i = int(dt * SR); out[i:i + len(s)] += s[: len(out) - i] * g
    return lp(out, 160) * vel

def crackle(dur, rate, lo=1800, hi=7000, decay=0.0):
    """shell giving way: dense, glassy clicks with a ring to them"""
    out = np.zeros(int(dur * SR)); k = int(dur * rate)
    for _ in range(k):
        t0 = rs.rand() ** (1 + decay) * (dur - 0.05); d = 0.004 + rs.rand() * 0.03; t = tt(d)
        f = lo + rs.rand() * (hi - lo)
        c = np.sin(2 * np.pi * f * t) * np.exp(-t * (120 + rs.rand() * 300)) * (0.2 + rs.rand() * 0.8)
        c += rs.randn(len(t)) * np.exp(-t * 900) * 0.6
        i = int(t0 * SR); out[i:i + len(c)] += c[: len(out) - i]
    return hp(out, 900)

def rumble(dur, a, r, f=90):
    x = lp(rs.randn(int(dur * SR)), f, 4) * 9
    return x * env(len(x), a, r)

def thunder(size=1.0):
    t = tt(4.0)
    crack = hp(rs.randn(len(t)), 1200) * np.exp(-t * 18) * (1 - np.exp(-t * 900)) * 0.7
    roll = lp(rs.randn(len(t)), 260, 2) * 3.0 * (np.exp(-t * 0.9) - np.exp(-t * 6)) * (0.7 + 0.3 * np.sin(2 * np.pi * 2.3 * t) * np.sin(2 * np.pi * 0.7 * t))
    return (crack + roll + boom(4.0, 48, 24) * 0.8) * size

def crickets(dur, seed):
    r = np.random.RandomState(seed); out = np.zeros((int(dur * SR), 2))
    for _ in range(5):
        f = 4200 + r.rand() * 900; pan = r.rand() * 1.6 - 0.8; rate = 2.6 + r.rand() * 1.2; t0 = r.rand()
        t = tt(dur); gate = (np.sin(2 * np.pi * rate * (t + t0)) > 0.55) * (np.sin(2 * np.pi * 38 * t) > 0)
        s = np.sin(2 * np.pi * f * t) * lp(gate.astype(float), 400) * (0.4 + 0.6 * r.rand())
        out += stereo(s, pan)
    return out

def pluck(n, vel=1.0, dur=2.5):
    """Karplus-Strong: a kantele-ish string"""
    f = note(n); p = int(SR / f); buf = rs.rand(p) * 2 - 1; out = np.zeros(int(dur * SR))
    for i in range(len(out)):
        out[i] = buf[i % p]; buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return lp(out, 4200) * vel * env(len(out), 0.001, 0.3)

# ---------- cue points ----------
T = dict(SHOT)
music, sfx = Bus(), Bus()
A1, E2, F2, G2, A2, C3, D3, E3, F3, G3, A3, B3, C4, Cs4, D4, E4, F4, Fs4, G4, Gs4, A4, B4, C5, Cs5, D5, E5, Fs5, G5, A5, B5, Cs6, E6 = \
    33, 40, 41, 43, 45, 48, 50, 52, 53, 55, 57, 59, 60, 61, 62, 64, 65, 66, 67, 68, 69, 71, 72, 73, 74, 76, 78, 79, 81, 83, 85, 88

# ===== SCORE =====
# 1. The void: a sub boom, a low open fifth, and something alive inside the egg.
music.add(boom(5.0, 55, 25), 0.25, 0.85)
music.add(pad([A1, E2, A2], T["globe"] + 1.0, 2.5, 2.5, bright=500), 0.3, 0.55)
music.add(pad([E4, B4], 5.0, 2.5, 2.0, bright=1600), 1.8, 0.12)
music.add(bell(E5, 6.0, 0.5), cs("hook2") + 0.55, 0.16)                   # "an egg": one clear note
music.add(piano(A4, 0.35), cs("hook2") + 1.1, 0.5, -0.2)

# 2. The globe: a walking pulse, a bell for each place it is told.
g0, g1 = T["globe"], T["egg_void"]
music.add(pad([A1, E2, C3], g1 - g0 + 1.5, 1.2, 2.0, bright=900), g0, 0.5)
music.add(pad([A3, C4, E4], g1 - g0, 2.0, 2.0, bright=1700), g0 + 0.3, 0.15)
arp = [A3, E4, C4, E4, A3, E4, D4, E4]
i = 0; t = g0 + 0.25
while t < g1 - 1.0:
    music.add(piano(arp[i % 8], 0.22 + 0.08 * (i % 4 == 0)), t, 0.6, 0.35 * np.sin(i))
    if i % 4 == 0: music.add(drum(0.33, 46), t, 0.5)
    t += 0.3; i += 1
for cue, dt, n, pan in (("map1", 0, A4, -0.5), ("map2", 0, C5, 0.3), ("map3", 0, E5, -0.2), ("map4", -0.45, A5, 0.4), ("map4", 0.1, B5, -0.4)):
    music.add(bell(n, 5.0), ce(cue) - 0.45 + dt, 0.18, pan)
music.add(pad([A2, E3, A3, C4, G4], 4.0, 1.5, 2.2, bright=2200), cs("map5") - 0.2, 0.2)

# 3. Inside the egg: dark, close, a heartbeat; it quickens as he wakes.
e0, c0 = T["egg_void"], ce("crack1") - 0.3          # c0: the moment the shell bursts, on "open"
music.add(pad([A1, E2, A2, C3], c0 - e0 + 0.5, 1.5, 0.4, bright=650), e0, 0.5)
music.add(choir([A3, C4, E4], T["eye_open"] - T["egg_inside"] + 0.6, 1.6, 0.8), T["egg_inside"], 0.22)
t = 0.9; gap = 1.25
while t < c0 - 0.15:
    v = 0.5 if t < T["egg_void"] else 0.85
    sfx.add(heartbeat(v), t, 0.55)
    if t > T["eye_open"]: gap = max(0.42, gap * 0.8)
    t += gap
tn = tt(c0 - T["eye_open"] + 0.1)                                         # he wakes: a swell that wants to break
sw = sum(np.sin(2 * np.pi * note(n) * tn) for n in (E3, B3, E4, Gs4)) * (tn / tn[-1]) ** 2.5
music.add(lp(sw, 2400), T["eye_open"], 0.16)

# 4. He breaks it: the first major chord of the film; light rises, the heavy sinks.
music.add(boom(5.0, 70, 26), c0, 1.0)
music.add(choir([A3, Cs4, E4, A4], 5.5, 0.05, 3.0), c0 + 0.02, 0.55)
music.add(pad([A1, E2, A2, Cs4 - 12, E3, A3, Cs4, E4], 6.0, 0.05, 3.5, bright=3200), c0, 0.55)
music.add(shimmer(6.0, 0.2, 3.0, [A4, Cs5, E5, B4], 21, 120), c0 + 0.1, 0.9)
music.add(pad([F2, C3, F3, A3, C4], T["push"] - T["earth_sink"] + 0.8, 0.8, 1.2, bright=900), T["earth_sink"], 0.42)

# 5. He holds them apart: slow, enormous drums; the harmony climbs; then it thins out with him.
p0, l0 = T["push"], T["lay_down"]
music.add(pad([A1, E2, A2, C3, E3], T["grow"] - p0 + 0.5, 0.6, 1.0, bright=1200), p0, 0.5)
music.add(pad([F2, C3, F3, A3, C4], T["aged"] - T["grow"] + 0.5, 0.6, 1.0, bright=1500), T["grow"], 0.48)
music.add(pad([G2, D3, G3, B3, D4], l0 - T["aged"] + 0.8, 0.6, 1.6, bright=1300), T["aged"], 0.42)
music.add(choir([E4, A4, C5], T["aged"] - T["grow"] + 0.6, 1.0, 1.0), T["grow"], 0.3)
t = p0 + 0.05; gap = 1.25; k = 0
while t < l0 - 0.4:
    v = 0.9 if t < T["aged"] else 0.9 * max(0.25, 1 - (t - T["aged"]) / 3.5)
    music.add(drum(v, 38), t, 1.0); music.add(boom(2.0, 60, 30) * 0.5, t, 0.5 * v)
    if k % 2 == 1: music.add(drum(v * 0.45, 52), t + gap * 0.5, 0.7)
    if T["grow"] <= t < T["aged"]: gap = max(0.62, gap * 0.9)            # ten feet a day: it quickens
    elif t >= T["aged"]: gap = min(1.6, gap * 1.18)                       # eighteen thousand more: it tires
    t += gap; k += 1
for n, dt in ((E5, 0.0), (D5, 0.55), (C5, 1.15), (B4, 1.8), (A4, 2.6)):
    music.add(piano(n, 0.45, 5.0), T["aged"] + 0.2 + dt, 0.65, 0.15)

# 6. He lies down and dies. A falling line, then the music is taken away.
music.add(pad([A1, E2, A2, C3], T["silence"] - l0 + 0.6, 0.4, 1.4, bright=600), l0, 0.45)
for n, dt, v in ((C5, 0.15, 0.45), (B4, 0.75, 0.4), (A4, 1.4, 0.38), (E4, 2.3, 0.32), (A3, 3.2, 0.28)):
    music.add(piano(n, v, 5.0), l0 + dt, 0.65)
# --- silence: T["silence"] .. T["wind"] is left empty on purpose ---

# 7. His body becomes the world: A major, wide open, every line a new colour.
w0, a0 = T["wind"], T["duck"]
tone = np.sin(2 * np.pi * note(E5) * tt(3.5)) * env(int(3.5 * SR), 1.8, 1.5)
music.add(tone, w0 - 1.2, 0.03)
music.add(pad([A1, E2, A2, Cs4 - 12, E3, A3], a0 - w0 + 1.0, 1.0, 2.0, bright=2000), w0, 0.5)
music.add(pad([D3, A3, D4, Fs4], T["sun_moon"] - T["thunder"] + 0.4, 0.3, 0.8, bright=1800), T["thunder"], 0.3)
music.add(pad([Fs4 - 12, Cs4, Fs4, A4], T["stars"] - T["sun_moon"] + 0.4, 0.4, 0.8, bright=2200), T["sun_moon"], 0.3)
music.add(pad([E3, B3, E4, Gs4, B4], a0 - T["stars"] + 0.8, 0.5, 1.4, bright=2600), T["stars"], 0.34)
melody = [(A4, 0.2), (Cs5, 0.6), (E5, 1.0), (A5, 1.5), (Gs4 + 12, 3.0), (Fs5, 3.4), (E5, 3.9), (A5, 5.6), (B5, 6.1), (Cs6, 6.6)]
for n, dt in melody: music.add(piano(n, 0.42, 4.0), w0 + dt, 0.6, 0.3 * np.sin(dt))
music.add(bell(E5, 5.0), T["sun_moon"] + 0.1, 0.14, -0.4); music.add(bell(A5, 5.0), T["sun_moon"] + 0.7, 0.12, 0.4)
music.add(shimmer(a0 - T["stars"] + 0.6, 0.4, 1.2, [A5, Cs6, E6, B5], 31, 90), T["stars"], 0.45)

# 8. Two more tellings, two more colours: a kantele for Finland, a drone for India.
f0, i0, l1 = T["duck"], T["gold_egg"], T["look_up"]
music.add(pad([D3, A3, D4, Fs4], T["yolk"] - f0 + 0.6, 0.3, 0.8, bright=2400), f0, 0.32)
for k, n in enumerate([D4, Fs4, A4, D5, A4, Fs4, E4, A4, D5, E5, Fs5, D5]):
    music.add(pluck(n, 0.5), f0 + 0.15 + k * 0.26, 0.5, 0.4 * np.sin(k))
music.add(pad([A2, E3, A3, Cs4, E4], i0 - T["yolk"] + 0.5, 0.2, 0.8, bright=2600), T["yolk"], 0.4)
music.add(bell(Cs6, 4.0, 0.4), T["yolk"] + 0.3, 0.12)
tn = tt(l1 - i0 + 0.5); tan = sum(np.sin(2 * np.pi * note(A2) * h * tn + 0.6 * np.sin(2 * np.pi * 0.9 * tn)) / h ** 0.7 for h in range(1, 14))
tan += sum(np.sin(2 * np.pi * note(E3) * h * tn + 0.5 * np.sin(2 * np.pi * 0.6 * tn)) / h ** 0.8 for h in range(1, 10)) * 0.6
music.add(lp(tan, 3000) * env(len(tn), 0.3, 0.8) * 0.4, i0, 0.16)
music.add(bell(A4, 5.0, 0.6), i0 + 0.2, 0.15, 0.2)
music.add(boom(3.5, 55, 28), T["split"] + 0.05, 0.55)
music.add(choir([A3, E4, A4, Cs5], l1 - T["split"] + 0.6, 0.3, 1.0), T["split"], 0.32)
music.add(bell(E6, 4.0, 0.3), T["split"] + 0.4, 0.1, 0.5); music.add(bell(A5, 4.0, 0.3), T["split"] + 0.9, 0.1, -0.5)

# 9. Look up: home chord, the quiet melody once more, then the shell lights up and the card lands.
s0, ec = T["end_shell"], T["end_card"]
music.add(pad([A1, E2, A2, E3, A3, Cs4], DUR - l1 + 0.5, 1.0, 3.0, bright=1600), l1, 0.5)
for n, dt, v in ((A4, 0.15, 0.45), (Cs5, 0.6, 0.42), (E5, 1.05, 0.48), (A5, 1.9, 0.45)):
    music.add(piano(n, v, 5.0), l1 + dt, 0.65)
music.add(choir([A3, Cs4, E4, A4, Cs5], ec - s0 + 2.5, 1.2, 2.5), s0, 0.42)
music.add(shimmer(ec - s0 + 2.0, 0.8, 1.6, [A5, Cs6, E6, B5], 41, 110), s0 + 0.3, 1.0)
music.add(boom(5.0, 50, 24), ec, 0.85)
music.add(pad([A2, E3, A3, Cs4], 3.4, 0.6, 2.6, bright=1500), ec + 0.1, 0.3)
music.add(bell(A5, 5, 0.4), ec + 0.15, 0.15)

# ===== SOUND DESIGN =====
def W(t, dur, f0, f1, gain, pan=0.0, peak=0.6): sfx.add(whoosh(dur, f0, f1, peak=peak), t, gain, pan)
W(T["globe"] - 0.9, 1.3, 300, 2400, 0.2, peak=0.7)                    # out into space
W(cs("map2") - 0.5, 1.2, 500, 2400, 0.1, -0.3)
W(cs("map4") - 0.7, 1.3, 500, 2600, 0.12, 0.3)
W(T["egg_void"] - 0.8, 1.2, 2400, 300, 0.18, peak=0.75)               # back to the egg
sfx.add(rumble(c0 - e0 + 0.2, 1.5, 0.3, 70), e0, 0.05)
# the shell gives way: a first hairline, then everything
sfx.add(crackle(c0 - T["crack"], 25, decay=-0.6), T["crack"], 0.1)   # hairlines spreading while he speaks
sfx.add(crackle(2.2, 900, decay=1.5), c0, 0.3)
sfx.add(crackle(2.4, 160, 3000, 9000, 1.0), c0 + 0.3, 0.12, 0.4)
W(c0 - 0.1, 2.4, 300, 4200, 0.3, peak=0.15)
W(T["sky_rise"] - 0.2, 2.8, 400, 3800, 0.14, -0.2, 0.7)                # the light rises
sfx.add(rumble(3.6, 0.3, 1.5, 110), T["earth_sink"] - 0.1, 0.2)        # the heavy sinks
sfx.add(crackle(3.0, 40, 400, 1500), T["earth_sink"] + 0.2, 0.1, -0.3)
W(T["earth_sink"] - 0.2, 2.4, 2200, 160, 0.16, 0.2, 0.3)
sfx.add(rumble(T["lay_down"] - T["push"], 0.6, 1.0, 60), T["push"], 0.12)     # holding up the sky
for k in range(5): sfx.add(crackle(0.25, 40, 300, 1200), T["push_hands"] + 0.1 + k * 0.28, 0.08, 0.3 * np.sin(k))
W(T["grow"] - 0.2, 3.8, 200, 1400, 0.14, peak=0.8)
sfx.add(noise_bed(T["silence"] - T["lay_down"] + 1.5, "wind") * env(int((T["silence"] - T["lay_down"] + 1.5) * SR), 0.6, 1.0)[:, None], T["lay_down"], 0.06)
sfx.add(lp(rs.randn(int(1.6 * SR)), 900) * env(int(1.6 * SR), 0.5, 1.0), cs("die2") + 0.5, 0.05)   # a last breath
wnd = T["thunder"] - T["wind"] + 1.4
sfx.add(noise_bed(wnd, "wind") * env(int(wnd * SR), 0.4, 1.2)[:, None], T["wind"] - 0.3, 0.2)
W(T["wind"] - 0.2, 1.8, 300, 1800, 0.16, -0.4, 0.4)
sfx.add(thunder(1.0), T["thunder"] + 0.12, 0.5)
sfx.add(thunder(0.6), T["thunder"] + 1.2, 0.3, 0.4)
sfx.add(noise_bed(T["sun_moon"] - T["thunder"] + 0.8, "ocean") * 0.4, T["thunder"], 0.1)   # rain
sfx.add(chirps(T["stars"] - T["sun_moon"], 2.0, 4) * env(int((T["stars"] - T["sun_moon"]) * SR), 0.4, 0.6)[:, None], T["sun_moon"], 0.03)
sfx.add(crickets(T["duck"] - T["stars"] + 0.3, 3) * env(int((T["duck"] - T["stars"] + 0.3) * SR), 0.8, 0.5)[:, None], T["stars"], 0.012)
lake = T["yolk"] - T["duck"] + 0.8
sfx.add(noise_bed(lake, "ocean") * env(int(lake * SR), 0.3, 0.6)[:, None], T["duck"], 0.05)
sfx.add(chirps(lake, 1.4, 9) * env(int(lake * SR), 0.5, 0.6)[:, None], T["duck"] + 0.2, 0.03)
sfx.add(splash(0.25), T["duck"] + 0.8, 0.1, -0.2)
sfx.add(crackle(0.5, 120, 2000, 6000), T["yolk"] - 0.1, 0.14)          # the egg breaks
sfx.add(splash(0.35), T["yolk"] + 0.15, 0.1)
W(T["gold_egg"] - 0.3, 1.0, 900, 2800, 0.1, 0.2, 0.8)
sfx.add(crackle(1.0, 300, 1500, 6000, 1.0), T["split"] - 0.05, 0.18)
W(T["split"] - 0.1, 2.6, 300, 3000, 0.16, peak=0.2)
W(T["look_up"] - 0.3, 1.0, 1400, 300, 0.08)
sfx.add(crickets(DUR - T["look_up"] + 0.3, 11) * env(int((DUR - T["look_up"] + 0.3) * SR), 0.6, 2.0)[:, None], T["look_up"], 0.018)
sfx.add(noise_bed(DUR - T["look_up"], "wind") * env(int((DUR - T["look_up"]) * SR), 0.6, 2.0)[:, None], T["look_up"], 0.03)
sfx.add(crackle(2.6, 260, 2500, 9000, 0.3), T["end_shell"] + 0.4, 0.07)   # the sky cracks with light
W(T["end_shell"] + 0.3, 3.0, 300, 2600, 0.12, peak=0.5)

# ===== NARRATION =====
vo, sr = sf.read("build/vo_dry.wav"); assert sr == SR
vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
vo = hp(vo, 75, 2)
low = lp(vo, 220); vo = vo + low * 0.22                               # a little chest
air = hp(vo, 6500); vo = vo + air * 0.18
win = int(0.012 * SR)                                                  # gentle 3:1 compression
rms = np.sqrt(sosfiltfilt(butter(1, 12 / (SR / 2), output="sos"), vo ** 2).clip(1e-9))
thr = 0.09; gain = np.where(rms > thr, (thr / rms) ** (1 - 1 / 3.0), 1.0)
vo = vo * gain
vo /= np.abs(vo).max(); vo *= 0.9
vo_st = reverb(stereo(vo), ROOM, 0.05)
# a touch more hall on the mythic lines
hall_auto = curve([(0, 0.08), (cs("map1"), 0.05), (cs("die1"), 0.05), (cs("die2"), 0.12), (cs("body4"), 0.1), (cs("alt1"), 0.06), (cs("end1"), 0.08), (cs("end2"), 0.13), (DUR, 0.13)])
hall = np.stack([fftconvolve(vo, HALL[:, c])[:N] for c in (0, 1)], axis=1)
vo_st += hall * hall_auto[:, None]

MUSIC_GAIN, SFX_GAIN, VO_GAIN = 0.26, 0.8, 1.9
# ===== MIX =====
m = reverb(music.b, HALL, 0.34)
s = reverb(sfx.b, HALL, 0.16)
duck_env = np.sqrt(sosfiltfilt(butter(1, 3.0 / (SR / 2), output="sos"), vo ** 2).clip(0))
duck = 1 - 0.42 * np.clip(duck_env / 0.12, 0, 1)
m *= duck[:, None]; s *= (1 - 0.2 * np.clip(duck_env / 0.12, 0, 1))[:, None]
# overall dynamics: hold back, open at the crack, tire with him, vanish for the silence, open up as the world is made
dyn = curve([(0, 0.0), (0.3, 0.9), (T["egg_void"], 0.85), (c0, 0.95), (c0 + 1.0, 1.15), (T["sky_rise"] + 0.2, 0.95), (T["push"], 1.0), (T["aged"], 1.05),
             (T["lay_down"], 0.85), (T["silence"] + 0.1, 0.0), (T["wind"] - 1.2, 0.0), (T["wind"] + 0.4, 0.9), (T["stars"], 0.92), (T["duck"], 0.9),
             (T["split"], 1.0), (T["end_shell"], 1.1), (T["end_card"] + 1.2, 1.0), (DUR - 0.25, 0.0), (DUR, 0.0)])
m *= dyn[:, None]
sdyn = curve([(0, 0), (0.4, 1), (T["silence"] + 0.2, 1), (T["silence"] + 1.0, 0.4), (T["wind"] - 0.3, 0.6), (T["wind"], 1), (DUR - 0.3, 1), (DUR, 0)])
s *= sdyn[:, None]
m = hp(m, 28); s = hp(s, 30)
score = m * MUSIC_GAIN + s * SFX_GAIN
mix = vo_st * VO_GAIN + score
def db(x): return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print("shot           vo dB   music   sfx")
ids = list(SHOT.items())
for k, (sid, t0) in enumerate(ids):
    t1 = ids[k + 1][1] if k + 1 < len(ids) else DUR
    a, b = int(t0 * SR), int(t1 * SR)
    print(f"{sid:13s} {db(vo_st[a:b] * VO_GAIN):6.1f} {db(m[a:b] * MUSIC_GAIN):6.1f} {db(s[a:b] * SFX_GAIN):6.1f}")
def limit(x, ceil=0.89):
    pk = np.abs(x).max(axis=1); w = int(0.004 * SR)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    e = uniform_filter1d(maximum_filter1d(pk, 2 * w + 1), w)
    return x * np.minimum(1.0, ceil / np.maximum(e, 1e-9))[:, None]
mix = limit(np.tanh(mix * 1.25) / np.tanh(1.25) * 0.98) * 0.8     # ≈ -14.5 LUFS, -1.5 dBTP
total = int(DUR * SR)
for name, x in (("mix", mix), ("vo", limit(vo_st)), ("score", limit(score * 1.6))):
    sf.write(f"build/{name}.wav", x[:total], SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"build/{name}.wav", "-c:a", "libmp3lame", "-b:a", "256k", f"public/audio/{name}.mp3"], check=True)
print("wrote public/audio/{mix,vo,score}.mp3", round(DUR, 2), "s")
