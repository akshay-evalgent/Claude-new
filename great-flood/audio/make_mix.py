"""Score, sound design and final mix for The Great Flood. Everything is synthesised here; no samples.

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

# ---------- more instruments and sounds for the flood ----------
def reed(n, dur, vel=1.0, vib=0.006, bend=0.0):
    """a duduk-ish double reed: a bright buzz through two vowel formants, slow vibrato that blooms, breath"""
    t = tt(dur); f = note(n) * (1 + bend * np.exp(-t * 7))
    v = 1 + vib * np.minimum(1, t / 0.6) * np.sin(2 * np.pi * 5.2 * t + rs.rand() * 6)
    ph = np.cumsum(2 * np.pi * f * v / SR)
    buzz = sum(np.sin(ph * h) / h ** 0.9 for h in range(1, 18) if note(n) * h < 9000)
    s = bp(buzz, 400, 900) * 1.0 + bp(buzz, 1100, 1700) * 0.5 + bp(rs.randn(len(t)), 700, 2600) * 0.05
    return s * env(len(t), 0.09, min(0.35, dur * 0.4)) * vel

def oud(n, vel=1.0, dur=1.8):
    """a plucked, fretless lute: Karplus-Strong with a body thump"""
    s = pluck(n, vel, dur)
    tb = tt(0.12); s[: len(tb)] += np.sin(2 * np.pi * 110 * tb) * np.exp(-tb * 40) * 0.25 * vel
    return lp(s, 3200)

def rain_bed(dur, seed):
    """steady rain: a hiss, and drops landing on everything"""
    r = np.random.RandomState(seed); n = int(dur * SR)
    x = bp(r.randn(n, 2), 900, 7500) * 0.5 + lp(r.randn(n, 2), 500) * 0.4
    drops = np.zeros((n, 2)); k = int(dur * 140)
    for _ in range(k):
        i = r.randint(0, n - 600); d = r.randint(80, 500)
        tt_ = np.arange(d) / SR; f = 1800 + r.rand() * 4500
        drops[i:i + d, r.randint(0, 2)] += np.sin(2 * np.pi * f * tt_) * np.exp(-tt_ * (300 + r.rand() * 600)) * r.rand()
    return x + drops * 0.35

def crowd(dur, voices=14, seed=3):
    """a market: many voices, none of them saying anything"""
    r = np.random.RandomState(seed); n = int(dur * SR); out = np.zeros((n, 2)); t = tt(dur)
    for _ in range(voices):
        f0 = 110 + r.rand() * 150
        pitch = f0 * (1 + 0.12 * np.sin(2 * np.pi * (0.7 + r.rand()) * t + r.rand() * 6))
        ph = np.cumsum(2 * np.pi * pitch / SR)
        src = sum(np.sin(ph * h) / h for h in range(1, 12)) + r.randn(n) * 0.3
        syl = np.clip(np.sin(2 * np.pi * (3.5 + r.rand() * 2.5) * t + r.rand() * 6), 0, 1) ** 0.7
        phrase = (np.sin(2 * np.pi * (0.15 + r.rand() * 0.2) * t + r.rand() * 6) > -0.2).astype(float)
        f1 = 500 + r.rand() * 400
        v = (bp(src, f1, f1 + 500) + bp(src, 1400, 2600) * 0.4) * syl * lp(phrase, 8)
        out += stereo(v, r.rand() * 1.8 - 0.9) * (0.4 + r.rand() * 0.6)
    return lp(out, 3500) / voices ** 0.5

def knock(vel=1.0, f=220):
    """a mallet on timber"""
    t = tt(0.5); s = np.zeros(len(t))
    for ratio, dec in ((1, 22), (2.3, 35), (3.9, 50)):
        s += np.sin(2 * np.pi * f * ratio * t) * np.exp(-t * dec) / ratio
    s += hp(rs.randn(len(t)), 1500) * np.exp(-t * 160) * 0.6
    return s * vel

def creak(dur, rate=45, f=700):
    """wood under strain: a stick-slip pulse train, wavering"""
    t = tt(dur); r_ = rate * (1 + 0.35 * np.sin(2 * np.pi * 0.7 * t + rs.rand() * 6))
    ph = np.cumsum(r_ / SR); pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    s = bp(pulses, f * 0.6, f * 1.6, 2) * 4 + bp(rs.randn(len(t)), f, f * 2) * 0.05
    return s * np.sin(np.pi * t / dur) ** 0.8

def whisper(dur, seed=5):
    """breath shaped like speech, no words"""
    r = np.random.RandomState(seed); t = tt(dur); x = r.randn(len(t))
    f = 1400 + 700 * np.sin(2 * np.pi * 2.3 * t) + 400 * np.sin(2 * np.pi * 5.1 * t + 1)
    out = np.zeros(len(t)); step = int(0.02 * SR)
    for i in range(0, len(t) - step, step):
        out[i:i + step] = bp(x[i:i + step + 200], max(300, f[i] - 500), f[i] + 600)[:step]
    syl = np.clip(np.sin(2 * np.pi * 4.3 * t), 0, 1) ** 0.6
    return hp(out, 900) * syl * np.sin(np.pi * t / dur) ** 0.6

def wings(dur, rate=7.0):
    t = tt(dur); flap = np.clip(np.sin(2 * np.pi * rate * t), 0, 1) ** 3
    return bp(rs.randn(len(t)), 250, 1800) * flap * env(len(t), 0.05, 0.6)

def caw(vel=1.0):
    """a raven: a rough nasal tone with a falling bend"""
    t = tt(0.42); f = 620 * (1 + 0.25 * np.exp(-t * 10)) * (1 - 0.18 * t)
    ph = np.cumsum(2 * np.pi * f / SR); rough = 1 + 0.6 * np.sin(2 * np.pi * 63 * t)
    s = sum(np.sin(ph * h) / h ** 0.6 for h in range(1, 14)) * rough
    s = bp(s, 700, 2600) + bp(rs.randn(len(t)), 900, 3000) * 0.2
    return s * np.sin(np.pi * t / 0.42) ** 0.5 * vel

def lap(dur, seed=8):
    """small water against wood"""
    r = np.random.RandomState(seed); n = int(dur * SR); out = np.zeros((n, 2)); t0 = 0.2
    while t0 < dur - 0.6:
        d = 0.3 + r.rand() * 0.5; tl = tt(d)
        w = lp(r.randn(len(tl)), 600 + r.rand() * 500) * np.sin(np.pi * tl / d) ** 2
        i = int(t0 * SR); out[i:i + len(w)] += stereo(w, r.rand() - 0.5)[: n - i]
        t0 += 0.5 + r.rand() * 0.9
    return out

def flame(dur):
    """a small fire or lamp: soft roar and pops"""
    x = lp(rs.randn(int(dur * SR)), 300) * 0.6
    pops = np.zeros(len(x))
    for _ in range(int(dur * 9)):
        i = rs.randint(0, len(x) - 400); d = 200 + rs.randint(0, 200); tl = np.arange(d) / SR
        pops[i:i + d] += hp(rs.randn(d), 2000) * np.exp(-tl * 400) * rs.rand()
    return x + pops * 0.8

# ---------- cue points ----------
T = dict(SHOT)
nxt = {sid: (list(SHOT.values())[k + 1] if k + 1 < len(SHOT) else DUR) for k, sid in enumerate(SHOT)}
music, sfx = Bus(), Bus()
# D Hijaz (Phrygian dominant): D E♭ F♯ G A B♭ C. The old Near-Eastern colour, held until land is found;
# then D major for the hope of the dove and the mountain.
D1, A1, D2, Eb2, F2, Fs2, G2, A2, Bb2, C3, D3, Eb3, F3, Fs3, G3, A3, Bb3, C4, Cs4, D4, Eb4, E4, F4, Fs4, G4, A4, Bb4, B4, C5, Cs5, D5, E5, Fs5, A5 = \
    26, 33, 38, 39, 41, 42, 43, 45, 46, 48, 50, 51, 53, 54, 55, 57, 58, 60, 61, 62, 63, 64, 65, 66, 67, 69, 70, 71, 72, 73, 74, 76, 78, 81
THEME = [(A4, 0.0, 0.85), (Bb4, 0.85, 0.45), (A4, 1.3, 0.45), (G4, 1.75, 0.55), (Fs4, 2.3, 0.75), (Eb4, 3.05, 0.45), (D4, 3.5, 1.7)]
def theme(t0, vel=0.5, transpose=0, notes=None, stretch=1.0):
    for n, dt, d in (notes or THEME):
        music.add(reed(n + transpose, d * stretch + 0.25, vel), t0 + dt * stretch, 0.5)
def strikes():
    for sh in SH:
        for k in sh.get("strikes", []): yield SHOT[sh["id"]] + k, sh["id"]

# ===== SCORE =====
# 1. Clay. A low drone, and the theme on a lone reed, as if from very far back.
music.add(boom(5.0, 52, 24), 0.2, 0.7)
music.add(pad([D2, A2, D3], T["hook_sea"] + 0.8, 2.0, 1.2, bright=500), 0.2, 0.5)
for k, (n, dt) in enumerate(((D4, 0.6), (Eb4, 1.2), (Fs4, 1.65), (G4, 2.1), (A4, 2.7), (G4, 3.5))):
    music.add(oud(n, 0.45), dt, 0.55, 0.3 * np.sin(k))

# 2. The flood, in one line: drums and low voices under the storm.
h0, g0 = T["hook_sea"], T["globe"]
music.add(boom(5.0, 60, 25), cs("hook2") + 0.0, 0.9)
music.add(choir([D3, A3, D4], g0 - h0 + 0.8, 0.4, 1.2), h0, 0.35)
music.add(pad([D2, A2, Bb2, D3], g0 - h0 + 0.6, 0.3, 1.0, bright=900), h0, 0.5)
for k in range(5): music.add(drum(0.8 - k * 0.1, 40), cs("hook2") + 0.02 + k * 0.62, 0.9)

# 3. The globe: a frame-drum walk and the oud, a bell for each place.
m0 = T["city"]
music.add(pad([D2, A2, D3], m0 - g0 + 1.0, 0.8, 1.5, bright=900), g0, 0.5)
music.add(pad([D3, Fs3, A3], m0 - g0, 1.5, 1.5, bright=1500), g0 + 0.3, 0.12)
riff = [D4, Eb4, Fs4, G4, A4, G4, Fs4, Eb4]
t = g0 + 0.25; i = 0
while t < m0 - 0.8:
    music.add(oud(riff[i % 8] - (12 if i % 8 == 0 else 0), 0.35 + 0.1 * (i % 4 == 0)), t, 0.5, 0.35 * np.sin(i))
    music.add(drum(0.4 if i % 4 == 0 else 0.18, 48 if i % 2 == 0 else 60), t, 0.6)
    t += 0.3; i += 1
for cue, n, pan in (("map1", A4, -0.4), ("map2", C5, 0.3), ("map3", D5, -0.2), ("map4", E5, 0.4), ("map5", A5, -0.3)):
    music.add(bell(n, 5.0), ce(cue) - 0.5, 0.16, pan)
music.add(pad([D2, A2, D3, Fs3, A3], 4.0, 1.2, 2.0, bright=2000), cs("map6") - 0.2, 0.22)

# 4. Shuruppak at dusk: the theme in full; then the gods, low and dark.
theme(m0 + 0.3, 0.42)
music.add(pad([D2, A2, D3], T["gods"] - m0 + 0.5, 1.0, 0.6, bright=800), m0, 0.45)
gd0, wr0 = T["gods"], T["reed_house"]
music.add(pad([D1 + 12, A1 + 12, Eb2 + 12], wr0 - gd0 + 0.5, 0.4, 1.0, bright=500), gd0, 0.6)
music.add(choir([D3, Eb3, A3], wr0 - gd0 + 0.3, 0.6, 0.8), gd0, 0.32)
music.add(boom(4.0, 50, 24), T["gods2"] + 0.1, 0.6)
music.add(boom(4.5, 58, 22), cs("mes3") + 1.0, 0.9)                         # "drown everyone"

# 5. A whisper in the dark: nearly nothing. A thin high note, and the name.
music.add(pad([A4, D5], wr0 - gd0 + 4.5, 2.0, 1.5, bright=2500), wr0 + 0.4, 0.06)
music.add(bell(D5, 5.0, 0.5), cs("warn2") + 0.05, 0.15)

# 6. Tear it down, build: the frame drum and hammers become one rhythm, the harmony climbs.
b0, c0 = T["tear_down"], T["cube"]
music.add(pad([D2, A2, D3, Fs3], c0 - b0 + 0.6, 0.3, 0.6, bright=1300), b0, 0.45)
t = b0 + 0.1; k = 0
while t < c0 - 0.2:
    music.add(drum(0.55 + 0.2 * (k % 4 == 0), 44), t, 0.8)
    if k % 2: music.add(drum(0.25, 62), t + 0.2, 0.6)
    t += 0.42; k += 1
for k, n in enumerate([D4, Fs4, A4, G4, Fs4, Eb4, D4, A3, D4, Fs4, A4, C5, Bb4, A4, G4, Fs4]):
    music.add(oud(n, 0.4), b0 + 0.1 + k * 0.29, 0.5, 0.3 * np.sin(k * 1.7))
# the cube: a wall of sound for a wall of wood
music.add(boom(5.0, 62, 24), c0 + 0.05, 0.95)
music.add(choir([D3, A3, D4, Fs4], T["animals"] - c0 + 0.8, 0.1, 1.0), c0, 0.45)
music.add(pad([D2, A2, D3, Fs3, A3], T["animals"] - c0 + 0.6, 0.05, 1.0, bright=1800), c0, 0.5)

# 7. Loading, the door: the drums thin to a pulse, a held breath.
a0, dr0, s0 = T["animals"], T["door"], T["storm_wall"]
music.add(pad([D2, A2, Eb3, A3], s0 - a0 + 0.3, 0.4, 0.3, bright=900), a0, 0.42)
t = a0 + 0.2
while t < s0 - 0.3: music.add(drum(0.35, 42), t, 0.7); t += 0.8
tn = tt(s0 - dr0 + 0.05); sw = sum(np.sin(2 * np.pi * note(n) * tn) for n in (D3, Eb3, A3, D4)) * (tn / tn[-1]) ** 2.5
music.add(lp(sw, 2200), dr0, 0.18)

# 8. The storm: everything at once, then the voices quaking with the gods.
w0, in0, cl0 = T["waves"], T["inside"], T["calm"]
music.add(boom(5.0, 66, 22), s0, 1.0)
music.add(pad([D1 + 12, A1 + 12, D2, Eb2 + 12, A2], cl0 - s0, 0.05, 0.25, bright=1100), s0, 0.6)
t = s0; k = 0
while t < cl0 - 0.35:
    v = 1.0 if t < in0 else 0.75
    music.add(drum(v, 36), t, 1.0); music.add(boom(1.6, 64, 30) * 0.4, t, 0.55 * v)
    music.add(drum(v * 0.5, 54), t + 0.21, 0.7); music.add(drum(v * 0.4, 58), t + 0.42, 0.7)
    t += 0.63; k += 1
qt = T["gods_afraid"]
music.add(choir([D4, Eb4, A4, D5], w0 - qt + 0.4, 0.3, 0.5) * (1 + 0.4 * np.sin(2 * np.pi * 7 * tt(w0 - qt + 0.4)))[:, None], qt, 0.4)
# --- the sea goes still: cl0 .. clay is left nearly empty on purpose ---

# 9. Clay: one low string, a long way down.
cy0, wi0 = T["clay"], T["window"]
music.add(pad([D2, A2, D3], wi0 - cy0 + 1.0, 1.5, 1.0, bright=600), cy0 - 0.3, 0.45)
music.add(pad([F3, A3, D4], wi0 - cy0, 2.0, 1.0, bright=1100), cy0 + 0.3, 0.15)

# 10. The window: the theme, slowly, alone. He weeps.
dv0, rv0, mt0, ol0 = T["dove"], T["raven"], T["mountain"], T["olive"]
music.add(pad([D2, A2, D3, F3], dv0 - wi0 + 0.6, 0.8, 0.8, bright=1000), wi0, 0.4)
theme(wi0 + 0.25, 0.48, stretch=0.78)
# 11. Birds: the oud picks up, hopeful, unresolved; the raven does not come back; then land, in D major.
music.add(pad([D3, A3, D4], mt0 - dv0 + 0.3, 0.4, 0.6, bright=1600), dv0, 0.3)
for k, n in enumerate([A4, D5, A4, G4, Fs4, G4, A4, D5, Cs5, A4, G4, E4]):
    music.add(oud(n, 0.36), dv0 + 0.15 + k * 0.34, 0.5, 0.4 * np.sin(k))
music.add(boom(4.0, 50, 26), mt0, 0.55)
music.add(choir([D4, Fs4, A4, D5], ol0 - mt0 + 1.0, 0.3, 1.0), mt0, 0.42)
music.add(pad([D2, A2, D3, Fs3, A3, D4], ol0 - mt0 + 0.8, 0.2, 1.0, bright=2400), mt0, 0.5)
music.add(shimmer(ol0 - mt0 + 1.0, 0.3, 1.0, [D5, Fs5, A5, E5], 21, 60), mt0 + 0.1, 0.6)

# 12. Two more tellings: a warm bell for Noah's dove; a tanpura drone for Manu.
mf0, is0, te0, ec0 = T["manu_fish"], T["ishtar"], T["tablet_end"], T["end_card"]
music.add(pad([G2, D3, G3, B4 - 12, D4], mf0 - ol0 + 0.5, 0.4, 0.8, bright=2200), ol0, 0.38)
music.add(bell(B4, 5.0), ol0 + 0.3, 0.14, -0.3); music.add(bell(D5, 5.0), ol0 + 1.4, 0.12, 0.3)
tn = tt(is0 - mf0 + 0.5)
tan = sum(np.sin(2 * np.pi * note(D2) * h * tn + 0.6 * np.sin(2 * np.pi * 0.9 * tn)) / h ** 0.7 for h in range(1, 14))
tan += sum(np.sin(2 * np.pi * note(A2) * h * tn + 0.5 * np.sin(2 * np.pi * 0.6 * tn)) / h ** 0.8 for h in range(1, 10)) * 0.6
music.add(lp(tan, 3000) * env(len(tn), 0.3, 0.8) * 0.4, mf0, 0.17)
music.add(bell(A4, 5.0, 0.6), mf0 + 0.2, 0.14, 0.2)

# 13. Ishtar's oath, then back to the clay: the theme one last time, and the card.
music.add(pad([D2, A2, D3, F3, A3], ec0 - is0 + 0.5, 0.8, 1.0, bright=1300), is0, 0.42)
theme(is0 + 0.3, 0.4, stretch=0.9)
music.add(bell(A5, 4.0, 0.3), cs("end1") + 2.2, 0.08, 0.4)                # the jewels
music.add(bell(D5, 5.0, 0.4), cs("end2") + 0.1, 0.16)
music.add(boom(5.0, 50, 24), ec0, 0.8)
music.add(pad([D2, A2, D3, Fs3, A3], DUR - ec0 + 0.3, 0.5, 2.6, bright=1500), ec0, 0.42)
for k, (n, dt) in enumerate(((D4, 0.3), (Fs4, 0.75), (A4, 1.2), (D5, 1.9))):
    music.add(oud(n, 0.4, 2.5), ec0 + dt, 0.5, 0.3 * np.sin(k))

# ===== SOUND DESIGN =====
def W(t, dur, f0, f1, gain, pan=0.0, peak=0.6): sfx.add(whoosh(dur, f0, f1, peak=peak), t, gain, pan)
# rain wherever the picture rains, following src/shots.json
amt = [(0, 0)]
for sh in SH:
    a = sh.get("rain", {}).get("amount", 0); t0 = SHOT[sh["id"]]; t1 = nxt[sh["id"]]
    amt += [(t0 + 0.02, a), (t1 - 0.02, a)]
storm = (s0, cl0)                                     # between these it never lets up
amt = [(t, max(v, 0.85) if storm[0] <= t < storm[1] else v) for t, v in amt] + [(DUR, 0)]
rcurve = lp(curve(amt), 3.0)
sfx.add(rain_bed(DUR, 1) * rcurve[: int(DUR * SR)][:, None], 0, 0.075)
# thunder after every flash, the bigger the storm the closer
for t, sid in strikes():
    near = sid in ("storm_wall", "gods_afraid", "waves", "hook_sea")
    sfx.add(thunder(1.0 if near else 0.7), t + (0.06 if near else 0.35), 0.3 if near else 0.22, rs.rand() - 0.5)
# the opening: dust and a low wind
sfx.add(noise_bed(T["hook_sea"] + 0.5, "wind") * env(int((T["hook_sea"] + 0.5) * SR), 1.5, 0.5)[:, None], 0, 0.03)
# the hook's sea
sfx.add(noise_bed(g0 - h0 + 0.3, "ocean") * env(int((g0 - h0 + 0.3) * SR), 0.1, 0.4)[:, None], h0, 0.12)
W(g0 - 0.8, 1.3, 2400, 300, 0.18, peak=0.7)
W(ce("map5") - 1.3, 1.1, 400, 2600, 0.12, 0.3, 0.7)            # across the Atlantic
W(m0 - 0.6, 1.0, 1800, 300, 0.14, peak=0.7)
# Shuruppak: river, evening birds, a city murmuring
sfx.add(chirps(gd0 - m0 + 0.4, 1.6, 4) * env(int((gd0 - m0 + 0.4) * SR), 0.3, 0.3)[:, None], m0, 0.03)
sfx.add(lap(gd0 - m0 + 0.3), m0, 0.08)
sfx.add(crowd(gd0 - m0 + 0.4, 10, 1) * env(int((gd0 - m0 + 0.4) * SR), 0.4, 0.3)[:, None], m0, 0.06)
sfx.add(rumble(wr0 - gd0, 0.5, 0.8, 70), gd0, 0.12)
# too many, too loud: the market, right in our ears, then gone on the cut
cr0, cr1 = T["crowd"], T["gods2"]
sfx.add(crowd(cr1 - cr0 + 0.1, 18, 2) * env(int((cr1 - cr0 + 0.1) * SR), 0.06, 0.08)[:, None], cr0, 0.55)
for k in range(int((cr1 - cr0) / 0.3)): sfx.add(drum(0.4, 70), cr0 + 0.05 + k * 0.3, 0.12, 0.5)
for k, n in enumerate([D5, A4, D5, Eb4 + 12, D5]): sfx.add(pluck(n, 0.35, 0.9), cr0 + 0.1 + k * 0.28, 0.1, -0.5)
# the reed house: crickets, the lamp, and the whisper coming through the wall
ut0 = T["utna_face"]
sfx.add(crickets(ut0 - wr0 + 0.6, 3) * env(int((ut0 - wr0 + 0.6) * SR), 0.5, 0.5)[:, None], wr0, 0.012)
sfx.add(flame(ut0 - wr0 + 1.0) * env(int((ut0 - wr0 + 1.0) * SR), 0.2, 0.6), wr0, 0.05, 0.1)
sfx.add(whisper(2.6, 5), cs("warn1") + 0.9, 0.09, 0.6)
sfx.add(whisper(1.6, 6), ce("warn1") - 0.2, 0.07, 0.75)
sfx.add(bp(rs.randn(int(2.0 * SR)), 1500, 6000) * env(int(2.0 * SR), 0.6, 0.8), cs("warn1") + 1.2, 0.04, 0.7)   # the reeds stir
# tear down, build: reeds ripping, hammers, a building site at dusk
bd0 = T["build"]
for k in range(4): sfx.add(crackle(0.35, 80, 400, 2500), b0 + 0.25 + k * 0.45, 0.16, 0.3 * np.sin(k))
for k in range(int((c0 - bd0) / 0.21)):
    sfx.add(knock(0.3 + 0.5 * rs.rand(), 160 + rs.rand() * 180), bd0 + 0.05 + k * 0.21 + rs.rand() * 0.05, 0.12, rs.rand() * 1.6 - 0.8)
sfx.add(flame(c0 - bd0 + 0.4), bd0, 0.06)
sfx.add(crowd(c0 - bd0 + 0.3, 8, 4), bd0, 0.05)
# loading: hooves on the ramp, wind getting up; the door shuts on the storm
for k in range(int((dr0 - a0) / 0.17)): sfx.add(knock(0.15 + 0.2 * rs.rand(), 110 + rs.rand() * 60), a0 + k * 0.17 + rs.rand() * 0.06, 0.12, rs.rand() - 0.5)
wind_storm = cl0 - a0
sfx.add(noise_bed(wind_storm, "wind") * curve([(0, 0.2), (s0 - a0, 0.5), (s0 - a0 + 0.3, 1.0), (wind_storm - 0.4, 1.0), (wind_storm, 0)], int(wind_storm * SR))[:, None], a0, 0.17)
sfx.add(knock(1.0, 70) + boom(1.5, 70, 35)[: int(0.5 * SR)] * 0.6, s0 - 0.12, 0.4)          # the door
W(s0 - 0.4, 1.6, 200, 3000, 0.25, peak=0.3)
# the storm: waves breaking, and inside, the wood straining
sfx.add(noise_bed(cl0 - s0, "ocean") * env(int((cl0 - s0) * SR), 0.5, 0.1)[:, None] * 1.4, s0, 0.1)
for k, dt in enumerate((0.15, 0.85)): sfx.add(splash(1.6), w0 + dt, 0.14, 0.4 * (k - 0.5))
sfx.add(creak(1.2, 40, 500), in0 + 0.1, 0.14, -0.3); sfx.add(creak(0.9, 55, 800), in0 + 0.8, 0.1, 0.4)
sfx.add(lp(rain_bed(cl0 - in0, 4), 900) * 2, in0, 0.06)                 # the storm heard through the hull
# the stillness: one drip, a little water, then quiet
sfx.add(lap(cy0 - cl0 + 0.5, 9) * env(int((cy0 - cl0 + 0.5) * SR), 1.0, 0.5)[:, None], cl0 + 0.2, 0.05)
sfx.add(bell(D5 + 12, 2.0, 0.2) * 0.3, cl0 + 1.6, 0.03, 0.3)
# clay: underwater
sfx.add(noise_bed(wi0 - cy0 + 0.3, "under") * env(int((wi0 - cy0 + 0.3) * SR), 0.3, 0.4)[:, None], cy0, 0.06)
sfx.add(bubbles(wi0 - cy0, 3, 250, 900), cy0 + 0.2, 0.05)
# the window: a hatch scraping open, a gull-less sea
sfx.add(creak(0.7, 30, 450), wi0 + 0.05, 0.16, -0.4)
sfx.add(lap(ol0 - wi0 + 0.4, 10), wi0 + 0.3, 0.06)
sfx.add(wings(1.2, 7.5), dv0 + 0.1, 0.12, 0.3)
sfx.add(caw(0.9), rv0 + 0.4, 0.14, -0.2); sfx.add(caw(0.7), rv0 + 1.15, 0.1, -0.35)
sfx.add(wings(1.4, 5.5), rv0 + 0.05, 0.08, -0.2)
sfx.add(noise_bed(ol0 - mt0 + 0.5, "wind") * env(int((ol0 - mt0 + 0.5) * SR), 0.4, 0.4)[:, None], mt0, 0.05)
sfx.add(chirps(ol0 - mt0, 1.2, 9), mt0 + 0.3, 0.025)
sfx.add(wings(1.6, 6.5), ol0 + 0.1, 0.07, 0.2)
# Manu: the sea and the monsoon
sfx.add(noise_bed(is0 - mf0 + 0.3, "ocean") * env(int((is0 - mf0 + 0.3) * SR), 0.3, 0.5)[:, None], mf0, 0.14)
sfx.add(splash(1.0), mf0 + 0.5, 0.12, 0.3)
# Ishtar: a candle; the beads
sfx.add(flame(te0 - is0 + 0.3) * 0.6, is0, 0.04, -0.4)
for k in range(5): sfx.add(bell(A5 + 12 + (k % 3) * 2, 0.6, 0.3) * 0.2, is0 + 0.6 + k * 0.09, 0.03, 0.1)
W(te0 - 0.3, 1.2, 1600, 300, 0.07)
sfx.add(noise_bed(DUR - te0, "wind") * env(int((DUR - te0) * SR), 0.6, 2.0)[:, None], te0, 0.025)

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
hall_auto = curve([(0, 0.09), (cs("map1"), 0.05), (cs("warn2"), 0.12), (cs("warn3"), 0.08), (cs("calm1"), 0.1), (cs("calm2"), 0.14), (cs("bird1"), 0.06), (cs("end1"), 0.08), (cs("end2"), 0.14), (DUR, 0.14)])
hall = np.stack([fftconvolve(vo, HALL[:, c])[:N] for c in (0, 1)], axis=1)
vo_st += hall * hall_auto[:, None]

MUSIC_GAIN, SFX_GAIN, VO_GAIN = 0.26, 0.8, 1.9
# ===== MIX =====
m = reverb(music.b, HALL, 0.34)
s = reverb(sfx.b, HALL, 0.16)
duck_env = np.sqrt(sosfiltfilt(butter(1, 3.0 / (SR / 2), output="sos"), vo ** 2).clip(0))
duck = 1 - 0.42 * np.clip(duck_env / 0.12, 0, 1)
m *= duck[:, None]; s *= (1 - 0.38 * np.clip(duck_env / 0.12, 0, 1))[:, None]
# overall dynamics: hold back, open at the crack, tire with him, vanish for the silence, open up as the world is made
dyn = curve([(0, 0.0), (0.3, 0.9), (h0, 1.0), (g0, 0.9), (gd0, 1.0), (wr0, 0.7), (b0, 0.95), (c0 + 0.5, 1.1), (a0, 0.9), (s0, 0.9), (cl0 - 0.05, 0.85),
             (cl0 + 0.25, 0.0), (cy0 - 0.4, 0.0), (cy0 + 0.6, 0.85), (mt0, 0.8), (ol0 + 0.5, 0.9), (ec0, 1.05), (DUR - 0.25, 0.0), (DUR, 0.0)])
m *= dyn[:, None]
sdyn = curve([(0, 0), (0.4, 1), (cl0 - 0.05, 1), (cl0 + 0.3, 0.5), (DUR - 0.3, 1), (DUR, 0)])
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
mix = limit(np.tanh(mix * 1.25) / np.tanh(1.25) * 0.98) * 0.9     # ≈ -14.5 LUFS, -1.5 dBTP
total = int(DUR * SR)
for name, x in (("mix", mix), ("vo", limit(vo_st)), ("score", limit(score * 1.6))):
    sf.write(f"build/{name}.wav", x[:total], SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"build/{name}.wav", "-c:a", "libmp3lame", "-b:a", "256k", f"public/audio/{name}.mp3"], check=True)
print("wrote public/audio/{mix,vo,score}.mp3", round(DUR, 2), "s")
