"""Sound design for the ice-card short, synthesised from scratch (no samples): a news sting and the TV's
muffled anchor, the mug slammed down, the card app's warning ping, the card plopping into water, ice
crackling as it freezes, the freezer's hum; out in the yard, winter birds and a faint jingle of bells, the
spade, the mixer's drum and the concrete slopping, the shed hammered up in a blur, the padlock's click, the
phone buzzing with sale after sale, a tap and a cash-register "ka-ching" for the loan, the jackhammer
(with the news sting again on "Breaking news"), the three days rushing by, a little fanfare at the card,
and a sad trombone for "Expired". The news sting comes back on "Because..." so the loop runs on.

The score is a light pizzicato pulse that adds a layer with every step (freeze, bury, concrete, shed,
lock), cuts out with a record scratch on "Then the holiday sales hit", and comes back as a driving beat
under the jackhammer.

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
rng = np.random.default_rng(23)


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
def news_sting(dur=1.6):
    """A TV news open: a big brass stab on a timpani roll, a bright synth swell."""
    n = sec(dur)
    x = fit(TS.hit([146.8, 220.0, 293.7, 370.0], dur), n)
    roll = fit(filt(brown(dur), "lp", 160), n) * adsr(n, 0.25, 0.2, 0.3, 0.6) * 1.2
    sw = sum(fit(sine(fq, dur), n) for fq in (587.3, 740.0, 880.0)) * adsr(n, 0.02, 0.4, 0.2, 0.5) * 0.25
    return norm(x + roll + filt(sw, "lp", 3000))


def anchor(dur):
    """The TV anchor through the kitchen: a murmur of syllables, band-limited, no words."""
    n = sec(dur)
    t = np.arange(n) / SR
    syl = (np.sin(2 * np.pi * 4.6 * t + 2.0 * np.sin(2 * np.pi * 0.7 * t)) > -0.2).astype(float)
    syl = filt(syl, "lp", 18)
    pitch = 125 * (1 + 0.08 * np.sin(2 * np.pi * 1.3 * t))
    voice = signal.sawtooth(2 * np.pi * np.cumsum(pitch) / SR) * syl
    return norm(filt(voice, "bp", [300, 2200]) + filt(noise(dur)[:n], "bp", [800, 3000]) * 0.05)


def mug_slam():
    n = sec(0.5)
    return norm(fit(TS.knock(330, 0.4, 0.9, 0.5), n) + fit(TS.thud(0.5, 300), n) * 0.8 + fit(sine(2900, 0.5), n) * expdecay(n, 0.05) * 0.15)


def ping(up=True):
    """The card app's alert: two quick rising (or falling) blips."""
    out = np.zeros(sec(0.4))
    for k, fq in enumerate((880, 1320) if up else (1320, 880)):
        m = sec(0.12)
        put(out, 0.11 * k, sine(fq, 0.12)[:m] * expdecay(m, 0.05))
    return norm(out)


def plop():
    n = sec(0.5)
    t = np.arange(n) / SR
    bloop = np.sin(2 * np.pi * np.cumsum(500 + 900 * np.exp(-t * 30)) / SR) * expdecay(n, 0.05)
    return norm(bloop * 0.7 + fit(TS.splash(), n) * 0.6)


def freeze_crackle(dur):
    """Ice forming: tiny cracks and a glassy creak."""
    x = np.zeros(sec(dur))
    for k in range(60):
        t = rng.uniform(0, dur - 0.05)
        m = sec(0.03)
        put(x, t, filt(noise(0.03)[:m], "bp", [3000, 11000]) * expdecay(m, 0.004) * rng.uniform(0.2, 1.0))
    n = len(x)
    glass = sum(fit(sine(fq, dur), n) for fq in (2100, 3170)) * adsr(n, 0.3, 0.2, 0.3, 0.3) * 0.08
    return norm(x + glass)


def freezer_hum(dur):
    n = sec(dur)
    return norm(fit(TS.hum(dur, 60.0, 0.15), n) + fit(filt(pink(dur), "lp", 300), n) * 0.3)


def bells(dur, rate=4.0):
    """A faint jingle of bells somewhere down the street."""
    x = np.zeros(sec(dur))
    t = 0.0
    while t < dur - 0.2:
        m = sec(0.25)
        fq = rng.choice([2093.0, 2349.3, 2637.0])
        put(x, t, sum(fit(sine(fq * h, 0.25), m) * expdecay(m, 0.06 / h) for h in (1.0, 2.76, 5.4)) * rng.uniform(0.3, 1.0))
        t += 1 / rate * rng.uniform(0.6, 1.4)
    return norm(x)


def birds(dur):
    x = np.zeros(sec(dur))
    t = rng.uniform(0.1, 0.5)
    while t < dur - 0.3:
        put(x, t, K.bird() * rng.uniform(0.3, 1.0))
        t += rng.uniform(0.5, 1.4)
    return norm(x)


def drum_rumble(dur):
    n = sec(dur)
    t = np.arange(n) / SR
    churn = fit(filt(brown(dur), "lp", 260), n) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t))
    return norm(churn + fit(K.engine(dur), n) * 0.5)


def pour(dur):
    n = sec(dur)
    x = fit(TS.water_rush(dur), n)
    glop = fit(filt(noise(dur), "lp", 400), n) * (np.sin(2 * np.pi * 5.5 * np.arange(n) / SR) > 0.4)
    return norm(filt(x, "lp", 1800) * 0.7 + glop * 0.6)


def hammering(dur, rate=9.0):
    """The shed going up in fast-forward: a blur of hammer knocks."""
    x = np.zeros(sec(dur))
    t = 0.0
    while t < dur - 0.1:
        put(x, t, TS.knock(rng.uniform(380, 700), 0.15, 0.5, 0.5) * rng.uniform(0.5, 1.0))
        t += 1 / rate * rng.uniform(0.7, 1.3)
    return norm(x)


def padlock():
    n = sec(0.3)
    c = fit(TS.click(), n)
    clank = sum(fit(sine(fq, 0.3), n) * expdecay(n, 0.04) for fq in (1900, 3400, 5200))
    return norm(c * 0.7 + clank * 0.5)


def buzz(dur=0.35):
    n = sec(dur)
    x = filt(signal.square(2 * np.pi * 170 * np.arange(n) / SR), "bp", [120, 1600]) * adsr(n, 0.01, 0.05, 1.0, 0.05)
    return norm(x)


def ka_ching():
    """A cash register: drawer bell and a clunk."""
    n = sec(0.9)
    bell = sum(fit(sine(fq, 0.9), n) * expdecay(n, 0.25 / (1 + 0.3 * k)) for k, fq in enumerate((2637.0, 3951.0, 5274.0)))
    clunk = TS.thud(0.3, 600)
    out = np.zeros(n)
    put(out, 0.0, filt(noise(0.06)[: sec(0.06)], "bp", [1500, 6000]) * expdecay(sec(0.06), 0.01))
    put(out, 0.05, bell * 0.8)
    put(out, 0.0, fit(clunk, n) * 0.5)
    return norm(out)


def record_scratch():
    n = sec(0.35)
    t = np.arange(n) / SR
    fq = 300 + 1800 * np.abs(np.sin(2 * np.pi * 2.2 * t))
    x = filt(noise(0.35)[:n], "bp", [500, 4000]) * 0.5 + np.sin(2 * np.pi * np.cumsum(fq) / SR) * 0.4
    return norm(x * adsr(n, 0.005, 0.1, 0.8, 0.08))


def jackhammer(dur, rate=24.0):
    """Rat-a-tat: hard hits on concrete over a compressor's drone."""
    n = sec(dur)
    t = np.arange(n) / SR
    hits = np.zeros(n)
    k = 0.0
    while k < dur:
        i = sec(k)
        m = sec(0.03)
        hits[i:i + m] += (filt(noise(0.03)[:m], "bp", [400, 5000]) * expdecay(m, 0.006) * rng.uniform(0.7, 1.0))[: n - i]
        k += 1 / rate
    thump = filt(signal.square(2 * np.pi * rate * t), "lp", 120) * 0.5
    motor = filt(signal.sawtooth(2 * np.pi * 95 * t), "bp", [80, 900]) * 0.25
    return norm((hits * 1.4 + thump + motor) * adsr(n, 0.01, 0.05, 1.0, 0.05))


def crunch_debris(dur=0.6):
    x = np.zeros(sec(dur))
    for k in range(14):
        m = sec(0.05)
        put(x, rng.uniform(0, dur * 0.7), filt(noise(0.05)[:m], "bp", [600, 6000]) * expdecay(m, 0.01) * rng.uniform(0.3, 1.0))
    return norm(x + fit(TS.thud(dur, 200), len(x)) * 0.5)


def tick():
    n = sec(0.05)
    return norm(filt(noise(0.05)[:n], "bp", [2500, 8000]) * expdecay(n, 0.005))


def fanfare():
    """A tiny ta-da: two quick brass notes up to a chord."""
    out = np.zeros(sec(1.1))
    put(out, 0.0, TS.brass(392.0, 0.14, 2600))
    put(out, 0.13, TS.brass(523.3, 0.8, 2600))
    put(out, 0.13, TS.brass(659.3, 0.8, 2400) * 0.7)
    put(out, 0.13, TS.brass(784.0, 0.8, 2200) * 0.5)
    return norm(out)


def sad_trombone():
    """Wah, wah, wah, waaah."""
    out = np.zeros(sec(2.2))
    for k, (fq, d, sl) in enumerate(((293.7, 0.32, 0.0), (277.2, 0.32, 0.0), (261.6, 0.32, 0.0), (246.9, 1.0, 0.0))):
        put(out, 0.34 * k, TS.trombone(fq, d, sl, 0.06 if k == 3 else 0.0))
    return norm(out)


def bass(fq, dur):
    n = sec(dur)
    x = sine(fq, dur) + 0.3 * sine(fq * 2, dur)
    return norm(x * adsr(n, 0.01, 0.2, 0.6, 0.15))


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
        if v in ("kitchen", "freezer"):
            amb.add(t0, PS.room_tone(dur), -34)
        if v == "freezer":
            amb.add(t0, freezer_hum(dur), -26)
        if v == "yard":
            amb.add(t0, PS.wind(dur), -36)
            amb.add(t0, birds(dur), -32, rng.uniform(-0.6, 0.6))
            amb.add(t0, bells(dur), -40, 0.5)
        if v == "shed":
            amb.add(t0, filt(PS.wind(dur), "lp", 600), -38)
    # the TV in the kitchen shots: the anchor murmuring under everything
    for name in ("news", "fedup", "apr", "newcard", "because"):
        amb.add(at(name, 0.0), anchor(length(name)), -30 if name in ("news", "because") else -36, -0.4)

    # ------------------------------------------------------------------ kitchen
    sfx.add(0.0, news_sting(1.7), -12)
    sfx.add(at("fedup", 0.22), mug_slam(), -14, 0.1)
    sfx.add(at("apr", 0.4), ping(True), -18, 0.2)
    sfx.add(at("apr", 0.42), buzz(0.3), -26, 0.2)
    sfx.add(at("drop", 0.55), plop(), -14, 0.15)
    sfx.add(at("ice", 0.0), freeze_crackle(length("ice") + 0.2), -16)
    sfx.add(at("ice", 0.0), K.whoosh(0.4, 2000, 6000, 3000), -28)
    sfx.add(at("see", 0.6), TS.rustle(0.3, 20, 2000, 6000), -30, 0.3)

    # ------------------------------------------------------------------ the yard
    for u in (0.05, 0.6):
        sfx.add(at("dig", u), TS.dig(), -16, -0.2)
    sfx.add(at("dig", 0.7), TS.thud(0.4, 260), -18)
    sfx.add(at("pour", 0.0), drum_rumble(length("pour")), -18, 0.3)
    sfx.add(at("pour", 0.05), pour(length("pour", 0.05, 1.0)), -16, 0.1)
    sfx.add(at("pour", 0.5), K.whoosh(0.3, 600, 2000, 900), -26, 0.2)               # the plan tossed in
    sfx.add(at("shed", 0.0), hammering(length("shed")), -16)
    for u in (0.04, 0.13, 0.22, 0.31, 0.42, 0.52, 0.62, 0.7, 0.8):
        sfx.add(at("shed", u) + 0.12, TS.thud(0.25, 400), -22, rng.uniform(-0.4, 0.4))
    sfx.add(at("lock", 0.55), padlock(), -12, 0.15)
    # the sales: buzz, buzz, buzz; record scratch on "Then the holiday sales hit" kills the music
    for u in (0.0, 0.3, 0.6):
        sfx.add(at("sales", u) + 0.02, buzz(0.32), -20, -0.1)
        sfx.add(at("sales", u) + 0.04, ping(True), -24, -0.1)
    sfx.add(at("sales", 0.0) - 0.05, record_scratch(), -14)
    sfx.add(at("loan", 0.36), TS.click(), -18, -0.1)
    sfx.add(at("loan", 0.46), ka_ching(), -12, -0.1)
    # the jackhammer
    sfx.add(at("hammer", 0.55), filt(jackhammer(0.6, 18.0), "lp", 2500), -20)
    sfx.add(at("breaking", 0.0), jackhammer(length("breaking")), -11)
    sfx.add(at("breaking", 0.0), news_sting(1.4), -15)                               # "Breaking news."
    sfx.add(at("breaking", 0.3), crunch_debris(0.7), -16)
    # three days in a second: fast bursts, a clock racing, crickets at night
    a = at("days", 0.0)
    for k in range(8):
        sfx.add(a + 0.12 * k, jackhammer(0.08, 30.0), -18 - (k % 2) * 4, rng.uniform(-0.4, 0.4))
        sfx.add(a + 0.12 * k + 0.06, tick(), -22)
    sfx.add(a, TS.crickets(length("days"), 4200, 0.18), -30)
    sfx.add(a, K.whoosh(length("days"), 300, 3000, 300), -24)
    # rock bottom: a scrape, a clunk on ice, the little fanfare
    sfx.add(at("reach", 0.05), TS.dig(), -18)
    sfx.add(at("reach", 0.3), PS.ice_clink(), -16)
    sfx.add(at("reach", 0.55), fanfare(), -14)
    # expired: the sad trombone
    sfx.add(at("expired", 0.3), sad_trombone(), -11)
    # the new card: paper, a sigh of the fridge; "Because..." brings the news back for the loop
    sfx.add(at("newcard", 0.0), TS.rustle(0.4, 16, 1200, 5000), -24)
    sfx.add(at("because", 0.0) + 0.15, news_sting(1.6)[: sec(D - at("because", 0.0) - 0.15)], -16)

    # ------------------------------------------------------------------ music: a pulse that grows with each step
    beat = 60 / 120 / 2
    layers = [("fedup", "drop", 0), ("ice", "see", 1), ("dig", "dig", 2), ("pour", "pour", 3), ("shed", "lock", 4)]
    root = 98.0
    scale = [1.0, 1.122, 1.26, 1.498, 1.682]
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
            if lvl >= 4 and k % 2 == 1:
                mus.add(t, TS.pluck(root * 4 * scale[(k + 2) % 5], 0.12, 3600), -28, 0.5)
            t += beat
            k += 1
    # after the scratch: silence under the sales, then a driving beat for the loan and the jackhammer
    a, b = span("loan", "days")
    t, k = at("loan", 0.46), 0
    while t < b - 0.05:
        mus.add(t, bass(root / 2 * (1.0 if k % 8 < 6 else 0.89), 0.22), -16)
        if k % 2 == 0:
            mus.add(t, PS.kick(), -16)
        if k % 4 == 2:
            mus.add(t, TS.snare(), -20)
        mus.add(t, TS.hat(), -30, 0.3)
        t += beat
        k += 1
    mus.add(at("newcard", 0.0), K.pad(length("newcard") + 0.4, [98.0, 116.5, 146.8], 700), -28)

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
