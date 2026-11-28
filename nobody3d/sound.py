"""Sound design for "They Named Me Nobody", synthesised from scratch (no samples) with the shared
toolkits (../lightning/sound.py as K, ../pool/sound.py as PS), the same way as ../doghouse/sound.py:
the piazza (breeze, pigeons-ish birds, a crowd murmur), cheers and a laughing crowd, whooshes on the
whip-pans, the night square (low wind, torch crackle), the cellar (room tone, a drip), and a sly
pizzicato bed with a sting on "Nobody!", a held night pad and a comic tag on the last line.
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
rng = np.random.default_rng(23)


def at(name, u):
    a, b = f(SHOT[name][0]), f(SHOT[name][1]) - 1
    return (a + (b - a) * u - 1) / FPS


# ----------------------------------------------------------------------------- new sounds
def murmur(dur):
    """A square full of people talking: band-limited noise with syllable-rate wobble."""
    n = sec(dur); t = np.arange(n) / SR
    base = filt(noise(dur), "bp", [180, 900]) * (1 + 0.45 * np.sin(2 * np.pi * 3.3 * t + 2 * np.sin(2 * np.pi * 0.7 * t)))
    voices = filt(noise(dur), "bp", [700, 2400]) * (1 + 0.6 * np.sin(2 * np.pi * 6.1 * t + 3 * np.sin(2 * np.pi * 1.1 * t)))
    return norm(base + 0.5 * voices)


def cheer(dur):
    """A crowd roar that swells in, with whistles."""
    n = sec(dur); t = np.arange(n) / SR
    roar = filt(noise(dur), "bp", [250, 3500]) * (0.7 + 0.3 * np.abs(filt(noise(dur), "lp", 4)) * 8)
    w = np.zeros(n)
    for _ in range(int(dur * 2)):
        s0 = rng.uniform(0, max(0.01, dur - 0.6)); fq = rng.uniform(1800, 2600)
        wh = sine(fq, 0.5, fq * rng.uniform(1.1, 1.3)) * adsr(sec(0.5), 0.05, 0.3, 0.0)
        i = sec(s0); w[i:i + len(wh)] += wh[: n - i] * 0.25
    return norm(roar * adsr(n, 0.25, dur, 1.0) + w)


def laughter(dur):
    """Many people laughing: overlapping 'ha-ha-ha' bursts (pulsed formant noise)."""
    n = sec(dur); out = np.zeros(n)
    for _ in range(int(dur * 14)):
        s0 = rng.uniform(0, dur - 0.3); rate = rng.uniform(4.5, 6.5); k = rng.integers(3, 8)
        ln = k / rate; m = sec(ln); t = np.arange(m) / SR
        pulses = np.clip(np.sin(2 * np.pi * rate * t), 0, 1) ** 1.5 * np.linspace(1, 0.4, m)
        fq = rng.uniform(600, 1300)
        burst = filt(noise(ln), "bp", [fq * 0.6, fq * 1.6])[:m] * pulses
        i = sec(s0); out[i:i + m] += burst[: n - i] * rng.uniform(0.3, 1.0)
    return norm(out * adsr(n, 0.1, dur, 1.0))


def crackle(dur):
    return norm(K.clicks(dur, 30, [1500, 6000]) * 0.7 + filt(brown(dur), "lp", 200) * 0.4)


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

    birds = np.zeros(N)
    t = 0.1
    while t < D - 0.5:
        b = K.bird(); i = sec(t); birds[i:i + len(b)] += b[: N - i] * rng.uniform(0.2, 0.6); t += rng.uniform(0.5, 1.4)
    day = norm(PS.wind(D)[:N] * 0.4 + birds * 0.5 + murmur(D)[:N] * 0.9)
    night = norm(filt(PS.wind(D)[:N], "lp", 500) * 0.8 + crackle(D)[:N] * 0.3)
    dusk = norm(PS.wind(D)[:N] * 0.6 + birds * 0.2)
    cellar = norm(PS.room_tone(D)[:N] * 0.8)
    beds = {"day": day, "dusk": dusk, "night": night, "vault": cellar}
    for name, t0, t1, v in SHOTS:
        i0, i1 = sec(t0), min(N, sec(t1))
        g = 1.0 if v != "day" or name not in ("turn", "nobody") else 0.35     # the square goes quiet for his turn
        seg = fade(beds[v][i0:i1], 0.015, 0.015) * g
        amb.L[i0:i1] += seg; amb.R[i0:i1] += seg

    # the crowd reacts
    sfx.add(at("shout", 0.18), cheer(SHOT["clever"][1] - at("shout", 0.18) + 0.4), -14)
    sfx.add(SHOT["loved"][0] - 0.05, laughter(SHOT["mayor"][1] - SHOT["loved"][0] + 0.6), -12)
    sfx.add(at("answer", 0.45), filt(murmur(1.6), "lp", 1200) * adsr(sec(1.6), 0.2, 1.4, 0.0), -16)
    # whip-pans / whip-zooms
    for name in ("yell", "nobody", "nobody2"):
        sfx.add(SHOT[name][0] - 0.12, K.whoosh(0.45, 300, 2600, 500), -12)
    # the vault: a drip, the creak of the open lid, a coin settling
    sfx.add(at("gold", 0.15), K.drip(), -22)
    sfx.add(at("gold", 0.55), K.drip(), -24)
    sfx.add(at("gold", 0.3), K.creak(1.0), -24)
    sfx.add(at("best", 0.25), PS.ice_clink(), -20, -0.3)
    # footsteps out of the vault
    for u in np.arange(0.05, 0.75, 0.13):
        sfx.add(at("best", u), PS.thud(), -22)

    # music: sly pizzicato groove, a sting on "Nobody!", a held pad at night, a comic tag at the end
    beat = 60 / 100
    prog = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7], [164.8, 207.7, 246.9]]

    def groove(t0, t1, g):
        t, k = t0, 0
        while t < t1 - 0.05:
            ch = prog[(k // 8) % 4]
            mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.32, 1700), g, ((k % 3) - 1) * 0.4)
            if k % 2 == 0:
                mus.add(t, PS.kick(), g - 6)
            t += beat / 2; k += 1
    groove(0.2, SHOT["nobody"][0] - 0.1, -25)
    mus.add(SHOT["nobody"][0] - 0.02, PS.sting(), -14)
    groove(SHOT["loved"][0], SHOT["years"][0] - 0.1, -24)
    mus.add(SHOT["years"][0], K.pad(SHOT["years"][1] - SHOT["years"][0] + 0.3, [110.0, 130.8, 164.8], 700), -22)
    mus.add(SHOT["gold"][0], K.pad(SHOT["nobody2"][1] - SHOT["gold"][0], [55.0, 82.4, 110.0, 155.6], 650), -19)
    mus.add(SHOT["nobody2"][0] - 0.02, PS.sting(), -16)
    t = SHOT["best"][0] + 0.3
    for fq in (392.0, 0, 329.6, 0, 261.6, 293.7, 329.6, 0, 392.0, 0, 523.3):
        if fq:
            mus.add(t, PS.pluck(fq, 0.25, 1600), -19, -0.2)
        t += beat / 2
    mus.add(min(t + 0.1, END - 0.6), PS.mallet(196.0, 1.2), -17)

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
