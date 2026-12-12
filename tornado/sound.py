"""Sound design for the tornado-watch short, synthesised from scratch (no samples): the phone's alert
tone, storm wind and far thunder, munching popcorn, the town's warning siren winding up, rain; in the
bathroom the wind muffled through the walls, the house creaking, the lamp rattling; the impact driver
hammering a giant bolt in, chains rattling over the roof, the mixer's drum and the concrete slopping
out; then the tornado's roar (a freight train), debris, the trampoline's boing, the mailbox wrenched out,
the shed splintering, the house groaning against its chains, the ground tearing as the yard goes up,
muffled roaring in the tub with a squeak from the rubber duck, and the wind howling round the yard high
in the funnel.

The score is a low pulse that grows with every new step (watch, warning, tub, bolts, chains, concrete),
drops away on "But...", a held breath before "Then it hits", a crashing hit on the yard going, and a
small, lopsided waltz in the sky to end on.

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
from timeline import SHOT, END, FPS, f, s, e, word  # noqa: E402

_spec = importlib.util.spec_from_file_location("tsound", os.path.join(HERE, "..", "tomato", "sound.py"))
TS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(TS)
PS, K = TS.PS, TS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(17)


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


# ----------------------------------------------------------------------------- sound objects
def alert_tone(dur):
    """A phone's emergency alert: the harsh two-tone, a small speaker."""
    n = sec(dur)
    x = sine(853.0, dur) + sine(960.0, dur)
    x = filt(np.clip(x * 0.9, -0.9, 0.9), "bp", [600, 4000])
    gate = (np.sin(2 * np.pi * 2.2 * np.arange(n) / SR) > -0.3).astype(float)
    return norm(x * gate * adsr(n, 0.01, 0.05, 1.0, 0.05))


def vibrate(dur=0.5):
    n = sec(dur)
    x = filt(signal.square(2 * np.pi * 175 * np.arange(n) / SR), "bp", [120, 1600]) * adsr(n, 0.01, 0.05, 1.0, 0.05)
    return norm(x)


def storm_wind(dur, strength=1.0):
    """Gusty wind: low rumble plus a whistling band that swells."""
    n = sec(dur)
    gust = np.clip(0.55 + 0.45 * filt(noise(dur)[:n], "lp", 0.35) * 25, 0.15, 1.0)
    x = filt(pink(dur)[:n], "lp", 500) * 0.8 + filt(noise(dur)[:n], "bp", [900, 2600]) * 0.25 * gust
    return norm(x * (0.6 + 0.4 * gust) * strength)


def town_siren(dur, lo=380.0, hi=760.0, rise=2.2):
    """The outdoor warning siren winding up and holding: a slow, hollow wail."""
    n = sec(dur)
    t = np.arange(n) / SR
    fq = lo + (hi - lo) * np.clip(t / rise, 0, 1) ** 0.6 * (1 + 0.01 * np.sin(2 * np.pi * 0.3 * t))
    ph = 2 * np.pi * np.cumsum(fq) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph) + 0.2 * signal.square(ph)
    # it turns: the wail swells and fades as the horns sweep past
    sweep = 0.6 + 0.4 * np.sin(2 * np.pi * t / 3.2) ** 2
    return norm(filt(x, "bp", [250, 3000]) * sweep * adsr(n, 0.3, 0.1, 1.0, 0.2))


def munch():
    n = sec(0.16)
    x = filt(noise(0.16)[:n], "bp", [1800, 7000]) * expdecay(n, 0.03) * (rng.random(n) > 0.55)
    return norm(x)


def popcorn_spill(dur=0.7):
    x = np.zeros(sec(dur))
    for k in range(40):
        t = rng.uniform(0, dur - 0.05) ** 1.3 / dur ** 0.3
        i = sec(t)
        m = sec(0.02)
        x[i:i + m] += filt(noise(0.02)[:m], "bp", [2000, 8000]) * expdecay(m, 0.004) * rng.uniform(0.3, 1.0)
    return norm(x)


def rain(dur, inside=False):
    return norm(K.rain_inside(dur) if inside else K.rain_outside(dur))


def impact_driver(dur):
    """Brrrrt: a motor whine under a fast hammering rattle."""
    n = sec(dur)
    t = np.arange(n) / SR
    whine = signal.sawtooth(2 * np.pi * 420 * t * (1 + 0.03 * np.sin(2 * np.pi * 3 * t)))
    hammer = (np.sin(2 * np.pi * 38 * t) > 0.92).astype(float)
    rattle = filt(hammer, "bp", [600, 4000]) * 3 + filt(noise(dur)[:n], "bp", [1000, 5000]) * hammer * 0.6
    grind = filt(brown(dur)[:n], "lp", 300) * 0.5
    return norm((filt(whine, "bp", [300, 3000]) * 0.4 + rattle + grind) * adsr(n, 0.02, 0.05, 1.0, 0.08))


def chain_rattle(dur):
    """Chain links clattering as it is hauled over the roof."""
    x = np.zeros(sec(dur) + sec(0.2))
    t = 0.0
    while t < dur:
        m = sec(0.08)
        fq = rng.uniform(2200, 5200)
        c = sum(sine(fq * h, 0.08) * expdecay(m, 0.03 / h) for h in (1.0, 2.4, 4.1))
        K_mix(x, t, c * rng.uniform(0.3, 1.0))
        t += rng.uniform(0.008, 0.03)
    return norm(x)


def K_mix(x, t, y):
    i = sec(t)
    if i < len(x):
        x[i:i + len(y)] += y[: len(x) - i]


def clank():
    n = sec(0.5)
    x = sum(sine(fq, 0.5) * expdecay(n, 0.12) for fq in (420, 1130, 2370)) + TS.thud(0.5, 400)[:n] * 0.8
    return norm(x)


def drum_rumble(dur):
    """The mixer's turning drum: a churning low hum with the slurry sloshing round."""
    n = sec(dur)
    t = np.arange(n) / SR
    churn = filt(brown(dur)[:n], "lp", 260) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t))
    motor = K.engine(dur)[:n] * 0.5
    return norm(churn + motor)


def pour(dur):
    """Wet concrete slopping off the chute."""
    n = sec(dur)
    x = TS.water_rush(dur)[:n]
    glop = filt(noise(dur)[:n], "lp", 400) * (np.sin(2 * np.pi * 5.5 * np.arange(n) / SR) > 0.4)
    return norm(filt(x, "lp", 1800) * 0.7 + glop * 0.6)


def roar(dur, build=0.0):
    """The tornado: a freight train's roar, deep rumble and a churning mid band."""
    n = sec(dur)
    t = np.arange(n) / SR
    rumble = filt(brown(dur)[:n], "lp", 140) * 1.2
    churn = filt(pink(dur)[:n], "bp", [180, 1400]) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.45 * t + 1.0))
    hiss = filt(noise(dur)[:n], "bp", [1500, 5000]) * 0.18
    x = rumble + churn + hiss
    env = np.clip(t / build, 0, 1) ** 1.5 if build > 0 else 1.0
    return norm(x * env)


def boing():
    """A trampoline's springs letting go: a wobbling twang."""
    n = sec(0.9)
    t = np.arange(n) / SR
    fq = 190 * (1 + 0.35 * np.exp(-t * 4) * np.sin(2 * np.pi * 9 * t)) * (1 + 0.6 * t)
    x = np.sin(2 * np.pi * np.cumsum(fq) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(fq) / SR)
    return norm(x * expdecay(n, 0.35))


def wrench_out():
    """The mailbox post wrenched out of the ground: a creak and a pop of earth."""
    n = sec(0.5)
    x = TS.creak(0.5)[:n] * 0.6 + filt(brown(0.5)[:n], "lp", 300) * expdecay(n, 0.06) + K.shatter(0.5)[:n] * 0.15
    return norm(x)


def splinter(dur=0.9):
    """Boards tearing off: cracks and a ripping crackle."""
    n = sec(dur)
    x = np.zeros(n)
    for k in range(9):
        i = sec(rng.uniform(0, dur * 0.6))
        m = sec(0.12)
        c = filt(noise(0.12)[:m], "bp", [300, 4500]) * expdecay(m, 0.02)
        x[i:i + m] += c[: n - i] * rng.uniform(0.4, 1.0)
    return norm(x + TS.groan(dur, 140, 90)[:n] * 0.3)


def tear(dur=1.6):
    """The ground tearing round the yard: roots snapping over a deep crumbling rumble."""
    n = sec(dur)
    x = filt(brown(dur)[:n], "lp", 120) * 1.4 * adsr(n, 0.05, 0.3, 0.7, 0.6)
    for k in range(22):
        i = sec(rng.uniform(0, dur * 0.8))
        m = sec(0.05)
        x[i:i + m] += (filt(noise(0.05)[:m], "bp", [800, 6000]) * expdecay(m, 0.008) * rng.uniform(0.2, 0.7))[: n - i]
    return norm(x + TS.boom(dur)[:n] * 0.8)


def squeak():
    """The rubber duck."""
    n = sec(0.28)
    t = np.arange(n) / SR
    fq = 1150 + 500 * np.sin(np.pi * t / 0.28)
    x = signal.square(2 * np.pi * np.cumsum(fq) / SR, 0.4)
    return norm(filt(x, "bp", [600, 4000]) * adsr(n, 0.01, 0.05, 0.9, 0.06))


def low_hit(freqs, dur=1.6):
    n = sec(dur)
    x = sum(TS.brass(fq, dur, 1600) for fq in freqs) / len(freqs)
    return norm(x + TS.boom(dur)[:n] * 0.9)


def tick():
    n = sec(0.06)
    return norm(filt(noise(0.06)[:n], "bp", [2500, 8000]) * expdecay(n, 0.006))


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
    D = END + 0.3
    view = {n: v for n, (t0, t1, v) in SHOT.items()}
    seq = [(n, at(n, 0.0), T(ends(n)[1] + 1)) for n in SHOT]

    # ------------------------------------------------------------------ ambience, per shot
    for name, t0, t1 in seq:
        v = view[name]
        dur = t1 - t0 + 0.05
        if v == "storm":
            amb.add(t0, storm_wind(dur), -30)
        elif v == "bath":
            amb.add(t0, filt(storm_wind(dur), "lp", 350), -24)
            amb.add(t0, PS.room_tone(dur), -36)
        elif v == "hit":
            amb.add(t0, storm_wind(dur), -24)
        elif v == "sky":
            amb.add(t0, storm_wind(dur), -22)
    # far thunder now and then through the storm shots
    for t in (0.6, 3.9, 9.6, 12.4):
        amb.add(t, K.thunder_far(3.5), -24, rng.uniform(-0.5, 0.5))
    # rain from the warning on (muffled indoors)
    a, b = span("warning", "warning")
    amb.add(a + 0.3, rain(b - a - 0.3), -30)
    for name, t0, t1 in seq:
        if name in ("bolts", "chains", "concrete", "hits", "tramp", "mailbox", "shed", "budge", "lift"):
            amb.add(t0, rain(t1 - t0 + 0.05), -28)
        if name in ("tub", "peek", "inside"):
            amb.add(t0, rain(t1 - t0 + 0.05, inside=True), -34)

    # ------------------------------------------------------------------ phone, watch, warning
    sfx.add(at("phone", 0.0) + 0.02, alert_tone(1.2), -17, -0.1)
    sfx.add(at("phone", 0.0) + 0.02, vibrate(0.9), -26, -0.1)
    for k in range(4):
        sfx.add(at("watch", 0.1 + 0.22 * k), munch(), -24, 0.1)
    sfx.add(at("warning", 0.05), town_siren(length("warning") + 0.4), -16, -0.4)
    sfx.add(at("tub", 0.0), filt(town_siren(length("tub") + length("peek"), 600, 760, 0.1), "lp", 600), -26)
    sfx.add(at("warning", 0.45), popcorn_spill(0.6), -22, 0.2)
    sfx.add(at("warning", 0.85), TS.thud(0.3, 500), -24)

    # ------------------------------------------------------------------ tub, peek
    sfx.add(at("tub", 0.05), TS.thud(0.4, 300), -20, 0.2)           # the mattress dropped over the tub
    sfx.add(at("tub", 0.1), K.whoosh(0.5, 300, 1500, 600), -24, 0.2)
    sfx.add(at("tub", 0.6), TS.rustle(0.5, 16, 800, 4000), -26, 0.2)
    sfx.add(at("peek", 0.1), TS.groan(1.4, 85, 60), -18)             # the house creaks
    sfx.add(at("peek", 0.45), TS.creak(0.6), -24, -0.3)
    for u in (0.3, 0.5, 0.7):
        sfx.add(at("peek", u), K.buzz(0.12, 120, 1.0), -30, 0.1)      # the lamp flickering

    # ------------------------------------------------------------------ bolts, chains, concrete
    sfx.add(at("bolts", 0.0), impact_driver(length("bolts") - 0.05), -13, -0.2)
    sfx.add(at("bolts", 0.0), filt(brown(length("bolts"))[: sec(length("bolts"))], "lp", 160), -22)
    for c in range(4):
        t0 = at("chains", 0.04 + 0.17 * c)
        sfx.add(t0, K.whoosh(0.35, 300, 2400, 700), -22, -0.6 + 0.4 * c)
        sfx.add(t0, chain_rattle(0.45), -18, -0.6 + 0.4 * c)
        sfx.add(t0 + 0.38, clank(), -18, -0.6 + 0.4 * c)
    sfx.add(at("concrete", 0.0), drum_rumble(length("concrete")), -16, 0.4)
    sfx.add(at("concrete", 0.08), pour(length("concrete", 0.08, 1.0)), -16, 0.2)

    # ------------------------------------------------------------------ the tornado
    a, b = at("hits", 0.0), D
    amb.add(a - 0.4, roar(b - a + 0.4, 0.9), -12)
    sfx.add(at("hits", 0.0), K.whoosh(1.2, 120, 900, 300), -14)
    for k in range(14):
        t = a + rng.uniform(0, at("budge", 1.0) - a)
        sfx.add(t, TS.knock(rng.uniform(250, 600), 0.2, 0.6, 0.6), -26 - rng.uniform(0, 6), rng.uniform(-0.8, 0.8))
    sfx.add(at("tramp", 0.1), boing(), -12, 0.3)
    sfx.add(at("tramp", 0.2), K.whoosh(0.5, 200, 1800, 400), -18, 0.3)
    sfx.add(at("mailbox", 0.08), wrench_out(), -14, 0.3)
    sfx.add(at("mailbox", 0.3), K.whoosh(0.45, 300, 2200, 500), -18, 0.4)
    sfx.add(at("shed", 0.0), splinter(0.9), -14, 0.3)
    sfx.add(at("shed", 0.35), K.whoosh(0.8, 150, 1400, 300), -16, 0.4)
    # the house holds: groaning timber, chains straining
    sfx.add(at("budge", 0.0), TS.groan(length("budge"), 70, 55), -14)
    for u in (0.15, 0.45, 0.75):
        sfx.add(at("budge", u), TS.creak(0.5), -20, rng.uniform(-0.5, 0.5))
        sfx.add(at("budge", u) + 0.1, TS.ratchet(0.25, 22.0, 2600), -24, 0.2)
    # the yard goes
    sfx.add(at("lift", 0.1), tear(length("lift", 0.1, 1.0) + 0.6), -9)
    sfx.add(at("lift", 0.3), K.whoosh(1.4, 80, 700, 200), -14)
    # inside: muffled roar, the window rattling, the duck
    sfx.add(at("inside", 0.0), filt(roar(length("inside")), "lp", 400), -14)
    for k in range(6):
        sfx.add(at("inside", 0.05 + 0.15 * k), TS.knock(900, 0.1, 0.2, 0.8), -30, 0.5)
    sfx.add(at("inside", 0.62), squeak(), -16, 0.35)
    # float: the wind howling round, things whistling past
    for k in range(4):
        sfx.add(at("float", 0.1 + 0.22 * k), K.whoosh(0.6, 400, 2600, 700), -22, (-0.7, 0.6, -0.3, 0.5)[k])

    # ------------------------------------------------------------------ music
    beat = 60 / 116 / 2
    layers = [("phone", "watch", 0), ("warning", "warning", 1), ("tub", "tub", 1), ("bolts", "bolts", 2),
              ("chains", "concrete", 3)]
    root = {0: 55.0, 1: 55.0, 2: 58.27, 3: 61.74}
    for a_name, b_name, lvl in layers:
        a, b = span(a_name, b_name)
        t, k = a + 0.02, 0
        while t < b - 0.05:
            if k % 2 == 0:
                mus.add(t, bass(root[lvl], 0.3), -18 + lvl)
            if lvl >= 1 and k % 4 == 0:
                mus.add(t, PS.kick(), -20 + lvl)
            if lvl >= 1:
                mus.add(t, tick(), -32 + lvl * 1.5, 0.4 * (1 if k % 2 else -1))
            if lvl >= 2 and k % 4 == 2:
                mus.add(t, TS.snare(), -24 + lvl)
            if lvl >= 3:
                mus.add(t, TS.pluck(root[lvl] * 8 * (1.5 if k % 3 == 1 else 1.0), 0.15, 3000), -26, (k % 3 - 1) * 0.5)
            t += beat
            k += 1
    mus.add(0.0, TS.drone(at("hits", 0.0) + 0.2, 110.0, 0.05), -34)
    # "But what if the whole house goes?": a falling pair
    t0 = at("peek", 0.0) + 0.05
    mus.add(t0, TS.pluck(233.1, 0.5, 1600), -20)
    mus.add(t0 + 0.28, TS.pluck(174.6, 0.9, 1100), -20)
    # a held breath, rising, then "Then it hits": a crash
    hold = at("hits", 0.0) - at("concrete", 0.6)
    mus.add(at("concrete", 0.6), TS.drone(hold, 55.0, 0.3) * np.linspace(0.3, 1.0, sec(hold)) ** 2, -22)
    mus.add(at("hits", 0.0), low_hit([55.0, 58.3, 82.4], 1.8), -10)
    mus.add(at("hits", 0.0), K.pad(at("lift", 0.0) - at("hits", 0.0) + 0.3, [55.0, 82.4, 87.3], 600), -24)
    # "...doesn't budge": a beat of near silence in the music; "so it takes the whole yard": the big one
    mus.add(at("lift", 0.0) + 0.02, low_hit([41.2, 43.65, 61.7, 65.4], 2.4), -7)
    # the sky: a small lopsided waltz on a music box, and a pad
    tl = at("inside", 0.0)
    notes = [(523.3, 0.0), (659.3, 0.45), (784.0, 0.9), (698.5, 1.6), (587.3, 2.05), (659.3, 2.5), (523.3, 3.3), (493.9, 3.75),
             (523.3, 4.2), (440.0, 5.0)]
    for fq, dt in notes:
        mus.add(tl + 0.3 + dt, TS.music_box(fq * 1.004, 1.3), -20 - dt * 0.6, 0.15)
    mus.add(tl, K.pad(D - tl, [130.8, 164.8, 196.0], 800), -26)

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
