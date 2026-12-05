"""Score, sound design and final mix for The Earth-Diver. Everything is synthesised here; no samples.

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

# ---------- cue points ----------
T = dict(SHOT)
music, sfx = Bus(), Bus()
D2, A2, D3, F3, A3, C4, D4, E4, F4, Fs4, G4, A4, Bb4, C5, D5, E5, F5, Fs5, A5, D6 = 38, 45, 50, 53, 57, 60, 62, 64, 65, 66, 67, 69, 70, 72, 74, 76, 77, 78, 81, 86

# ===== SCORE =====
# 1. Hook: the void. A sub boom, then a cold open fifth.
music.add(boom(5.0), 0.25, 0.9)
music.add(pad([D2, A2, D3], T["globe"] + 1.0, 2.5, 2.5, bright=600), 0.4, 0.55)
music.add(pad([A3, E4], 5.5, 2.5, 2.0, bright=1500), 1.6, 0.16)
music.add(piano(D5, 0.5), cs("hook2") + 1.75, 0.5, 0.2)     # "the smallest animal": one small note
music.add(piano(A4, 0.4), cs("hook2") + 2.2, 0.4, -0.2)

# 2. Globe: a walking pulse, and a bell for each place the story was told.
g0, g1 = T["globe"], T["sky_hole"]
music.add(pad([D2, A2, F3], g1 - g0 + 1.5, 1.2, 2.0, bright=900), g0, 0.5)
music.add(pad([D4, F4, A4], g1 - g0, 2.0, 2.0, bright=1700), g0 + 0.3, 0.15)
beat = 0.6
arp = [D4, A4, F4, A4, D4, A4, G4, A4]
i = 0; t = g0 + 0.25
while t < g1 - 1.2:
    music.add(piano(arp[i % 8], 0.22 + 0.08 * (i % 4 == 0)), t, 0.6, 0.35 * np.sin(i))
    if i % 4 == 0: music.add(drum(0.35, 48), t, 0.5)
    t += beat / 2; i += 1
for cue, n, pan in (("map1", D5, -0.5), ("map2", F5, 0.2), ("map3", A5, -0.2), ("map4", D6, 0.5)):
    music.add(bell(n, 5.0), ce(cue) - 0.45, 0.2, pan)
music.add(pad([D3, A3, D4, F4, C5], 4.6, 1.5, 2.2, bright=2200), cs("map5") - 0.2, 0.2)

# 3. Sky Woman: the light opens (Bb, the film's "other world" chord), she falls, the turtle rises.
h = T["sky_hole"]
music.add(choir([Bb4 - 12, D4, F4, Bb4], 5.0, 1.6, 2.4), h, 0.5)
music.add(pad([Bb4 - 24, F3, Bb4 - 12, D4], 5.5, 1.4, 2.5, bright=1800), h, 0.4)
music.add(shimmer(5.0, 1.0, 2.5, [Bb4, D5, F5, C5], 3), h + 0.3, 0.6)
music.add(bell(F5, 5), T["sky_fall"], 0.16)
music.add(pad([G4 - 24, D3, G4 - 12, Bb4 - 12, D4], 4.8, 0.8, 2.0, bright=1500), T["sky_ocean"] - 0.3, 0.42)   # Gm: dread
music.add(choir([D4, G4, Bb4], 4.0, 1.0, 2.0), T["birds_catch"] - 0.2, 0.34)
music.add(pad([F3 - 12, C4 - 12, F3, A3, C4], 5.0, 0.8, 2.5, bright=1900), T["birds_catch"], 0.4)              # F: caught
music.add(boom(4.5, 55, 26), T["turtle_set"] + 0.25, 0.75)
music.add(pad([D2, A2, D3, A3], 5.0, 1.0, 2.6, bright=1100), T["turtle_set"], 0.5)
for k, n in enumerate((A4, D5, F5, E5)):
    music.add(piano(n, 0.4), T["turtle_set"] + 0.5 + k * 0.42, 0.55, -0.3 + k * 0.2)

# 4. The dives: a heartbeat drum under D minor; each failure is a falling sigh.
d0, d1 = T["needs_land"], T["muskrat_goes"]
music.add(pad([D2, A2, D3, F3], d1 - d0 + 1.0, 1.5, 2.5, bright=950), d0, 0.5)
music.add(pad([F4, A4, E5], 4.2, 1.2, 1.8, bright=1700), d0, 0.14)
t = T["animals"]; k = 0
while t < cs("fail") + 0.3:
    v = 0.55 + 0.25 * min(1, (t - T["animals"]) / 6)
    music.add(drum(v, 50), t, 0.9); music.add(drum(v * 0.6, 50), t + 0.27, 0.9)
    t += 0.86; k += 1
music.add(pad([G4 - 24, D3, G4 - 12, Bb4 - 12], 4.4, 0.6, 1.6, bright=1300), T["otter_dive"], 0.4)
for n, dt in ((F5, 0.0), (E5, 0.42), (D5, 0.9)): music.add(piano(n, 0.45), T["otter_empty"] + 0.25 + dt, 0.6, -0.25)
music.add(pad([Bb4 - 24, F3, Bb4 - 12, D4], 4.2, 0.6, 1.6, bright=1300), T["beaver_dive"], 0.4)
for n, dt in ((D5, 0.0), (C5, 0.4), (A4, 0.85)): music.add(piano(n, 0.45), T["beaver_empty"] + 0.2 + dt, 0.6, 0.25)
music.add(pad([A2 - 12, E4 - 12, A2, C4, E4], 4.0, 0.8, 2.4, bright=1200), T["all_fail"], 0.42)   # A minor-ish: unresolved
for n, dt in ((E4, 0.0), (D4, 0.7), (A3, 1.5)): music.add(piano(n, 0.4), cs("fail") + 0.5 + dt, 0.6)

# 5. The muskrat: one small voice. Then the music is taken away.
m0 = T["muskrat_goes"]
music.add(pad([D2, A2], 8.0, 1.5, 4.5, bright=500), m0, 0.5)
for n, dt, v in ((D5, 0.0, 0.5), (F5, 0.45, 0.45), (A5, 0.95, 0.55), (G4 + 12, 1.7, 0.4), (F5, 2.2, 0.4), (D5, 2.9, 0.42), (A4, 3.7, 0.36), (D4, 4.6, 0.3)):
    music.add(piano(n, v, 5.0), m0 + 0.35 + dt, 0.7, 0.1)
t = T["muskrat_deep"] + 0.2; gap = 0.95; v = 0.55
while t < cs("musk3") + 1.2:                    # the heartbeat slows and thins as he goes down
    music.add(drum(v, 46), t, 0.8); music.add(drum(v * 0.55, 46), t + 0.3, 0.8)
    t += gap; gap *= 1.16; v *= 0.8
music.add(pad([D3, A3], 3.0, 1.0, 1.8, bright=700), T["gone_long"], 0.22)
# --- silence: T["silence"] .. T["floats_up"] is left empty on purpose ---
# one held breath of a note leads out of it
f0 = T["floats_up"]
tone = np.sin(2 * np.pi * note(A5) * tt(4.5)) * env(int(4.5 * SR), 2.2, 2.0)
music.add(tone, f0 - 0.9, 0.035)
music.add(pad([D3, A3, D4], 7.0, 2.5, 3.0, bright=900), f0, 0.3)
music.add(piano(A4, 0.3, 5), cs("musk4") + 0.3, 0.6); music.add(piano(D5, 0.3, 5), cs("musk4") + 1.4, 0.6)
# the mud: the first major third of the film
p0 = T["paw_mud"]
music.add(pad([D2, A2, D3, Fs4 - 12, A3], 6.5, 1.8, 3.0, bright=1400), p0 + 0.6, 0.45)
music.add(bell(Fs5, 6, 0.6), cs("musk5") + 1.55, 0.2)
music.add(piano(Fs4, 0.5, 5), cs("musk5") + 1.55, 0.6)
music.add(shimmer(5.0, 1.5, 2.5, [D5, Fs5, A5, E5], 5, 50), cs("musk5") + 1.2, 0.7)

# 6. It grows: D major opens up; the drum comes back as a walking pulse; dawn.
s0, s1, s2, s3, s4 = T["spread"], T["grows_1"], T["grows_2"], T["ground"], T["alt_duck"]
music.add(pad([D2, A2, D3, Fs4 - 12, A3, D4], s3 - s0 + 0.8, 1.5, 1.5, bright=1700), s0, 0.5)
music.add(pad([G4 - 24, D3, G4 - 12, 59, D4], s2 - s1 + 0.6, 0.5, 1.0, bright=2000), s1, 0.36)
music.add(pad([A2, E4 - 12, A3, C4 + 1, E4], s3 - s2 + 0.6, 0.5, 1.0, bright=2300), s2, 0.38)
music.add(choir([D4, Fs4, A4, D5], s4 - s3 + 1.2, 0.9, 2.6), s3 - 0.2, 0.5)
music.add(pad([D2, D3, A3, D4, Fs4, A4, D5], s4 - s3 + 1.5, 0.7, 2.8, bright=3000), s3 - 0.15, 0.55)
music.add(boom(4.5, 58, 30), s3 - 0.05, 0.6)
up = [D4, Fs4, A4, D5, Fs5, A5, D6, A5, Fs5, D5, A4, Fs4]
t = s0 + 0.3; i = 0
while t < s4 - 0.6:
    v = 0.25 + 0.3 * min(1, (t - s0) / (s3 - s0))
    music.add(piano(up[i % len(up)], v), t, 0.6, 0.4 * np.sin(i * 1.3)); t += 0.2; i += 1
t = s1
while t < s4 - 0.8:
    music.add(drum(0.7, 55), t, 0.8); music.add(drum(0.4, 70), t + 0.3, 0.6); t += 0.6
music.add(shimmer(s4 - s2, 1.0, 2.5, [D5, E5, Fs5, A5], 9, 110), s2, 0.8)

# 7. Three tellings, three colours.
a1, a2, a3, e1 = T["alt_duck"], T["alt_leech"], T["alt_devil"], T["end_muskrat"]
music.add(pad([D3, A3, E4], a2 - a1 + 0.5, 0.25, 0.8, bright=2600), a1, 0.34)
music.add(bell(A5, 3, 0.3), a1 + 0.15, 0.14, -0.3)
tn = tt(a3 - a2 + 0.5); tan = sum(np.sin(2 * np.pi * note(D3) * h * tn + 0.6 * np.sin(2 * np.pi * 0.9 * tn)) / h ** 0.7 for h in range(1, 14))
music.add(lp(tan, 3200) * env(len(tn), 0.15, 0.6) * 0.5, a2, 0.16)
music.add(piano(D4, 0.5), a2 + 0.12, 0.6, 0.3); music.add(piano(A4, 0.4), a2 + 0.5, 0.6, 0.3)
tn = tt(e1 - a3 + 0.4)
growl = sum(np.sin(2 * np.pi * f * tn * (1 + 0.004 * np.sin(2 * np.pi * 5 * tn))) for f in (note(D2), note(D2 + 1), note(D3), note(D3 + 6)))
growl = lp(np.tanh(growl * 1.4), 520) * env(len(tn), 0.5, 0.5)
music.add(growl, a3, 0.34)
music.add(drum(0.9, 40), a3 + 0.1, 1.0)

# 8. The ending never changes: home chord, the muskrat's theme, then all the way down.
e2, ec = T["end_descent"], T["end_card"]
music.add(pad([D2, A2, D3, Fs4 - 12, A3, D4], e2 - e1 + 2.5, 0.8, 3.0, bright=1900), e1, 0.5)
for n, dt, v in ((D5, 0.0, 0.5), (Fs5, 0.45, 0.48), (A5, 0.95, 0.55), (D6, 1.75, 0.5)):
    music.add(piano(n, v, 5.0), e1 + 0.2 + dt, 0.7)
tn = tt(ec - e2 + 1.5)
gl = np.exp(np.linspace(np.log(note(D3)), np.log(note(D2 - 12)), len(tn)))
sub = np.sin(np.cumsum(2 * np.pi * gl / SR)) + 0.5 * np.sin(np.cumsum(2 * np.pi * gl * 1.5 / SR))
music.add(lp(sub, 300) * env(len(tn), 1.5, 1.5), e2, 0.42)
music.add(pad([D2, A2, D3, A3], ec - e2 + 3.5, 1.5, 3.2, bright=700), e2, 0.5)
for n, dt in ((A4, 0.6), (Fs4, 1.5), (D4, 2.5), (A3, 3.5)): music.add(piano(n, 0.36, 5), e2 + dt, 0.6)
music.add(boom(5.0, 50, 24), ec, 0.9)
music.add(pad([D3, A3, D4, Fs4], 3.6, 0.6, 2.6, bright=1500), ec + 0.1, 0.3)
music.add(bell(D5, 5, 0.4), ec + 0.15, 0.16)

# ===== SOUND DESIGN =====
ocean = noise_bed(DUR + 1.2, "ocean")
oc_auto = curve([(0, 0), (1.2, 0.55), (T["globe"] - 0.6, 0.55), (T["globe"] + 0.3, 0.0), (T["sky_hole"] - 0.3, 0.0), (T["sky_hole"] + 0.5, 0.35),
                 (T["sky_fall"], 0.12), (T["turtle_set"], 0.5), (T["otter_dive"] + 0.7, 0.5), (T["otter_dive"] + 0.9, 0.05), (T["otter_empty"] - 0.05, 0.05),
                 (T["otter_empty"] + 0.1, 0.5), (T["beaver_dive"] + 0.25, 0.5), (T["beaver_dive"] + 0.4, 0.05), (T["beaver_empty"] - 0.05, 0.05),
                 (T["beaver_empty"] + 0.1, 0.5), (T["muskrat_deep"] - 0.1, 0.5), (T["muskrat_deep"] + 0.1, 0.04), (T["gone_long"] - 0.05, 0.04),
                 (T["gone_long"] + 0.2, 0.42), (T["silence"], 0.3), (T["silence"] + 1.0, 0.1), (T["floats_up"], 0.06), (T["floats_up"] + 1.6, 0.06),
                 (T["floats_up"] + 1.9, 0.4), (T["ground"], 0.4), (T["ground"] + 1.5, 0.25), (T["alt_duck"], 0.3), (T["alt_devil"] + 0.3, 0.3),
                 (T["end_muskrat"], 0.42), (T["end_descent"] + 1.0, 0.42), (T["end_descent"] + 1.5, 0.03), (DUR, 0.0)])
sfx.b += ocean[:N] * oc_auto[:, None] * 0.085
under = noise_bed(DUR + 1.2, "under")
un_auto = curve([(0, 0), (T["otter_dive"] + 0.7, 0), (T["otter_dive"] + 0.9, 1), (T["otter_empty"] - 0.1, 1), (T["otter_empty"], 0),
                 (T["beaver_dive"], 0.9), (T["beaver_empty"] - 0.1, 1), (T["beaver_empty"], 0), (T["muskrat_deep"] - 0.05, 0), (T["muskrat_deep"] + 0.15, 1),
                 (T["gone_long"] - 0.3, 0.7), (T["gone_long"], 0), (T["floats_up"] - 0.1, 0), (T["floats_up"] + 0.2, 0.7), (T["floats_up"] + 1.6, 0.7),
                 (T["floats_up"] + 1.9, 0), (T["end_descent"] + 1.0, 0), (T["end_descent"] + 1.5, 1), (T["end_card"] + 1.0, 0.8), (DUR, 0)])
sfx.b += under[:N] * un_auto[:, None] * 0.10
wind = noise_bed(T["turtle_set"] - T["sky_hole"] + 1.0, "wind")
w_auto = curve([(0, 0), (1.8, 0.25), (2.3, 1.0), (T["birds_catch"] - T["sky_hole"] + 0.6, 1.0), (T["turtle_set"] - T["sky_hole"] + 0.3, 0.25), (T["turtle_set"] - T["sky_hole"] + 1.0, 0)], len(wind))
sfx.add(wind * w_auto[:, None], T["sky_hole"], 0.11)

def W(t, dur, f0, f1, gain, pan=0.0, peak=0.6): sfx.add(whoosh(dur, f0, f1, peak=peak), t, gain, pan)
W(T["globe"] - 0.9, 1.3, 300, 2400, 0.22, peak=0.7)                 # cut to the globe
W(cs("map4") - 0.5, 1.5, 500, 2600, 0.14, 0.3)                      # the globe spins to North America
W(T["sky_hole"] - 0.8, 1.2, 400, 3000, 0.2, peak=0.75)
W(T["sky_fall"] - 0.3, 2.4, 2400, 500, 0.2, peak=0.25)              # she falls
W(T["sky_ocean"] - 0.2, 2.2, 1800, 420, 0.16, -0.2, 0.3)
for k in range(9):                                                   # wing beats
    sfx.add(lp(whoosh(0.22, 300, 900, peak=0.4), 1400), T["birds_catch"] + 0.1 + k * 0.21, 0.2, np.sin(k * 2.1) * 0.6)
W(T["turtle_set"] - 0.1, 1.6, 220, 900, 0.16)
sfx.add(splash(0.7), T["turtle_set"] + 0.3, 0.16)                    # water sheeting off the shell
def dive(t, size, pan):
    sfx.add(splash(size), t, 0.3, pan)
    sfx.add(bubbles(2.0, 34), t + 0.12, 0.1, pan)
dive(T["otter_dive"] + 0.72, 1.0, -0.2)
sfx.add(splash(0.8), T["otter_empty"] + 0.04, 0.28, -0.15)
sfx.add(splash(1.25), T["beaver_dive"] + 0.12, 0.34, 0.2)            # tail slap
sfx.add(bubbles(1.9, 40), T["beaver_dive"] + 0.3, 0.11, 0.2)
sfx.add(splash(0.75), T["beaver_empty"] + 0.04, 0.26, 0.15)
sfx.add(splash(0.42), T["muskrat_goes"] + 1.45, 0.2)                  # a very small sound
sfx.add(bubbles(2.7, 14, 600, 2400), T["muskrat_deep"] + 0.1, 0.07)
sfx.add(bubbles(1.4, 6, 700, 2000), T["floats_up"] + 0.2, 0.05)
sfx.add(splash(0.3), T["floats_up"] + 1.75, 0.15)
sfx.add(shimmer(3.0, 0.8, 1.6, [D5, Fs5, A5], 12, 40), cs("musk5") + 1.3, 0.5)
W(T["grows_1"] - 0.3, 1.8, 300, 1800, 0.12, peak=0.8)
W(T["grows_2"] - 0.2, 1.8, 400, 2600, 0.14, peak=0.8)
W(T["ground"] - 0.5, 1.2, 500, 3200, 0.16, peak=0.85)
sfx.add(chirps(T["alt_duck"] - T["ground"] + 0.3, 2.2, 4) * env(int((T["alt_duck"] - T["ground"] + 0.3) * SR), 1.0, 0.8)[:, None], T["ground"] + 0.2, 0.05)
for t_, pan in ((T["alt_duck"], -0.3), (T["alt_leech"], 0.3), (T["alt_devil"], 0.0), (T["end_muskrat"], 0.0)):
    W(t_ - 0.22, 0.4, 900, 2800, 0.12, pan, 0.8)
sfx.add(splash(0.5), T["alt_duck"] + 0.2, 0.16, -0.3)
sfx.add(chirps(T["end_descent"] - T["end_muskrat"] + 0.8, 1.8, 8) * env(int((T["end_descent"] - T["end_muskrat"] + 0.8) * SR), 0.5, 1.0)[:, None], T["end_muskrat"], 0.04)
sfx.add(splash(0.9), T["end_descent"] + 1.2, 0.22)
sfx.add(bubbles(3.2, 10, 300, 1200), T["end_descent"] + 1.4, 0.07)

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
hall_auto = curve([(0, 0.05), (cs("musk3"), 0.05), (cs("musk4"), 0.11), (cs("grow1"), 0.07), (cs("end2"), 0.12), (DUR, 0.12)])
hall = np.stack([fftconvolve(vo, HALL[:, c])[:N] for c in (0, 1)], axis=1)
vo_st += hall * hall_auto[:, None]

MUSIC_GAIN, SFX_GAIN, VO_GAIN = 0.26, 0.8, 1.9
# ===== MIX =====
m = reverb(music.b, HALL, 0.34)
s = reverb(sfx.b, HALL, 0.16)
duck_env = np.sqrt(sosfiltfilt(butter(1, 3.0 / (SR / 2), output="sos"), vo ** 2).clip(0))
duck = 1 - 0.42 * np.clip(duck_env / 0.12, 0, 1)
m *= duck[:, None]; s *= (1 - 0.2 * np.clip(duck_env / 0.12, 0, 1))[:, None]
# overall dynamics: hold back, vanish for the silence, open up for the growth
dyn = curve([(0, 0.0), (0.3, 0.9), (T["needs_land"], 0.9), (T["muskrat_goes"], 0.85), (T["gone_long"] + 1.2, 0.7), (T["silence"] + 0.3, 0.0),
             (T["floats_up"] - 0.9, 0.0), (T["floats_up"] + 0.5, 0.8), (T["spread"], 0.95), (T["ground"], 1.15), (T["alt_duck"], 0.95),
             (T["end_card"] + 1.2, 1.0), (DUR - 0.25, 0.0), (DUR, 0.0)])
m *= dyn[:, None]
sdyn = curve([(0, 0), (0.4, 1), (T["silence"] + 0.2, 1), (T["silence"] + 1.0, 0.35), (T["floats_up"], 0.6), (T["floats_up"] + 1.5, 1), (DUR - 0.3, 1), (DUR, 0)])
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
