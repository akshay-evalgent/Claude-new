"""Shared audio for the 'How to build' series: light marimba bed, wind ambience, ice crack.
usage: python3 scripts/build/make_build_audio.py public/audio/build 76"""
import os, sys, wave
import numpy as np
SR = 44100
OUT = sys.argv[1]
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 76
rng = np.random.default_rng(5)
def write(name, x):
    x = np.asarray(x, float)
    if x.ndim == 1: x = np.stack([x, x], 1)
    x = x / (np.abs(x).max() or 1) * 0.89
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
def t_(d): return np.arange(int(SR * d)) / SR
def lp(x, c):
    a = 1 - np.exp(-2 * np.pi * c / SR); y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y
def hz(n):
    m = {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}
    return 440 * 2 ** ((m[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)
def mar(f, d=0.7, v=0.5):
    t = t_(d)
    return (np.sin(2*np.pi*f*t)*np.exp(-t*6) + 0.3*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*20)) * np.minimum(1, t/0.002) * v
mix = np.zeros(int((DUR + 2) * SR))
def place(x, at, g=1.0):
    s = int(at * SR); e = min(len(mix), s + len(x)); mix[s:e] += x[:e - s] * g
beat = 60 / 104
prog = [["C3","E4","G4","C5"], ["A2","E4","A4","C5"], ["F2","F4","A4","C5"], ["G2","D4","G4","B4"]]
pat = [1, 2, 3, 2, 1, 3, 2, 3]
n_bars = int(DUR / (beat * 4)) + 1
for b in range(n_bars):
    ch = prog[b % 4]; t0 = b * beat * 4
    place(mar(hz(ch[0]), 1.2, 0.7), t0); place(mar(hz(ch[0]), 1.0, 0.5), t0 + beat * 2)
    for i, k in enumerate(pat):
        place(mar(hz(ch[k]), 0.6, 0.38 if i % 2 else 0.48), t0 + i * beat / 2)
m = mix[: int(DUR * SR)]
fade = np.ones(len(m)); fade[-int(2 * SR):] = np.linspace(1, 0, int(2 * SR))
write("build-music.wav", m * fade)
n = rng.standard_normal(int(DUR * SR))
gust = 0.5 + 0.5 * np.sin(2 * np.pi * t_(DUR) * 0.13) * np.sin(2 * np.pi * t_(DUR) * 0.051 + 1)
write("wind.wav", lp(n, 500) * (0.4 + 0.6 * gust))
t = t_(0.6)
crack = rng.standard_normal(len(t)) * np.exp(-t * 18)
crack = crack - lp(crack, 1800)
crack[: int(0.01 * SR)] *= 3
write("ice.wav", crack + 0.4 * np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 30))
print("build audio ok")
