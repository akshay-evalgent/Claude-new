"""Sound design for "How A Man Can Train His Body To Run Like A Cheetah", synthesised from scratch (no
samples) with the shared toolkits (../lightning/sound.py as K, ../pool/sound.py as PS), like
../rootcellar: a savanna (breeze, birds, cicadas), an empty stadium (wind in the stands, a far murmur),
the hillside and the plains at dusk (crickets). Footsteps land on the runner's actual foot plants
(recomputed here from the same run-cycle rates and phases as shots_ch.py), the cheetah's four
footfalls per stride drum under it, plus whooshes as things blow past, spring boings on the bounds, a
slow-motion impact on the foot strike, ticks as the speed counts up, the cheetah panting, pops for the
callouts and a driving beat that drops away for "only for about thirty seconds". Mixed under the
narration with ducking.

usage: python3 sound.py   (needs numpy, scipy, soundfile; reads $QS_SCRATCH/vo.wav)
writes $QS_SCRATCH/mix.wav (48 kHz stereo)
"""
import importlib.util, math, os, sys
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


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# the runner's cycle per shot, as in shots_ch.perform: (rate(t) cycles/s, c0, slow)
RUN = {"you": (lambda t: 2.0, 0.1, 1.0), "hill": (lambda t: 1.8, 0.3, 1.0), "fibres": (lambda t: 2.0, 0.6, 1.0),
       "bound": (lambda t: 1.1, 0.3, 1.0), "arms": (lambda t: 2.0, 0.2, 1.0), "land": (lambda t: 2.0, 0.1, 1.0),
       "contact": (lambda t: 2.0, 0.36, 0.15), "stride": (lambda t: 1.2, 0.42, 1.0), "record": (lambda t: 2.0, 0.0, 1.0),
       "twice": (lambda t: 2.0, 0.5, 1.0), "hours": (lambda t: 1.4, 0.2, 1.0),
       "chase": (lambda t: 2.0 + (1.4 - 2.0) * ease((t - 2.4) / 1.2), 0.0, 1.0)}


def foot_times(name):
    """Times (s, film clock) at which a foot lands: the cycle phase crosses a half-integer."""
    rate, c, slow = RUN[name]
    a, b = f(SHOT[name][0]), f(SHOT[name][1]) - 1
    out = []
    for fr in range(a, b + 1):
        t = (fr - a) / FPS
        nc = c + rate(t * slow) * slow / FPS
        if math.floor(nc * 2) != math.floor(c * 2):
            out.append((fr - 1) / FPS + 1 / FPS)
        c = nc
    return out


def gallop_rate(name):
    """Cheetah stride rate (strides/s) over the shot, as in shots_ch."""
    if name in ("cheetah", "cat"):
        return lambda t: 2.6
    if name == "twice":
        return lambda t: 2.0
    if name == "thirty":
        return lambda t: 2.6 if t < 1.1 else (2.6 * (1 - ease((t - 1.1) / 0.9)) + 1.2 * ease((t - 1.1) / 0.9) if t < 2.6 else 0.0)
    return lambda t: 2.0 if t < 1.9 else (2.0 * (1 - ease((t - 1.9) / 0.9)) + 1.2 * ease((t - 1.9) / 0.9) if t < 3.4 else 0.0)


def paw_times(name):
    """Four footfalls per stride: hind pair, then fore pair (offsets as in cat.gallop)."""
    rate = gallop_rate(name)
    a, b = f(SHOT[name][0]), f(SHOT[name][1]) - 1
    ph, out = 0.0, []
    for fr in range(a, b + 1):
        t = (fr - a) / FPS
        nph = ph + rate(t) / FPS
        for off in (0.05, 0.14, 0.58, 0.67):
            if math.floor(nph - off) != math.floor(ph - off):
                out.append((fr - 1) / FPS)
        ph = nph
    return out


# ----------------------------------------------------------------------------- sounds
def step_track():
    """A spike on a rubber track: a short bright slap with a soft low knock."""
    n = sec(0.12)
    return norm(filt(noise(0.12), "bp", [1200, 7000]) * expdecay(n, 0.012, 0.0005) +
                sine(rng.uniform(90, 120), 0.12) * expdecay(n, 0.025) * 0.6)


def step_dirt():
    n = sec(0.16)
    return norm(filt(noise(0.16), "bp", [500, 4000]) * expdecay(n, 0.03, 0.001) * (0.6 + 0.4 * rng.random(n)) +
                sine(rng.uniform(70, 90), 0.16) * expdecay(n, 0.04) * 0.7)


def paw():
    n = sec(0.2)
    return norm(filt(brown(0.2), "lp", 220) * expdecay(n, 0.04, 0.002) + filt(noise(0.2), "bp", [600, 3000]) * expdecay(n, 0.02) * 0.4)


def boing():
    n = sec(0.45); t = np.arange(n) / SR
    fq = 220 + 380 * (1 - np.exp(-t * 18)) + 25 * np.sin(2 * np.pi * 14 * t)
    return norm(np.sin(2 * np.pi * np.cumsum(fq) / SR) * expdecay(n, 0.12, 0.002))


def impact():
    """Slow-motion foot strike: a deep boom with a gritty tail."""
    n = sec(1.4)
    return norm(sine(62, 1.4, 34) * expdecay(n, 0.35, 0.003) + filt(noise(1.4), "lp", 900) * expdecay(n, 0.12) * 0.35)


def tick():
    n = sec(0.05)
    return norm(sine(2400, 0.05) * expdecay(n, 0.008, 0.0005))


def ding():
    a, b = PS.mallet(1318.5, 0.9), PS.mallet(1975.5, 0.9)
    return norm(a + b[:len(a)] * 0.5)


def pop():
    n = sec(0.1)
    return norm(sine(rng.uniform(600, 900), 0.1, 1600) * expdecay(n, 0.02, 0.001))


def breath(dur, rate, band=(500, 2200)):
    """Hard breathing / panting: band-passed noise puffs at `rate` per second."""
    n = sec(dur); t = np.arange(n) / SR
    env = np.maximum(0.0, np.sin(2 * np.pi * rate * t)) ** 2
    return norm(filt(noise(dur), "bp", list(band)) * env)


def cicadas(dur):
    n = sec(dur); t = np.arange(n) / SR
    am = 0.5 + 0.5 * np.sin(2 * np.pi * 38 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t))
    return norm(filt(noise(dur), "bp", [4200, 6500]) * am)


def crickets(dur):
    x = np.zeros(sec(dur))
    t = 0.05
    while t < dur - 0.2:
        for k in range(3):
            c = sine(4600 + rng.uniform(-80, 80), 0.025) * adsr(sec(0.025), 0.003, 0.02, 0.0)
            i = sec(t + k * 0.045); x[i:i + len(c)] += c[: len(x) - i]
        t += rng.uniform(0.35, 0.7)
    return norm(x)


def stadium(dur):
    """An empty stadium: wind through the stands and a faint, far murmur."""
    n = sec(dur); t = np.arange(n) / SR
    murmur = filt(pink(dur), "bp", [250, 900]) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t))
    return norm(PS.wind(dur)[:n] * 0.6 + murmur * 0.25)


def birds(dur, gain=0.25):
    x = np.zeros(sec(dur)); t = 0.2
    while t < dur - 0.4:
        bd = K.bird(); i = sec(t)
        x[i:i + len(bd)] += bd[: len(x) - i] * rng.uniform(0.15, 0.35) * gain * 4
        t += rng.uniform(0.4, 1.4)
    return x


def snare():
    n = sec(0.2)
    return norm(filt(noise(0.2), "bp", [1500, 8000]) * expdecay(n, 0.05, 0.001) + sine(190, 0.2) * expdecay(n, 0.04) * 0.5)


def hat():
    n = sec(0.05)
    return norm(filt(noise(0.05), "hp", 7000) * expdecay(n, 0.012, 0.0005))


def bass(fq, dur):
    n = sec(dur)
    x = sine(fq, dur) + 0.5 * sine(fq * 2, dur) + 0.25 * sine(fq * 3, dur)
    return norm(filt(x, "lp", 700) * adsr(n, 0.005, dur * 0.6, 0.3, dur * 0.3))


# ----------------------------------------------------------------------------- mix
def build():
    vo, vsr = sf.read(os.path.join(SCRATCH, "vo.wav"))
    if vo.ndim > 1:
        vo = vo.mean(1)
    if vsr != SR:
        vo = signal.resample_poly(vo, SR, vsr)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    amb, sfx, mus = Track(), Track(), Track()
    D = END + 0.3

    beds = {
        "sav": norm(PS.wind(D)[:N] * 0.6 + birds(D)[:N] + cicadas(D)[:N] * 0.25),
        "track": stadium(D)[:N],
        "hill": norm(PS.wind(D)[:N] * 1.0 + birds(D, 0.15)[:N]),
        "dusk": norm(PS.wind(D)[:N] * 0.5 + crickets(D)[:N] * 0.35),
    }
    for name, t0, t1, v in SHOTS:
        i0, i1 = sec(t0), min(N, sec(t1))
        seg = beds[v][i0:i1] * (0.35 if name == "contact" else 1.0)      # slow motion: the world goes quiet
        seg = fade(seg, 0.015, 0.015)
        amb.L[i0:i1] += seg; amb.R[i0:i1] += seg

    # runner footsteps (louder for close shots)
    near = {"fibres": -10, "contact": -9, "arms": -12, "you": -13, "land": -14}
    for name in RUN:
        if name == "contact":
            continue
        surf = step_dirt if SHOT[name][2] in ("hill", "dusk") else step_track
        g = near.get(name, -16)
        if name == "chase":
            g = -22
        for k, t in enumerate(foot_times(name)):
            sfx.add(t, surf(), g + rng.uniform(-1.5, 1.5), 0.25 if k % 2 else -0.25)
    # slow-motion strikes
    for t in foot_times("contact"):
        sfx.add(t - 0.05, impact(), -8)
    sfx.add(SHOT["contact"][0], K.whoosh(1.2, 1800, 300, 120), -16)       # time drops into slow motion
    # cheetah gallop
    for name in ("cheetah", "cat", "twice", "thirty", "chase"):
        t0 = SHOT[name][0]
        g = {"cheetah": -11, "cat": -10, "twice": -14, "thirty": -12, "chase": -15}[name]
        for t in paw_times(name):
            sfx.add(t0 + t, paw(), g + rng.uniform(-2, 1), rng.uniform(-0.3, 0.3))
    sfx.add(at("cheetah", 0.05), K.whoosh(0.7, 400, 2600, 600), -12, -0.5)
    sfx.add(at("cat", 0.05), K.whoosh(0.6, 400, 2200, 500), -15, 0.4)
    sfx.add(at("twice", 0.45), K.whoosh(0.8, 300, 2800, 500), -10, 0.6)
    sfx.add(at("chase", 0.02), K.whoosh(0.7, 300, 2000, 400), -16, -0.3)
    # bound: a boing on every landing
    for t in foot_times("bound"):
        sfx.add(t, boing(), -19, 0.5)
    # glows switching on
    for name, u in (("fibres", 0.1), ("cat", 0.1), ("arms", 0.08), ("arms", 0.58)):
        sfx.add(at(name, u), K.whoosh(0.5, 200, 1200, 2400), -20)
    # callout pops (as in shots_ch)
    for name, u in (("cheetah", 0.3), ("hill", 0.4), ("fibres", 0.5), ("land", 0.12), ("land", 0.58), ("rest", 0.08),
                    ("rest", 0.6), ("stride", 0.5), ("twice", 0.45), ("thirty", 0.25), ("hours", 0.35), ("chase", 0.66)):
        sfx.add(at(name, u), pop(), -15)
    # the readout counts up
    for u in (0.15, 0.27, 0.39, 0.51):
        sfx.add(at("record", u), tick(), -14)
    sfx.add(at("record", 0.6), ding(), -14)
    # brakes: a scuff on each overstride landing
    for t in foot_times("land"):
        if t < at("land", 0.44):
            sfx.add(t, filt(noise(0.25), "bp", [300, 1800]) * expdecay(sec(0.25), 0.08), -20)
    # breathing on the bench, panting cheetah
    a, b = SHOT["rest"][0], SHOT["rest"][1]
    sfx.add(a, fade(breath(b - a, 0.45), 0.2, 0.4), -20)
    for name, t_lie in (("thirty", 2.2), ("chase", 3.0)):
        a, b = SHOT[name][0] + t_lie, SHOT[name][1]
        if name == "chase":
            b = END
        sfx.add(a, fade(breath(b - a, 2.6, (700, 3000)), 0.1, 0.3), -17)

    # music: a driving beat; it thins out for "only thirty seconds", a pulse under the chase, a tag
    bpm = 126
    beat = 60 / bpm
    prog = [110.0, 87.3, 130.8, 98.0]          # A, F, C, G
    t, k = 0.0, 0
    drop0, drop1 = SHOT["thirty"][0], SHOT["hours"][0]
    while t < END - 0.3:
        bar = (k // 8) % 4
        in_drop = drop0 <= t < drop1
        in_chase = t >= SHOT["chase"][0]
        if k % 2 == 0 and not in_drop:
            mus.add(t, PS.kick(), -20 if not in_chase else -22)
        if k % 4 == 2 and not in_drop and not in_chase:
            mus.add(t, snare(), -27, 0.1)
        if not in_drop:
            mus.add(t, hat(), -34, 0.35 if k % 2 else -0.35)
        if k % 2 == 0 and not in_drop:
            mus.add(t, bass(prog[bar] * (2 if k % 8 == 6 else 1), beat * 0.9), -24)
        t += beat / 2; k += 1
    mus.add(drop0, K.pad(drop1 - drop0 + 0.3, [220.0, 261.6, 329.6], 800), -24)
    mus.add(SHOT["chase"][0], K.pad(END - SHOT["chase"][0], [110.0, 164.8, 220.0, 261.6], 700), -26)
    t = at("chase", 0.82)
    for fq in (659.3, 783.99, 987.8):
        mus.add(t, PS.pluck(fq, 0.3, 2200), -19, 0.2)
        t += beat / 2
    mus.add(min(t, END - 0.8), PS.mallet(220.0, 1.4), -16)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-3) ** env
    L = vo * db(-1) + (amb.L * db(-25) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-25) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
