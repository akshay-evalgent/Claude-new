"""Sound design for the parking-spot short, synthesised from scratch (no samples): a cold city morning
(wind, distant traffic), the scrape of a shovel and the whump of thrown snow, a hollow plastic knock for
the lawn chair, a knock for each thing you add (cone, table, couch) landing on the cut, the clatter of it
all dumped on the bank, snow blocks thumping into place, the gate's creak and slam, the hose at night,
glints of ice, time-lapse whooshes through the winter, dripping and cracking as it melts, birds in
spring, and the rustle of the ticket. The score is a comic march that gains a layer with every escalation
(pizzicato, kick, snare, brass), a fanfare for the fortress, a ticking time-lapse loop for the winter,
a slump as it melts, a dead stop on the hydrant, and a muted trombone on the last line.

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
from timeline import SHOT, SHOTS, END, FPS, f, s, w, e, word, MELT  # noqa: E402

_spec = importlib.util.spec_from_file_location("psound", os.path.join(HERE, "..", "pool", "sound.py"))
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
K = PS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, fade, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.fade, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(41)


# ----------------------------------------------------------------------------- timing (as in shots.py)
def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def T(fr):
    return (fr - 1) / FPS


def at(name, u):
    return T(F(name, u))


# ----------------------------------------------------------------------------- sounds
def scrape(dur=0.45):
    """A plastic shovel blade pushed along asphalt under snow."""
    n = sec(dur)
    x = filt(noise(dur)[:n], "bp", [900, 4200]) * (0.6 + 0.4 * np.abs(np.sin(np.linspace(0, 38, n))))
    return norm(x * adsr(n, 0.03, 0.1, 0.8, 0.12))


def whump(dur=0.35, bright=1.0):
    """Snow landing on snow: a soft low thump and a crunchy spray."""
    n = sec(dur)
    low = filt(brown(dur)[:n], "lp", 260) * expdecay(n, 0.07)
    crunch = filt(noise(dur)[:n], "bp", [1200, 5000]) * expdecay(n, 0.05) * 0.35 * bright
    return norm(low + crunch)


def knock(fq=420, dur=0.25, hollow=0.6, grit=0.3):
    """A hollow knock (plastic or wood): two resonances and a click."""
    n = sec(dur)
    x = sine(fq, dur) * expdecay(n, 0.04) + hollow * sine(fq * 2.3, dur) * expdecay(n, 0.025)
    x += grit * filt(noise(dur)[:n], "bp", [1500, 6000]) * expdecay(n, 0.008)
    return norm(x)


def fwump():
    """A heavy old couch dropped on asphalt: a deep thud and the cushions sighing."""
    n = sec(0.7)
    th = sine(62, 0.7, 45) * expdecay(n, 0.09) + filt(brown(0.7)[:n], "lp", 220) * expdecay(n, 0.12) * 0.8
    sigh = filt(noise(0.7)[:n], "bp", [400, 2200]) * adsr(n, 0.04, 0.2, 0.3, 0.3) * 0.25
    return norm(th + sigh)


def clatter(dur=0.9):
    """Things dumped in a heap: a burst of knocks of all sizes."""
    x = np.zeros(sec(dur) + sec(0.3))
    for i in range(14):
        t0 = rng.uniform(0, dur) ** 1.3
        k = knock(rng.uniform(180, 900), 0.2, rng.uniform(0.3, 0.8), 0.4) * rng.uniform(0.3, 1.0)
        j = sec(t0); x[j:j + len(k)] += k[: len(x) - j]
    x[:sec(0.5)] += whump(0.5)[:sec(0.5)] * 0.8
    return norm(x)


def thup():
    """A snow block set down on another."""
    n = sec(0.18)
    return norm(filt(brown(0.18)[:n], "lp", 400) * expdecay(n, 0.035) + filt(noise(0.18)[:n], "bp", [800, 3000]) * expdecay(n, 0.015) * 0.3)


def creak(dur=0.5):
    n = sec(dur)
    fq = np.linspace(380, 260, n) * (1 + 0.04 * np.sin(np.linspace(0, 90, n)))
    ph = 2 * np.pi * np.cumsum(fq) / SR
    x = signal.sawtooth(ph) * (0.6 + 0.4 * (np.sin(np.linspace(0, 160, n)) > 0.3))
    return norm(filt(x, "bp", [300, 2500]) * adsr(n, 0.05, 0.1, 0.7, 0.1))


def slam():
    n = sec(0.6)
    return norm(knock(140, 0.6, 0.8, 0.6) + filt(brown(0.6)[:n], "lp", 300) * expdecay(n, 0.08))


def spray_hiss(dur):
    n = sec(dur)
    x = filt(noise(dur)[:n], "bp", [1800, 9000]) * (0.8 + 0.2 * np.sin(np.linspace(0, dur * 22, n)))
    splat = filt(noise(dur)[:n], "bp", [300, 1500]) * 0.5 * (0.7 + 0.3 * np.sin(np.linspace(0, dur * 9, n)))
    return norm((x + splat) * adsr(n, 0.08, 0.1, 0.9, 0.15))


def shimmer(dur=1.2, f0=2400, f1=7000, density=26):
    """Ice glinting in the sun: sparse high glassy tings."""
    x = np.zeros(sec(dur) + sec(0.5))
    for i in range(int(dur * density)):
        fq = rng.uniform(f0, f1)
        nn = sec(0.4)
        b = (sine(fq, 0.4) + 0.4 * sine(fq * 2.76, 0.4)) * expdecay(nn, 0.06) * rng.uniform(0.3, 1)
        j = sec(rng.uniform(0, dur)); x[j:j + nn] += b[: len(x) - j]
    return norm(x)


def ice_crack(dur=0.5):
    n = sec(dur)
    x = np.zeros(n)
    idx = rng.integers(0, n // 3, 40); x[idx] = rng.uniform(-1, 1, 40)
    x = filt(x, "hp", 800) + filt(brown(dur)[:n], "lp", 200) * expdecay(n, 0.12) * 0.6
    return norm(x)


def drip():
    n = sec(0.2)
    fq = rng.uniform(900, 1700)
    return norm(sine(fq, 0.2, fq * 1.8) * expdecay(n, 0.03))


def trickle(dur):
    n = sec(dur)
    x = filt(noise(dur)[:n], "bp", [500, 2600]) * (0.6 + 0.4 * np.abs(np.sin(np.linspace(0, dur * 30, n)) ** 3))
    return norm(x)


def rustle(dur=0.5):
    n = sec(dur)
    x = filt(noise(dur)[:n], "bp", [1500, 8000]) * (np.abs(np.sin(np.linspace(0, 25, n))) ** 4)
    return norm(x * adsr(n, 0.02, 0.1, 0.7, 0.1))


def traffic(dur):
    return norm(filt(brown(dur), "lp", 180) * 0.7 + filt(pink(dur), "bp", [200, 900]) * 0.3)


def brass(fq, dur, bright=2200, vib=0.0):
    """A synth brass note (detuned saws, filter swell)."""
    n = sec(dur)
    t = np.arange(n) / SR
    v = 1 + vib * 0.012 * np.sin(2 * np.pi * 5.5 * t)
    x = sum(signal.sawtooth(2 * np.pi * np.cumsum(fq * d * v) / SR) for d in (0.996, 1.0, 1.004)) / 3
    env = adsr(n, 0.04, 0.12, 0.75, min(0.15, dur * 0.3))
    x = filt(x, "lp", bright) * env
    return norm(x)


def trombone(fq, dur, slide=0.0, wobble=0.0):
    """A muted trombone: buzzy, nasal, optionally sliding down and wobbling."""
    n = sec(dur)
    t = np.arange(n) / SR
    fqs = fq * (1 - slide * (t / dur)) * (1 + wobble * 0.03 * np.sin(2 * np.pi * 6 * t) * (t / dur))
    x = signal.sawtooth(2 * np.pi * np.cumsum(fqs) / SR)
    x = filt(x, "bp", [250, 1400]) + 0.3 * filt(x, "bp", [1800, 2600])
    return norm(x * adsr(n, 0.05, 0.1, 0.8, 0.15))


def snare():
    n = sec(0.22)
    return norm(filt(noise(0.22)[:n], "bp", [1800, 7000]) * expdecay(n, 0.05) + sine(190, 0.22) * expdecay(n, 0.03) * 0.6)


def tick():
    n = sec(0.04)
    return norm(filt(noise(0.04)[:n], "bp", [3000, 9000]) * expdecay(n, 0.005))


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
    t_spray, t_fort = at("spray", 0.0), at("fortress", 0.0)
    t_win, t_melt, t_hyd = at("winter", 0.0), at("melt", 0.0), at("hydrant", 0.0)
    t_never = at("never", 0.0)

    # ------------------------------------------------------------------ ambience
    wd = filt(pink(D), "bp", [150, 1200])[:N]
    tr = traffic(D)[:N]
    g = np.ones(N)
    g[sec(t_spray):sec(t_fort)] = 0.5                  # the quiet night
    g = filt(g, "lp", 4)
    amb.L[:N] += wd * g + tr * 0.5 * g; amb.R[:N] += np.roll(wd, 900) * g + np.roll(tr, 400) * 0.5 * g
    # spring: birds and running water
    for k in range(14):
        tb = t_melt + 0.8 + k * 0.62 + rng.uniform(-0.1, 0.1)
        if tb < D - 0.3:
            sfx.add(tb, K.bird(), -26 - rng.uniform(0, 6), rng.uniform(-0.7, 0.7))

    # ------------------------------------------------------------------ dig: scrape, scrape, whump
    for u in (0.0, 0.42, 0.82):
        sfx.add(at("dig", u), scrape(0.4), -15, -0.1)
    sfx.add(at("dig", 0.3), whump(0.4), -14, -0.3)
    sfx.add(at("dig", 0.68), whump(0.4, 0.6), -15, -0.2)
    # chair: a hollow plastic knock as it's set down
    sfx.add(at("chair", 0.28), knock(520, 0.25, 0.7, 0.3), -12)
    # moved: thrown on the bank (a whump and a plastic rattle), then a smug car-lock chirp
    sfx.add(at("moved", 0.58), whump(0.4), -14, -0.3)
    sfx.add(at("moved", 0.6), knock(600, 0.2, 0.5, 0.4), -16, -0.3)
    # the cone, the table, the couch: one knock each, landing on the cut
    sfx.add(at("cone", 0.0), knock(700, 0.25, 0.8, 0.2), -10, 0.2)
    sfx.add(at("table", 0.0), knock(300, 0.3, 0.5, 0.5), -9, 0.1)
    sfx.add(at("couch", 0.0), fwump(), -8)
    # pile: all of it dumped
    sfx.add(at("pile", 0.0) - 0.05, clatter(0.8), -11, 0.2)
    # wall: blocks set down faster and faster (time-lapse)
    a, b = at("wall", 0.02), at("wall", 0.93)
    t = a; k = 0
    while t < b:
        sfx.add(t, thup(), -15 - rng.uniform(0, 4), rng.uniform(-0.5, 0.5))
        t += max(0.06, 0.22 * (1 - (t - a) / (b - a)) + 0.05); k += 1
    # gate: creak, slam
    sfx.add(at("gate", 0.0), creak(0.45), -16)
    sfx.add(at("gate", 0.75), slam(), -9)
    # tower: blocks stacking in a rush, a rising sweep
    a, b = at("tower", 0.0), at("tower", 0.85)
    t = a
    while t < b:
        sfx.add(t, thup(), -18, rng.uniform(-0.3, 0.6)); t += 0.07
    sfx.add(a, K.whoosh(b - a + 0.1, 200, 2400, 2400), -20)
    # spray: the hose at night
    sfx.add(t_spray + 0.05, spray_hiss(t_fort - t_spray - 0.1), -15, 0.2)
    # fortress: ice glinting in the morning sun, the flag
    sfx.add(t_fort, shimmer(t_win - t_fort, 2600, 7600, 22), -18)
    sfx.add(t_fort + 0.05, ice_crack(0.4), -22, -0.3)
    # winter: time-lapse whooshes (days and nights), cars swishing by
    wa, wb = t_win, t_melt
    for k in range(3):
        sfx.add(wa + (wb - wa) * k / 3, K.whoosh(0.55, 300, 2600, 500), -20, (k % 2 - 0.5) * 0.6)
    for k in range(6):
        sfx.add(wa + 0.2 + k * 0.38, K.whoosh(0.35, 150, 900, 200), -26, rng.uniform(-0.8, 0.8))
    # melt: drips everywhere, a trickle, ice cracking and slumping
    for k in range(40):
        sfx.add(t_melt + rng.uniform(0.2, t_never - t_melt), drip(), -24 - rng.uniform(0, 8), rng.uniform(-0.8, 0.8))
    sfx.add(t_melt + 0.3, trickle(t_never - t_melt), -24)
    for u in (0.2, 0.45, 0.7):
        sfx.add(at("melt", u), ice_crack(0.5), -18, rng.uniform(-0.5, 0.5))
        sfx.add(at("melt", u) + 0.05, whump(0.5, 0.3), -20)
    # hydrant: the last chunk slides off it
    sfx.add(at("hydrant", 0.2), whump(0.45, 0.4), -14)
    sfx.add(at("hydrant", 0.22), drip(), -16)
    # never: the ticket
    sfx.add(at("never", 0.02), rustle(0.5), -14, 0.15)

    # ------------------------------------------------------------------ music
    beat = 0.5                                                      # 120 bpm
    prog = [[261.6, 329.6, 392.0], [349.2, 440.0, 523.3], [392.0, 493.9, 587.3], [261.6, 329.6, 392.0]]
    steps = [(at("chair", 0.0), "kick"), (at("cone", 0.0), "snare"), (at("wall", 0.0), "brass"), (t_spray, "night"),
             (t_fort, "fanfare"), (t_win, "loop"), (t_melt, "slump"), (t_hyd + 0.35, "stop")]

    def mode(t):
        m = "pluck"
        for t0, name in steps:
            if t >= t0:
                m = name
        return m
    t, k = 0.25, 0
    while t < t_hyd + 0.35:
        md = mode(t)
        ch = prog[(k // 8) % 4]
        if md in ("pluck", "kick", "snare", "brass"):
            g = {"pluck": -24, "kick": -22, "snare": -20, "brass": -19}[md]
            mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.3, 2400), g, ((k % 3) - 1) * 0.4)
            if md != "pluck" and k % 2 == 0:
                mus.add(t, PS.kick(), g - 3)
                mus.add(t, sine(ch[0] / 2, 0.4) * expdecay(sec(0.4), 0.15), g - 2)
            if md in ("snare", "brass") and k % 4 == 2:
                mus.add(t, snare(), g - 4)
            if md == "brass" and k % 8 in (0, 3, 6):
                mus.add(t, brass(ch[2], 0.22, 2600), g - 2, 0.2)
        elif md == "night":
            if k % 2 == 0:
                mus.add(t, PS.pluck(ch[k % 3] / 2, 0.5, 1200), -27, -0.2)
        elif md == "loop":
            mus.add(t, tick(), -24, 0.3)
            mus.add(t, PS.pluck(ch[k % 3] * 2, 0.2, 3000), -24, ((k % 3) - 1) * 0.5)
        elif md == "slump":
            u = (t - t_melt) / max(0.1, t_hyd + 0.35 - t_melt)
            mus.add(t, PS.pluck(ch[k % 3] * (1 - 0.25 * u), 0.4, 1800 - 900 * u), -23 - 4 * u, ((k % 3) - 1) * 0.3)
            if k % 2 == 0:
                mus.add(t, PS.kick(), -26 - 4 * u)
        t += beat / 2 if md not in ("loop",) else beat / 4
        k += 1
    # the fortress fanfare: a brass triad
    for i, (fq, ln) in enumerate(((392.0, 0.22), (523.3, 0.22), (659.3, 0.22), (784.0, 0.9))):
        mus.add(t_fort + 0.05 + i * 0.22, brass(fq, ln + 0.1, 3200), -15, 0.1)
        mus.add(t_fort + 0.05 + i * 0.22, brass(fq / 2, ln + 0.1, 1800), -19, -0.1)
    mus.add(t_fort + 0.05, PS.kick(), -13)
    mus.add(t_fort + 0.71, snare(), -15)
    # the hydrant: everything stops; one held note of suspense under "revealing a fire hydrant"
    hold_t0 = t_hyd + 0.4
    hold = sine(1046.5, t_never - hold_t0) * np.linspace(0.3, 1.0, sec(t_never - hold_t0))
    mus.add(hold_t0, filt(hold, "lp", 3000), -30)
    # "It was never a parking spot.": a muted trombone, wah-wah-wah-waaah
    tw = w(12, 0.98) + 0.1
    for i, (fq, ln, sl, wb_) in enumerate(((233.1, 0.36, 0.0, 0), (220.0, 0.36, 0.0, 0), (207.7, 0.36, 0.0, 0), (196.0, 1.3, 0.04, 1.0))):
        mus.add(tw + i * 0.38, trombone(fq, ln, sl, wb_), -15)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-3) ** env
    L = vo * db(-1) + (amb.L * db(-28) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-28) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
