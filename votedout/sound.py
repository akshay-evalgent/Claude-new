"""Sound design for "They Voted Me Out", synthesised from scratch (no samples) with the shared toolkits
(../lightning/sound.py as K, ../pool/sound.py as PS) and ../nobody3d/sound.py's crowd sounds, the same
way as ../doghouse/sound.py: the square's murmur, a rustle of hands going up, the whistler's tune,
the evening path, crickets at night, birds at sunrise, the other town's cheer and laughter, and a
music bed (a sly pizzicato that drops out for "every single hand went up", a lonely pad for the walk,
a warm waltz for the party). Mixed under the narration with ducking.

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
_spec2 = importlib.util.spec_from_file_location("nsound", os.path.join(HERE, "..", "nobody3d", "sound.py"))
NS = importlib.util.module_from_spec(_spec2); _spec2.loader.exec_module(NS)
K = PS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, fade, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.fade, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(41)


def at(name, u):
    a, b = f(SHOT[name][0]), f(SHOT[name][1]) - 1
    return (a + (b - a) * u - 1) / FPS


def whistle_tune(dur):
    """A jaunty, slightly off-key whistled tune: a sine with vibrato and breath."""
    notes = [784, 880, 988, 784, 0, 659, 784, 880, 0, 988, 1047, 988, 880, 784, 0, 659, 698, 784]
    out = np.zeros(sec(dur)); t0 = 0.0; step = 0.17
    for k, fq in enumerate(notes * 3):
        if t0 > dur - 0.2:
            break
        if fq:
            n = sec(step * 0.95); t = np.arange(n) / SR
            tone = np.sin(2 * np.pi * (fq * 1.012) * t + 0.6 * np.sin(2 * np.pi * 5.5 * t)) * adsr(n, 0.02, step * 0.7, 0.8, 0.04)
            breath = filt(noise(step * 0.95), "bp", [fq * 0.9, fq * 1.2])[:n] * 0.08
            i = sec(t0); out[i:i + n] += (tone + breath)[: len(out) - i]
        t0 += step
    return norm(out)


def rustle(dur):
    n = sec(dur)
    return norm(filt(noise(dur), "bp", [800, 5000]) * (0.5 + 0.5 * np.abs(filt(noise(dur), "lp", 12)) * 8) * adsr(n, 0.15, dur, 0.0))


def crickets(dur):
    n = sec(dur); t = np.arange(n) / SR
    out = np.zeros(n)
    for fq, rate, ph in ((4300, 3.1, 0.0), (4700, 2.6, 1.3), (5100, 3.7, 2.1)):
        gate = (np.sin(2 * np.pi * rate * t + ph) > 0.6) * (np.sin(2 * np.pi * 30 * t) > 0)
        out += np.sin(2 * np.pi * fq * t) * gate
    return norm(filt(out, "bp", [3500, 6000]))


def build():
    vo, vsr = sf.read(os.path.join(SCRATCH, "vo.wav"))
    if vo.ndim > 1:
        vo = vo.mean(1)
    if vsr != SR:
        vo = signal.resample_poly(vo, SR, vsr)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    amb, sfx, mus = Track(), Track(), Track()
    D = END + 0.3

    birds = np.zeros(N)
    t = 0.1
    while t < D - 0.5:
        b = K.bird(); i = sec(t); birds[i:i + len(b)] += b[: N - i] * rng.uniform(0.2, 0.7); t += rng.uniform(0.3, 1.0)
    home = norm(PS.wind(D)[:N] * 0.3 + NS.murmur(D)[:N] * 0.9 + birds * 0.2)
    road = norm(PS.wind(D)[:N] * 0.8 + birds * 0.25)
    night = norm(filt(PS.wind(D)[:N], "lp", 400) * 0.5 + crickets(D)[:N] * 0.5)
    hill = norm(PS.wind(D)[:N] * 0.5 + birds * 0.9)
    town = norm(NS.murmur(D)[:N] * 0.7 + birds * 0.3)
    beds = {"home": home, "road": road, "night": night, "hill": hill, "town": town}
    for name, t0, t1, v in SHOTS:
        i0, i1 = sec(t0), min(N, sec(t1))
        g = 0.4 if name in ("myname", "hands", "mother") else 1.0         # the square goes quiet for his name
        seg = fade(beds[v][i0:i1], 0.015, 0.015) * g
        amb.L[i0:i1] += seg; amb.R[i0:i1] += seg

    # hands going up (cloth), the burnt loaf's hiss, the whistling
    sfx.add(at("raise", 0.35), rustle(1.4), -16)
    sfx.add(at("hands", 0.2), rustle(1.6), -12)
    sfx.add(at("mother", 0.25), rustle(0.6), -18, 0.3)
    sfx.add(at("baker", 0.0), filt(noise(2.0), "hp", 3000) * adsr(sec(2.0), 0.1, 1.5, 0.0), -30)
    sfx.add(SHOT["whistler"][0] + 0.1, whistle_tune(SHOT["whistler"][1] - SHOT["whistler"][0] - 0.2), -15)
    # the bag, footsteps on the path and the hill
    sfx.add(at("gate", 0.02), PS.thud(), -20)
    for name, step in (("gate", 0.52), ("night", 0.55), ("morning", 0.6)):
        a, b, _ = SHOT[name]
        tt = a + 0.1
        stop = a + (b - a) * (0.55 if name == "morning" else 1.0)
        while tt < stop - 0.1:
            sfx.add(tt, PS.crunch(), -24, 0.1); tt += step
    # the other town: cheers and laughter
    sfx.add(at("reunion", 0.15), NS.cheer(SHOT["reunion"][1] - at("reunion", 0.15) + 0.2), -20)
    sfx.add(SHOT["everyone"][0], NS.cheer(SHOT["mom"][0] - SHOT["everyone"][0] + 0.3), -15)
    sfx.add(SHOT["party"][0], NS.laughter(SHOT["party"][1] - SHOT["party"][0] + 0.4), -16)

    # music
    beat = 60 / 104
    prog = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7], [164.8, 207.7, 246.9]]

    def pizz(t0, t1, g):
        t, k = t0, 0
        while t < t1 - 0.05:
            ch = prog[(k // 8) % 4]
            mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.3, 1700), g, ((k % 3) - 1) * 0.4)
            if k % 2 == 0:
                mus.add(t, PS.kick(), g - 6)
            t += beat / 2; k += 1
    pizz(0.2, SHOT["myname"][0] + 0.4, -25)
    mus.add(SHOT["hands"][0], PS.sting(), -17)
    mus.add(SHOT["hands"][0] + 0.3, K.pad(SHOT["mother"][1] - SHOT["hands"][0], [110.0, 130.8, 164.8], 650), -21)
    mus.add(SHOT["gate"][0], K.pad(SHOT["morning"][0] - SHOT["gate"][0] + 0.4, [98.0, 146.8, 196.0, 233.1], 700), -22)
    mus.add(SHOT["morning"][0] + 0.2, K.pad(SHOT["morning"][1] - SHOT["morning"][0], [130.8, 196.0, 261.6, 329.6], 1200), -20)
    # the party waltz: oom-pah-pah
    t, k = SHOT["reunion"][0] + 0.1, 0
    wbar = [[130.8, [261.6, 329.6, 392.0]], [98.0, [246.9, 293.7, 392.0]], [110.0, [261.6, 329.6, 440.0]], [98.0, [246.9, 293.7, 349.2]]]
    while t < END - 0.4:
        bass, ch = wbar[(k // 3) % 4]
        if k % 3 == 0:
            mus.add(t, PS.pluck(bass, 0.35, 900), -18)
        else:
            for j, fq in enumerate(ch):
                mus.add(t, PS.pluck(fq, 0.18, 2200), -27, (j - 1) * 0.3)
        t += beat * 0.55; k += 1
    mus.add(END - 0.5, PS.mallet(261.6, 1.2), -17)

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
