"""Sound design for the quake-house short, synthesised from scratch (no samples): a low rumble with everything
rattling and the TV's news anchor under it; the TV tipping over and smashing; the drill, ratchet straps
cinched round the shelf, the fridge and the plant; out on the hill, wind and distant traffic; a cartoon
"boing" as the house goes up on springs, a truck rumbling past with the house bouncing after it; the wrench
and a hiss for the shock absorbers, heavy clunks as the steel balls go in, a little fanfare for "base
isolation". Inside again, a whoosh for the whip pan, a sip of coffee, a creak... then the rolling roar down
the hill, the crash, and the rumble and rattle of the neighbours' living room, which runs straight back
into the start (the loop).

The score: a pizzicato pulse that adds a layer with each step (bolt, springs, shocks, bearings), a tiny
lounge tune while you sit there smug (it keeps playing inside the house as it rolls), a rising drone under
the roll, cut dead by the crash.

usage: python3 sound.py   (needs numpy, scipy, soundfile; reads $QS_SCRATCH/vo.wav, vo_timing.json)
writes $QS_SCRATCH/mix.wav (48 kHz stereo)
"""
import importlib.util, os, sys
import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline  # noqa: E402  (loaded first, so the shared toolkits below use this film's timing)
from timeline import SHOT, END, FPS, f  # noqa: E402

_spec = importlib.util.spec_from_file_location("tsound", os.path.join(HERE, "..", "tomato", "sound.py"))
TS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(TS)
PS, K = TS.PS, TS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(31)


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


def length(name, u0=0.0, u1=1.0):
    return at(name, u1) - at(name, u0) + 1 / FPS


def span(a_name, b_name):
    return at(a_name, 0.0), T(ends(b_name)[1] + 1)


def fit(x, n):
    x = np.asarray(x, dtype=float)
    return x[:n] if len(x) >= n else np.pad(x, (0, n - len(x)))


def put(x, t, y):
    i = sec(t)
    if i < len(x):
        x[i:i + len(y)] += y[: len(x) - i]


# ----------------------------------------------------------------------------- sound objects
def rumble(dur, fq=70.0):
    """The ground: a deep, uneven rumble."""
    n = sec(dur)
    t = np.arange(n) / SR
    x = fit(filt(brown(dur), "lp", fq), n) * (0.75 + 0.25 * np.sin(2 * np.pi * 2.3 * t) * np.sin(2 * np.pi * 0.7 * t + 1))
    x += fit(filt(brown(dur), "bp", [90, 300]), n) * 0.25
    return norm(x)


def rattle(dur, rate=38.0):
    """Things on shelves and frames on walls chattering."""
    x = np.zeros(sec(dur))
    t = 0.0
    while t < dur - 0.04:
        m = sec(0.03)
        band = rng.choice([[900, 3000], [1800, 6000], [3000, 9000]])
        put(x, t, filt(noise(0.03)[:m], "bp", band) * expdecay(m, 0.004) * rng.uniform(0.2, 1.0))
        t += 1 / rate * rng.uniform(0.4, 1.6)
    n = len(x)
    clink = sum(fit(sine(fq, dur), n) * (np.sin(2 * np.pi * 9 * np.arange(n) / SR + k) > 0.9) for k, fq in enumerate((2400, 3150, 4100)))
    return norm(x + filt(clink, "hp", 1500) * 0.15)


def anchor(dur):
    """The TV anchor: a murmur of syllables, band-limited, no words."""
    n = sec(dur)
    t = np.arange(n) / SR
    syl = (np.sin(2 * np.pi * 4.4 * t + 2.0 * np.sin(2 * np.pi * 0.6 * t)) > -0.2).astype(float)
    syl = filt(syl, "lp", 18)
    pitch = 165 * (1 + 0.08 * np.sin(2 * np.pi * 1.1 * t))
    voice = signal.sawtooth(2 * np.pi * np.cumsum(pitch) / SR) * syl
    return norm(filt(voice, "bp", [300, 2400]) + filt(noise(dur)[:n], "bp", [800, 3000]) * 0.05)


def glass_shatter(dur=0.8):
    x = np.zeros(sec(dur))
    for k in range(40):
        m = sec(0.06)
        put(x, rng.exponential(0.08), filt(noise(0.06)[:m], "bp", [3500, 12000]) * expdecay(m, 0.012) * rng.uniform(0.2, 1.0))
    for k in range(10):
        m = sec(0.2)
        put(x, rng.uniform(0.0, 0.4), sine(rng.uniform(3000, 7000), 0.2)[:m] * expdecay(m, 0.05) * 0.2)
    return norm(x)


def tv_crash():
    n = sec(1.2)
    out = np.zeros(n)
    put(out, 0.0, fit(TS.thud(0.6, 220), sec(0.6)) * 1.0)
    put(out, 0.0, TS.knock(180, 0.3, 0.9, 0.7) * 0.8)
    put(out, 0.02, glass_shatter(0.9) * 0.6)
    put(out, 0.0, filt(noise(0.12)[: sec(0.12)], "bp", [600, 3000]) * expdecay(sec(0.12), 0.03) * 0.6)
    return norm(out)


def drill(dur):
    """A cordless drill: motor whine that bogs down as the screw bites."""
    n = sec(dur)
    t = np.arange(n) / SR
    spd = 1.0 - 0.25 * (np.sin(2 * np.pi * 1.4 * t) > 0.3)
    fq = 210 * spd
    whine = signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR) * 0.5 + np.sin(2 * np.pi * np.cumsum(fq * 4) / SR) * 0.3
    grind = filt(noise(dur)[:n], "bp", [1200, 5000]) * (spd < 0.9) * 0.4
    return norm((filt(whine, "bp", [150, 4000]) + grind) * adsr(n, 0.05, 0.1, 1.0, 0.08))


def boing(dur=1.4, f0=110.0):
    """A cartoon spring: a twang whose pitch wobbles and dies away."""
    n = sec(dur)
    t = np.arange(n) / SR
    fq = f0 * (1 + 0.55 * np.exp(-t * 2.4) * np.sin(2 * np.pi * 6.5 * t)) * (1 + 0.6 * np.exp(-t * 9))
    ph = 2 * np.pi * np.cumsum(fq) / SR
    x = signal.sawtooth(ph) * 0.6 + np.sin(ph * 2) * 0.3 + np.sin(ph * 3.01) * 0.15
    x = filt(x, "lp", 2400) * expdecay(n, 0.45)
    return norm(x)


def truck_pass(dur):
    """A box truck rumbling past from right to left: engine with a doppler drop, tyre roar."""
    n = sec(dur)
    t = np.arange(n) / SR
    u = t / dur
    close = np.exp(-((u - 0.32) / 0.16) ** 2)
    fq = 52 * (1.08 - 0.16 * (1 / (1 + np.exp(-(u - 0.32) * 18))))
    eng = signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR) + 0.6 * signal.square(2 * np.pi * np.cumsum(fq * 0.5) / SR)
    eng = filt(eng, "lp", 600)
    roar = fit(filt(pink(dur), "bp", [200, 2500]), n)
    x = (eng * 0.8 + roar * 0.5) * (0.15 + close)
    pan = np.clip(1.0 - 2 * u / 0.64, -1, 1)
    return x / (np.abs(x).max() + 1e-9), pan


def creak_house(dur=0.8):
    return norm(fit(TS.creak(dur), sec(dur)) * 0.8 + fit(TS.groan(dur, 85, 70), sec(dur)) * 0.5)


def hiss(dur=0.5):
    n = sec(dur)
    return norm(filt(noise(dur)[:n], "bp", [2500, 9000]) * adsr(n, 0.01, 0.1, 0.5, 0.3))


def clunk(fq=340.0):
    """A steel ball dropping into its steel dish."""
    n = sec(1.0)
    ring = sum(fit(sine(fq * h, 1.0), n) * expdecay(n, 0.35 / h) * a for h, a in ((1.0, 1.0), (2.71, 0.5), (4.6, 0.3)))
    return norm(fit(TS.thud(0.3, 500), n) * 0.8 + ring * 0.35)


def fanfare():
    out = np.zeros(sec(1.2))
    put(out, 0.0, TS.brass(392.0, 0.12, 2600))
    put(out, 0.12, TS.brass(392.0, 0.12, 2600))
    put(out, 0.24, TS.brass(523.3, 0.85, 2600))
    put(out, 0.24, TS.brass(659.3, 0.85, 2400) * 0.7)
    put(out, 0.24, TS.brass(784.0, 0.85, 2200) * 0.5)
    return norm(out)


def roll_roar(dur, rise=True):
    """The house rolling down the hill on six steel balls: grinding rumble, building."""
    n = sec(dur)
    t = np.arange(n) / SR
    g = (t / dur) if rise else np.ones(n)
    grind = fit(filt(noise(dur), "bp", [150, 1400]), n) * (0.6 + 0.4 * np.sin(2 * np.pi * (6 + 10 * g) * t))
    low = fit(filt(brown(dur), "lp", 120), n)
    wind = fit(filt(pink(dur), "bp", [400, 3000]), n) * g
    return norm((grind * 0.6 + low + wind * 0.5) * (0.35 + 0.65 * g))


def big_crash():
    n = sec(2.4)
    out = np.zeros(n)
    put(out, 0.0, fit(TS.boom(2.0), sec(2.0)) * 1.0)
    put(out, 0.0, glass_shatter(1.0) * 0.5)
    for k in range(18):
        m = sec(0.08)
        put(out, rng.exponential(0.25), filt(noise(0.08)[:m], "bp", [300, 4000]) * expdecay(m, 0.02) * rng.uniform(0.3, 1.0))
    for k in range(6):
        put(out, 0.05 + rng.uniform(0, 0.4), TS.knock(rng.uniform(150, 400), 0.3, 0.9, 0.8) * rng.uniform(0.4, 0.9))
    return norm(out)


def bass(fq, dur):
    n = sec(dur)
    x = sine(fq, dur) + 0.3 * sine(fq * 2, dur)
    return norm(x * adsr(n, 0.01, 0.2, 0.6, 0.15))


def rhodes(fq, dur):
    n = sec(dur)
    x = sum(fit(sine(fq * h, dur), n) * a for h, a in ((1, 1.0), (2, 0.3), (3, 0.08)))
    trem = 1 + 0.12 * np.sin(2 * np.pi * 5.2 * np.arange(n) / SR)
    return norm(x * expdecay(n, 0.9) * trem * adsr(n, 0.005, 0.1, 1.0, 0.1))


def tick():
    n = sec(0.05)
    return norm(filt(noise(0.05)[:n], "bp", [2500, 8000]) * expdecay(n, 0.005))


# ----------------------------------------------------------------------------- the mix
def build():
    vo, vsr = sf.read(os.path.join(SCRATCH, "vo.wav"))
    if vo.ndim > 1:
        vo = vo.mean(1)
    if vsr != SR:
        vo = signal.resample_poly(vo, SR, vsr)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    amb, sfx, mus = Track(), Track(), Track()
    D = END + 0.05
    view = {n: v for n, (t0, t1, v) in SHOT.items()}
    seq = [(n, at(n, 0.0), T(ends(n)[1] + 1)) for n in SHOT]

    # ------------------------------------------------------------------ ambience, per shot
    for name, t0, t1 in seq:
        v = view[name]
        dur = t1 - t0 + 0.05
        if v in ("room", "room2", "ride"):
            amb.add(t0, PS.room_tone(dur), -34)
        if v == "street":
            amb.add(t0, PS.wind(dur), -36)
            amb.add(t0, filt(fit(pink(dur), sec(dur)), "bp", [80, 700]), -38)          # the city below
            if rng.random() < 0.6:
                amb.add(t0 + 0.2, K.bird(), -36, rng.uniform(-0.6, 0.6))
    # ------------------------------------------------------------------ the tiny quake (and the loop back into it)
    for name in ("quake", "just"):
        a = at(name, 0.0)
        L_ = length(name) + (0.1 if name == "quake" else 0.3)
        sfx.add(a, rumble(L_), -14)
        sfx.add(a, rattle(L_), -18)
        amb.add(a, anchor(L_), -28, -0.3)
    sfx.add(at("tv", 0.0), rumble(length("tv") * 0.5), -18)
    sfx.add(at("tv", 0.0), rattle(length("tv") * 0.4), -22)
    amb.add(at("tv", 0.0), anchor(length("tv", 0.0, 0.34)), -30, -0.3)
    sfx.add(at("tv", 0.12), TS.creak(0.4), -22)
    sfx.add(at("tv", 0.34), tv_crash(), -8)
    # ------------------------------------------------------------------ bolting everything down
    sfx.add(at("bolt", 0.05), drill(length("bolt", 0.05, 0.95)), -15, -0.2)
    sfx.add(at("shelves", 0.1), TS.ratchet(0.45, 16.0), -16, -0.3)
    sfx.add(at("fridge", 0.1), TS.ratchet(0.45, 18.0, 2900), -16, 0.3)
    sfx.add(at("plant", 0.08), TS.ratchet(0.5, 14.0, 3400), -16, -0.1)
    sfx.add(at("plant", 0.55), TS.click(), -20)
    # ------------------------------------------------------------------ outside: bolted to the ground, springs, truck
    sfx.add(at("ground", 0.0), rumble(length("ground"), 60.0), -20)
    sfx.add(at("ground", 0.3), creak_house(1.0), -24)
    sfx.add(at("springs", 0.12), boing(1.6, 95.0), -9)
    sfx.add(at("springs", 0.12), TS.thud(0.4, 200), -16)
    tp, pan = truck_pass(length("truck") + 0.4)              # panned right to left as it passes
    i, g = sec(at("truck", 0.0)), db(-12)
    l_, r_ = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    m = min(len(tp), len(sfx.L) - i)
    sfx.L[i:i + m] += (tp * l_ * g * 1.414)[:m]; sfx.R[i:i + m] += (tp * r_ * g * 1.414)[:m]
    sfx.add(at("truck", 0.38), boing(1.8, 82.0), -11)
    sfx.add(at("truck", 0.45), creak_house(0.9), -22, 0.2)
    # ------------------------------------------------------------------ shocks, bearings, the engineer
    for u in (0.05, 0.3, 0.55):
        sfx.add(at("shocks", u), TS.ratchet(0.22, 20.0, 2400), -18, 0.3)
    sfx.add(at("shocks", 0.78), hiss(0.5), -20, 0.3)
    for k, u in enumerate((0.05, 0.3, 0.55)):
        sfx.add(at("bearings", u), clunk(300 + 40 * k), -13, -0.3 + 0.3 * k)
    sfx.add(at("engineer", 0.22), fanfare(), -13)
    # ------------------------------------------------------------------ the even tinier quake; you, smug
    sfx.add(at("next", 0.4), K.whoosh(0.35, 400, 3000, 1200), -18)
    amb.add(at("next", 0.0), anchor(length("next", 0.0, 0.5)), -30, -0.2)
    sfx.add(at("next", 0.0), rumble(length("next"), 50.0), -30)
    sfx.add(at("still", 0.3), TS.sip(), -18)
    sfx.add(at("still", 0.62), creak_house(0.9), -20, -0.3)
    # ------------------------------------------------------------------ except the house: off it goes
    sfx.add(at("except", 0.05), clunk(220), -12)
    sfx.add(at("except", 0.25), TS.thud(0.5, 180), -12)
    sfx.add(at("except", 0.0), roll_roar(length("except") + 0.1), -16)
    sfx.add(at("roll", 0.0), roll_roar(length("roll") + 0.05, True), -9)
    sfx.add(at("roll", 0.2), K.whoosh(1.2, 200, 1500, 400), -18)
    sfx.add(at("inside", 0.0), filt(roll_roar(length("inside") + 0.05, False), "lp", 500), -15)
    sfx.add(at("inside", 0.3), TS.sip(), -20)
    sfx.add(at("crash", 0.0), roll_roar(length("crash", 0.0, 0.38), False), -10)
    sfx.add(at("crash", 0.38) - 0.02, big_crash(), -4)

    # ------------------------------------------------------------------ music
    beat = 60 / 118 / 2
    root = 110.0
    scale = [1.0, 1.122, 1.26, 1.498, 1.682]
    layers = [("bolt", "plant", 0), ("springs", "truck", 1), ("shocks", "shocks", 2), ("bearings", "engineer", 3)]
    for a_name, b_name, lvl in layers:
        a, b = span(a_name, b_name)
        t, k = a + 0.02, 0
        while t < b - 0.05:
            if k % 2 == 0:
                mus.add(t, bass(root / 2 * (1.0 if k % 8 < 4 else 1.122), 0.25), -20 + lvl)
            mus.add(t, TS.pluck(root * 2 * scale[(k * 2 + lvl) % 5], 0.18, 2600), -26 + lvl * 0.8, ((k % 3) - 1) * 0.4)
            if lvl >= 1 and k % 4 == 0:
                mus.add(t, PS.kick(), -22 + lvl)
            if lvl >= 2:
                mus.add(t, tick(), -32 + lvl, 0.4 * (1 if k % 2 else -1))
            if lvl >= 3 and k % 4 == 2:
                mus.add(t, TS.snare(), -26 + lvl)
            t += beat
            k += 1
    # the lounge: from the even tinier quake, through the slide and the roll (muffled inside), to the crash
    a = at("next", 0.55)
    b = at("crash", 0.38)
    chords = [[220.0, 277.2, 329.6, 415.3], [196.0, 246.9, 293.7, 370.0], [174.6, 220.0, 261.6, 329.6], [164.8, 207.7, 246.9, 311.1]]
    t, k = a, 0
    while t < b - 0.05:
        ch = chords[(k // 4) % 4]
        if k % 4 in (0, 3):
            for fq in ch:
                mus.add(t, rhodes(fq, 0.9), -30, rng.uniform(-0.3, 0.3))
        if k % 2 == 0:
            mus.add(t, bass(ch[0] / 2, 0.3), -26)
        mus.add(t, TS.hat(), -36, 0.3)
        t += beat * 2
        k += 1
    mus.add(at("roll", 0.0), TS.drone(length("roll") + length("inside") + length("crash", 0.0, 0.38), 55.0, 0.6), -24)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-8) ** env
    sduck = db(-3) ** env
    L = vo * db(-1) + (amb.L * db(-4) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-4) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
