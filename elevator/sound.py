"""Sound design for "The Falling Elevator", synthesised from scratch (no samples) with the shared
toolkits (../lightning/sound.py as K, ../pool/sound.py as PS), the same way as ../doghouse/sound.py:
lobby room tone and the elevator's hum and ding, the doors, a cable's crack and twang, the fall's
rising wind, flickering-light buzz, the safety brakes' screech and spark hiss, the thump of the stop,
footsteps and a fall down the stairs, and a music bed (a tense pulse for the fall, a hard stop for
"But here's the thing", a light pizzicato for the facts and a comic tag at the end).
Mixed under the narration with ducking.

usage: <venv>/bin/python sound.py   (needs numpy, scipy, soundfile; reads $QS_SCRATCH/vo.wav)
writes $QS_SCRATCH/mix.wav (48 kHz stereo)
"""
import importlib.util, os, sys
import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline  # noqa: E402  (loaded first, so the shared toolkits below use this film's timing)
from timeline import SHOT, SHOTS, END, FPS, f  # noqa: E402

_spec = importlib.util.spec_from_file_location("psound", os.path.join(HERE, "..", "pool", "sound.py"))
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
K = PS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, fade, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.fade, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(31)


def at(name, u):
    a, b = f(SHOT[name][0]), f(SHOT[name][1]) - 1
    return (a + (b - a) * u - 1) / FPS


# ----------------------------------------------------------------------------- new sounds
def ding():
    n = sec(1.6)
    return norm(sine(1318.5, 1.6) * expdecay(n, 0.5) + 0.5 * sine(1046.5, 1.6) * expdecay(n, 0.7) + 0.2 * sine(2637, 1.6) * expdecay(n, 0.2))


def door_slide(dur=0.9):
    n = sec(dur)
    return norm(filt(noise(dur), "bp", [150, 900]) * adsr(n, 0.1, dur - 0.2, 0.6, 0.1))


def car_hum(dur):
    n = sec(dur); t = np.arange(n) / SR
    return norm(sine(60, dur) * 0.5 + sine(120, dur) * 0.3 + filt(noise(dur), "lp", 300) * 0.2) * (1 + 0.05 * np.sin(2 * np.pi * 0.3 * t))


def snap():
    """A steel rope letting go: a whip-crack, a long metallic twang, debris rattle."""
    n = sec(2.0)
    crack = filt(noise(2.0), "hp", 1500) * expdecay(n, 0.012, 0.0005)
    tw = sum(sine(fq, 2.0, fq * 0.86) * expdecay(n, 0.35) * g for fq, g in ((410, 1.0), (823, 0.5), (1290, 0.3), (1977, 0.2)))
    rattle = K.clicks(2.0, 40, [1500, 6000]) * expdecay(n, 0.5)
    return norm(crack * 2.0 + tw * 0.6 + rattle * 0.5)


def wind_rise(dur, f0=200, f1=1400):
    n = sec(dur)
    x = K.sweep_bp(noise(dur), f0, f1, q=1.2, curve=1.5)
    return norm(x * np.linspace(0.3, 1.0, n) + filt(brown(dur), "lp", 120) * 0.7)


def screech(dur):
    """Brake wedges grinding on the rail: a harsh squeal over grinding noise, fading as the car stops."""
    n = sec(dur); t = np.arange(n) / SR
    sq = np.sin(2 * np.pi * np.cumsum(2400 + 300 * np.sin(2 * np.pi * 7 * t)) / SR) * 0.4
    grind = filt(noise(dur), "bp", [600, 5000]) * (0.6 + 0.4 * np.abs(filt(noise(dur), "lp", 30)) * 6)
    return norm((sq + grind) * adsr(n, 0.01, dur * 0.7, 1.0, dur * 0.3) * np.linspace(1.0, 0.3, n))


def hiss(dur):
    n = sec(dur)
    return norm(K.clicks(dur, 400, [3000, 9000]) * adsr(n, 0.01, dur, 1.0))


def body_thud():
    n = sec(0.5)
    return norm(sine(80, 0.5, 50) * expdecay(n, 0.09) + filt(noise(0.5), "lp", 900) * expdecay(n, 0.03) * 0.7)


def step():
    n = sec(0.25)
    return norm(filt(noise(0.25), "bp", [200, 2500]) * expdecay(n, 0.02) + sine(110, 0.25) * expdecay(n, 0.03) * 0.4)


# ----------------------------------------------------------------------------- the mix
def build():
    vo, vsr = sf.read(os.path.join(SCRATCH, "vo.wav"))
    if vo.ndim > 1:
        vo = vo.mean(1)
    if vsr != SR:
        vo = signal.resample_poly(vo, SR, vsr)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    amb, sfx, mus = Track(), Track(), Track()
    D = END + 0.3

    lobby = norm(PS.room_tone(D)[:N] * 0.8 + filt(noise(D)[:N], "lp", 400) * 0.1)
    inside = norm(car_hum(D)[:N] * 0.8 + PS.room_tone(D)[:N] * 0.3)
    shaft = norm(filt(PS.wind(D)[:N], "lp", 700) * 0.7 + filt(brown(D)[:N], "lp", 90) * 0.5)
    beds = {"lobby": lobby, "car": inside, "shaft": shaft}
    for name, t0, t1, v in SHOTS:
        i0, i1 = sec(t0), min(N, sec(t1))
        seg = fade(beds[v][i0:i1], 0.015, 0.015)
        amb.L[i0:i1] += seg; amb.R[i0:i1] += seg

    # the ride starts: button, doors, ding
    sfx.add(at("alone", 0.38), PS.click(), -18, 0.3)
    sfx.add(at("alone", 0.62), door_slide(0.9), -16)
    sfx.add(at("alone", 0.95), PS.clunk(), -16)
    # the snap, the drop, the fall
    sfx.add(at("snap", 0.33), snap(), -4)
    sfx.add(SHOT["drop"][0] - 0.05, K.whoosh(0.8, 200, 1800, 300), -10)
    sfx.add(SHOT["drop"][0], wind_rise(SHOT["drop"][1] - SHOT["drop"][0] + 0.2, 150, 900), -10)
    sfx.add(SHOT["speed"][0], wind_rise(SHOT["speed"][1] - SHOT["speed"][0] + 0.2, 500, 2200), -7)
    for name in ("jump", "hop", "flat", "cover"):          # inside, the fall is a muffled roar and a buzz
        a, b, _ = SHOT[name]
        sfx.add(a, filt(wind_rise(b - a, 150, 700), "lp", 900), -14)
        sfx.add(a, K.buzz(b - a, 120, 0.8), -32)
    sfx.add(at("hop", 0.55), step(), -12)
    # here's the thing: silence, then the ropes creak
    sfx.add(at("cables", 0.2), K.creak(1.2), -22)
    sfx.add(at("onecable", 0.3), K.creak(1.4), -20)
    # all snap, brakes, stop
    for k in range(4):
        sfx.add(at("allsnap", 0.38) + k * 0.05, snap(), -8 - k, (k - 1.5) * 0.3)
    a, b, _ = SHOT["clamp"]
    stop_t = a + 4.6 / (0.9 * 9.81) + 0.04
    sfx.add(a + 0.02, screech(stop_t - a + 0.2), -5)
    sfx.add(a + 0.02, hiss(stop_t - a), -14)
    sfx.add(stop_t, PS.big_thud(), -5)
    sfx.add(stop_t + 0.05, body_thud(), -10)
    sfx.add(at("stop", 0.5), filt(noise(0.6), "bp", [300, 1200]) * adsr(sec(0.6), 0.1, 0.5, 0.0), -26)   # the exhale
    # out of the lift, toward the stairs; the trip and the tumble
    sfx.add(at("stairs", 0.02), ding(), -16)
    sfx.add(at("stairs", 0.08), door_slide(0.9), -18)
    tt = at("stairs", 0.15)
    while tt < SHOT["stairs"][1]:
        sfx.add(tt, step(), -18, 0.2); tt += 0.5
    sfx.add(at("trip", 0.03), step(), -16)
    sfx.add(at("trip", 0.12), step(), -10)
    for u in (0.42, 0.47, 0.51, 0.55, 0.58, 0.61):
        sfx.add(at("trip", u), body_thud(), -7 - rng.uniform(0, 4), rng.uniform(-0.3, 0.3))

    # music
    beat = 60 / 120
    t = SHOT["snap"][0] + 0.4
    while t < SHOT["cover"][1] - 0.1:                     # the fall: a fast low pulse with a rising tone
        mus.add(t, PS.kick(), -20)
        mus.add(t, PS.pluck(73.4, 0.18, 900), -22)
        t += beat / 2
    mus.add(SHOT["drop"][0], K.pad(SHOT["cover"][1] - SHOT["drop"][0], [73.4, 110.0, 155.6], 700), -24)
    mus.add(SHOT["thing"][0] + 0.02, PS.sting(), -15)    # "But here's the thing."
    prog = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    t, k = SHOT["cables"][0], 0
    while t < SHOT["allsnap"][0] - 0.05:                  # the facts: light pizzicato
        ch = prog[(k // 8) % 4]
        mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.3, 1700), -25, ((k % 3) - 1) * 0.4)
        t += beat / 2; k += 1
    mus.add(SHOT["allsnap"][0] + 0.3, K.pad(SHOT["clamp"][1] - SHOT["allsnap"][0], [65.4, 98.0, 138.6], 600), -20)
    t = SHOT["stairs"][0] + 0.3
    for fq in (392.0, 0, 329.6, 0, 261.6, 293.7, 329.6, 0):
        if fq:
            mus.add(t, PS.pluck(fq, 0.25, 1600), -20, -0.2)
        t += beat / 2
    t = at("trip", 0.62)
    for fq in (523.3, 392.0, 329.6, 261.6):               # the tumble's comic descending tag
        mus.add(t, PS.pluck(fq, 0.25, 1600), -18, 0.2); t += beat / 3
    mus.add(at("trip", 0.88), PS.mallet(196.0, 1.4), -17)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-4) ** env
    L = vo * db(-1) + (amb.L * db(-24) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-24) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
