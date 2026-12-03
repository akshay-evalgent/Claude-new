"""Sound design for the tomato-thief short, synthesised from scratch (no samples): crickets at night,
birds in the morning, the rustle of a sleeve in the leaves and the crunch of a bite; pickets popping up
round the garden, the scarecrow dropped in, the motion light's click and hum, the oscillating
sprinkler, a spade in the lawn and the moat filling, cinder blocks, the vault door's groan and boom, its
keypad and wheel, the lasers powering up one by one, the mug dropped on the grass, the camera going up
(a screwdriver, the pan servo, a beep), and on the footage the CCTV hum, the gate's creak, slow steps
and the zoom motor, then the bite again.

The score is a sneaky pizzicato at night that turns into a building march, gaining a layer with every
defence (kick, snare, brass, laser arpeggios) and deflating each time they still get in; suspense for
the night camera, a hit on "It's you", a music box for "Sleepwalking" and a deadpan bwomp as you find
the tomato in your pyjama pocket.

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

_spec = importlib.util.spec_from_file_location("psound", os.path.join(HERE, "..", "pool", "sound.py"))
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
K = PS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(57)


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


def mix_in(x, t, y):
    i = sec(t)
    if i < len(x):
        x[i:i + len(y)] += y[: len(x) - i]


# ----------------------------------------------------------------------------- night and morning
def chirp(fq):
    """One cricket chirp: a short train of pulses."""
    x = np.zeros(sec(0.16))
    for k in range(int(rng.integers(3, 5))):
        n = sec(0.014)
        p = sine(fq * rng.uniform(0.99, 1.01), 0.014) * np.hanning(n)
        mix_in(x, k * 0.032, p)
    return x


def crickets(dur, fq, period, jitter=0.08):
    x = np.zeros(sec(dur) + sec(0.3))
    t = rng.uniform(0, period)
    while t < dur:
        mix_in(x, t, chirp(fq) * rng.uniform(0.6, 1.0))
        t += period * rng.uniform(1 - jitter, 1 + jitter)
    return x


def rustle(dur, rate=18.0, lo=1800, hi=8000):
    """Leaves brushed aside."""
    n = sec(dur)
    a = filt(np.abs(rng.normal(0, 1, n)), "lp", rate) * 3
    x = filt(noise(dur)[:n], "bp", [lo, hi]) * np.clip(a, 0, 1.5)
    return norm(x * adsr(n, 0.03, 0.1, 0.8, min(0.15, dur * 0.3)))


def snap():
    """A tomato's stalk giving way."""
    n = sec(0.09)
    return norm(filt(noise(0.09)[:n], "hp", 2200) * expdecay(n, 0.006) + sine(1500, 0.09, 900) * expdecay(n, 0.01) * 0.5)


def bite():
    """Teeth through tomato skin: a crisp crack, a wet squelch, juice."""
    n = sec(0.45)
    crack = filt(noise(0.45)[:n], "bp", [1600, 9000]) * expdecay(n, 0.012, 0.001)
    sq = filt(noise(0.45)[:n], "bp", [250, 1400]) * adsr(n, 0.02, 0.09, 0.25, 0.15)
    sq *= 0.6 + 0.4 * np.sin(np.linspace(0, 40, n)) ** 2
    juice = filt(noise(0.45)[:n], "hp", 5000) * adsr(n, 0.03, 0.1, 0.2, 0.15) * 0.25
    thump = sine(130, 0.45, 70) * expdecay(n, 0.03) * 0.5
    return norm(crack + sq * 0.9 + juice + thump)


def chew():
    n = sec(0.22)
    x = filt(noise(0.22)[:n], "bp", [300, 1800]) * adsr(n, 0.03, 0.06, 0.3, 0.1)
    return norm(x * (0.5 + 0.5 * np.sin(np.linspace(0, 16, n)) ** 2))


def sip():
    n = sec(0.5)
    x = filt(noise(0.5)[:n], "bp", [700, 3000]) * adsr(n, 0.08, 0.2, 0.6, 0.15)
    return norm(x * (0.6 + 0.4 * np.sin(np.linspace(0, 30, n))))


# ----------------------------------------------------------------------------- building
def knock(fq=420, dur=0.22, hollow=0.6, grit=0.3):
    """A wooden knock: two resonances and a click."""
    n = sec(dur)
    x = sine(fq, dur) * expdecay(n, 0.035) + hollow * sine(fq * 2.3, dur) * expdecay(n, 0.02)
    x += grit * filt(noise(dur)[:n], "bp", [1500, 6000]) * expdecay(n, 0.006)
    return norm(x)


def thud(dur=0.4, lp=240):
    n = sec(dur)
    return norm(filt(brown(dur)[:n], "lp", lp) * expdecay(n, 0.07, 0.003) + filt(noise(dur)[:n], "bp", [400, 1600]) * expdecay(n, 0.02) * 0.3)


def straw(dur):
    return rustle(dur, 26.0, 1200, 6500)


def click():
    n = sec(0.05)
    return norm(filt(noise(0.05)[:n], "bp", [1500, 6000]) * expdecay(n, 0.004) + sine(900, 0.05) * expdecay(n, 0.006) * 0.4)


def hum(dur, f0=60.0, grit=0.3):
    n = sec(dur)
    ph = 2 * np.pi * f0 * np.arange(n) / SR
    x = np.sin(ph) + 0.6 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph) + 0.2 * np.sin(5 * ph)
    x += grit * filt(signal.sawtooth(2 * ph), "bp", [200, 1800])
    return x / 2.2


def sprinkler(dur):
    """An oscillating sprinkler: the hiss of the fan, the patter where it lands, swelling as it sweeps."""
    n = sec(dur)
    t = np.arange(n) / SR
    sweep = 0.7 + 0.3 * np.abs(np.sin(2.6 * t))
    hiss = filt(noise(dur)[:n], "bp", [2500, 11000]) * sweep
    pat = np.zeros(n)
    idx = rng.integers(0, n, int(dur * 900)); pat[idx] = rng.uniform(-1, 1, len(idx))
    pat = filt(pat, "bp", [600, 4000]) * (1.3 - sweep * 0.6)
    motor = filt(signal.sawtooth(2 * np.pi * 7.0 * t), "lp", 600) * 0.06
    return norm((hiss + pat * 2.0 + motor) * adsr(n, 0.15, 0.1, 1.0, 0.2))


def dig():
    """A spade into turf."""
    return PS.crunch()


def water_rush(dur):
    n = sec(dur)
    up = np.linspace(0, 1, n) ** 0.6
    x = filt(brown(dur)[:n], "lp", 500) * 0.7 + filt(noise(dur)[:n], "bp", [400, 2600]) * 0.5
    bub = np.zeros(n)
    for k in range(int(dur * 18)):
        fq = rng.uniform(250, 700); d = 0.05
        b = sine(fq, d, fq * 1.6) * expdecay(sec(d), 0.012)
        mix_in(bub, rng.uniform(0, dur - d), b)
    return norm((x + bub * 0.5) * up * adsr(n, 0.05, 0.1, 1.0, 0.2))


def block():
    """A cinder block set down on the course below."""
    n = sec(0.26)
    return norm(knock(rng.uniform(150, 210), 0.26, 0.3, 0.7) * 0.7 + filt(brown(0.26)[:n], "lp", 300) * expdecay(n, 0.05))


def groan(dur, f0=95, f1=70):
    """A heavy steel door swinging on its hinge."""
    n = sec(dur)
    fq = np.linspace(f0, f1, n) * (1 + 0.03 * np.sin(np.linspace(0, 40, n)))
    ph = 2 * np.pi * np.cumsum(fq) / SR
    x = filt(signal.sawtooth(ph), "bp", [120, 1600]) * (0.6 + 0.4 * (np.sin(np.linspace(0, 70, n)) > 0.2))
    return norm(x * adsr(n, 0.1, 0.1, 0.8, 0.15) + filt(brown(dur)[:n], "lp", 120) * 0.4)


def boom(dur=1.4):
    n = sec(dur)
    x = sine(58, dur, 38) * expdecay(n, 0.35) + filt(brown(dur)[:n], "lp", 180) * expdecay(n, 0.25)
    x += knock(220, dur, 0.4, 0.9) * 0.4 + filt(noise(dur)[:n], "bp", [1500, 5000]) * expdecay(n, 0.04) * 0.3
    return norm(x)


def beep(fq=2100, dur=0.08):
    n = sec(dur)
    return norm(sine(fq, dur) * adsr(n, 0.003, 0.02, 0.8, 0.02))


def ratchet(dur, rate=14.0, fq=3200):
    x = np.zeros(sec(dur) + sec(0.05))
    k = 0
    while k / rate < dur:
        n = sec(0.02)
        c = filt(noise(0.02)[:n], "bp", [fq * 0.6, fq * 1.6]) * expdecay(n, 0.003)
        mix_in(x, k / rate, c * rng.uniform(0.7, 1.0)); k += 1
    return norm(x)


def bolts():
    """The vault's bolts shooting home: two heavy metallic clunks."""
    x = np.zeros(sec(0.6))
    for t in (0.0, 0.14):
        n = sec(0.3)
        c = knock(330, 0.3, 0.9, 0.8) * 0.7 + sine(95, 0.3) * expdecay(n, 0.05)
        mix_in(x, t, c)
    return norm(x)


def laser_on():
    """A beam powering up: a rising whine into a buzz."""
    n = sec(0.32)
    t = np.arange(n) / SR
    fq = 220 * (1 + 6 * (1 - np.exp(-t / 0.06)))
    x = filt(signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR), "bp", [300, 4000])
    return norm(x * adsr(n, 0.01, 0.08, 0.4, 0.15))


def laser_hum(dur):
    n = sec(dur)
    t = np.arange(n) / SR
    x = signal.sawtooth(2 * np.pi * 110 * t * (1 + 0.003 * np.sin(2 * np.pi * 4 * t))) * 0.5 + sine(220, dur) * 0.3
    return norm(filt(x, "bp", [90, 1400]) * adsr(n, 0.2, 0.1, 1.0, 0.1))


def splash():
    n = sec(0.35)
    return norm(filt(noise(0.35)[:n], "bp", [500, 4000]) * expdecay(n, 0.06) * (0.6 + 0.4 * rng.random(n)))


def servo(dur, f0=420, f1=520):
    n = sec(dur)
    fq = np.linspace(f0, f1, n)
    x = filt(signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR), "bp", [300, 3000]) + 0.4 * sine(f0 * 3, dur)
    return norm(x * adsr(n, 0.04, 0.05, 0.8, 0.06))


def cctv(dur):
    """The night camera: mains hum, tape-like hiss."""
    n = sec(dur)
    return norm(hum(dur, 50.0, 0.15) * 0.5 + filt(noise(dur)[:n], "hp", 3000) * 0.35)


def step_grass():
    n = sec(0.25)
    return norm(filt(noise(0.25)[:n], "bp", [400, 3000]) * expdecay(n, 0.05) + filt(brown(0.25)[:n], "lp", 200) * expdecay(n, 0.04) * 0.6)


def creak(dur):
    n = sec(dur)
    fq = np.linspace(380, 260, n) * (1 + 0.04 * np.sin(np.linspace(0, 90, n)))
    x = signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR) * (0.6 + 0.4 * (np.sin(np.linspace(0, 160, n)) > 0.3))
    return norm(filt(x, "bp", [300, 2500]) * adsr(n, 0.05, 0.1, 0.7, 0.1))


# ----------------------------------------------------------------------------- music
def pluck(fq, dur=0.4, bright=2400):
    return PS.pluck(fq, dur, bright)


def snare():
    n = sec(0.22)
    return norm(filt(noise(0.22)[:n], "bp", [1800, 7000]) * expdecay(n, 0.05) + sine(190, 0.22) * expdecay(n, 0.03) * 0.6)


def hat():
    n = sec(0.05)
    return norm(filt(noise(0.05)[:n], "hp", 7000) * expdecay(n, 0.008))


def brass(fq, dur, bright=2200):
    n = sec(dur)
    x = sum(signal.sawtooth(2 * np.pi * np.cumsum(np.full(n, fq * d)) / SR) for d in (0.996, 1.0, 1.004)) / 3
    return norm(filt(x, "lp", bright) * adsr(n, 0.03, 0.12, 0.75, min(0.15, dur * 0.3)))


def trombone(fq, dur, slide=0.0, wobble=0.0):
    n = sec(dur)
    t = np.arange(n) / SR
    fqs = fq * (1 - slide * (t / dur)) * (1 + wobble * 0.03 * np.sin(2 * np.pi * 6 * t) * (t / dur))
    x = signal.sawtooth(2 * np.pi * np.cumsum(fqs) / SR)
    x = filt(x, "bp", [250, 1400]) + 0.3 * filt(x, "bp", [1800, 2600])
    return norm(x * adsr(n, 0.05, 0.1, 0.8, 0.15))


def tuba(fq, dur):
    n = sec(dur)
    x = signal.sawtooth(2 * np.pi * np.cumsum(fq * (1 - 0.06 * np.linspace(0, 1, n))) / SR)
    return norm(filt(x, "lp", 500) * adsr(n, 0.04, 0.1, 0.7, 0.2))


def music_box(fq, dur=1.4):
    n = sec(dur)
    x = sine(fq, dur) * expdecay(n, 0.5) + 0.35 * sine(fq * 3.01, dur) * expdecay(n, 0.12) + 0.15 * sine(fq * 5.4, dur) * expdecay(n, 0.05)
    x[: sec(0.004)] *= np.linspace(0, 1, sec(0.004))
    return norm(x)


def drone(dur, fq, rise=0.0):
    n = sec(dur)
    fqs = fq * (1 + rise * np.linspace(0, 1, n))
    x = sum(signal.sawtooth(2 * np.pi * np.cumsum(fqs * d) / SR) for d in (0.995, 1.0, 1.005)) / 3
    return norm(filt(x, "lp", 700) * adsr(n, 0.4, 0.1, 1.0, 0.3))


def hit(freqs, dur=1.2):
    """An orchestral-ish stab: brass chord, a boom, a cymbal."""
    n = sec(dur)
    x = sum(brass(fq, dur, 3000) for fq in freqs) / len(freqs)
    x = x + boom(dur)[:n] * 0.8 + filt(noise(dur)[:n], "hp", 5000) * expdecay(n, 0.3) * 0.25
    return norm(x)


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

    # ------------------------------------------------------------------ ambience, per shot's time of day
    for name, t0, t1 in seq:
        v = view[name]
        dur = t1 - t0 + 0.05
        if v in ("night", "ir", "dusk"):
            g = {"night": -22, "ir": -30, "dusk": -30}[v]
            for fq, per, pan in ((4300, 0.62, -0.6), (4750, 0.81, 0.5), (3900, 1.07, 0.1)):
                amb.add(t0, crickets(dur, fq, per), g, pan)
        if v in ("morning", "day"):
            k = 0
            while k * 0.55 < dur - 0.2:
                if rng.random() < (0.7 if v == "morning" else 0.35):
                    amb.add(t0 + k * 0.55 + rng.uniform(0, 0.3), K.bird(), -24 - rng.uniform(0, 6), rng.uniform(-0.8, 0.8))
                k += 1
        br = filt(pink(dur), "bp", [120, 900])
        amb.add(t0, br * np.linspace(1, 1, len(br)), -36 if v != "ir" else -60, 0.0)
        if v == "ir":
            amb.add(t0, cctv(dur), -30, 0.0)

    # ------------------------------------------------------------------ grab: the sleeve in the leaves, the bite
    sfx.add(at("grab", 0.26), rustle(0.5), -20, -0.3)
    sfx.add(at("grab", 0.42), snap(), -18, -0.2)
    sfx.add(at("grab", 0.56), bite(), -9, -0.4)
    for u in (0.62, 0.68):
        sfx.add(at("grab", u), chew(), -20, -0.4)
    sfx.add(at("grab", 0.84), rustle(0.4, 22), -24, -0.1)
    # find: a sip of coffee
    sfx.add(at("find", 0.08), sip(), -22, 0.2)
    # fence: the pickets pop up all round, the gate last
    a, b = at("fence", 0.06), at("fence", 0.62)
    for k in range(22):
        u = k / 21
        sfx.add(a + (b - a) * u ** 0.85, knock(rng.uniform(480, 760), 0.2, 0.7, 0.4), -16 - rng.uniform(0, 4), rng.uniform(-0.7, 0.7))
    sfx.add(at("fence", 0.6), knock(300, 0.3, 0.6, 0.5), -12, 0.2)
    sfx.add(at("fence", 0.62), click(), -18, 0.2)
    # scarecrow: dropped in
    sfx.add(at("scarecrow", 0.0), K.whoosh(at("scarecrow", 0.22) - at("scarecrow", 0.0) + 0.05, 1800, 500, 300), -18)
    sfx.add(at("scarecrow", 0.22), thud(0.5, 200), -10)
    sfx.add(at("scarecrow", 0.23), straw(0.7), -18)
    # lights: click, the ballast thunks, the lamp hums
    sfx.add(at("lights", 0.3), click(), -10, 0.4)
    sfx.add(at("lights", 0.31), thud(0.3, 400), -18, 0.4)
    sfx.add(at("lights", 0.32), hum(at("lights", 1.0) - at("lights", 0.32) + 0.05, 100.0, 0.5) * np.linspace(1, 0.8, sec(at("lights", 1.0) - at("lights", 0.32) + 0.05)), -26, 0.4)
    # sprinklers
    sfx.add(at("sprinklers", 0.0), sprinkler(at("sprinklers", 1.0) - at("sprinklers", 0.0) + 0.08), -14)
    # moat: the spade, then water pouring in
    for k in range(9):
        u = k / 8
        kind = ("scoop", "lift", "toss")[k % 3]
        if kind == "scoop":
            sfx.add(at("moat", u), dig(), -13, -0.3)
        elif kind == "toss":
            sfx.add(at("moat", u), thud(0.35, 300), -17, -0.5)
    sfx.add(at("moat", 0.48), water_rush(at("moat", 1.0) - at("moat", 0.48) + 0.1), -14, 0.1)
    # wall: blocks, faster and faster
    a, b = at("wall", 0.02), at("wall", 0.86)
    t = a
    while t < b:
        sfx.add(t, block(), -15 - rng.uniform(0, 4), rng.uniform(-0.5, 0.5))
        t += max(0.055, 0.17 * (1 - (t - a) / (b - a)) + 0.04)
    # vault: the door swings shut, BOOM; the keypad, the wheel, the bolts, the red light
    sfx.add(at("vault", 0.04), groan(at("vault", 0.36) - at("vault", 0.04)), -14, -0.2)
    sfx.add(at("vault", 0.36), boom(1.4), -6)
    for u in (0.56, 0.67, 0.77):
        sfx.add(at("vault", u), beep(2100 + rng.uniform(-150, 150)), -18, -0.5)
    sfx.add(at("vault", 0.5), ratchet(at("vault", 0.95) - at("vault", 0.5), 16, 2400), -16, 0.0)
    sfx.add(at("vault", 0.8), bolts(), -10, 0.0)
    sfx.add(at("vault", 0.82), beep(880, 0.25), -18, -0.5)
    # lasers: one by one, then the hum
    la, lb = F("lasers", 0.05), F("lasers", 0.6)
    for i in range(9):
        fr = int(la + (lb - la) * i / 8)
        sfx.add(T(fr), laser_on(), -15 - rng.uniform(0, 3), rng.uniform(-0.7, 0.7))
    sfx.add(at("lasers", 0.08), laser_hum(at("lasers", 1.0) - at("lasers", 0.08) + 0.05), -24)
    # morning: the mug drops on the grass
    sfx.add(T(F("morning", 0.64) + 5), thud(0.3, 300), -14, 0.2)
    sfx.add(T(F("morning", 0.64) + 5), splash(), -18, 0.2)
    # camera: screwdriver, the pan servo, the beep as it goes live
    sfx.add(at("camera", 0.02), ratchet(0.5, 11, 3800), -20, 0.4)
    sfx.add(at("camera", 0.3), ratchet(0.35, 11, 3800), -21, 0.4)
    sfx.add(at("camera", 0.0), servo(at("camera", 0.55) - at("camera", 0.0)), -24, 0.4)
    sfx.add(at("camera", 0.62), beep(2600, 0.1), -14, 0.4)
    sfx.add(at("camera", 0.62) + 0.14, beep(2600, 0.1), -16, 0.4)
    # footage: the gate creaks, slow steps on the lawn, a rustle
    sfx.add(at("footage", 0.04), creak(at("footage", 0.22) - at("footage", 0.04)), -22, -0.3)
    for k in range(10):
        sfx.add(at("footage", 0.82 * k / 9) + 0.05, step_grass(), -24, -0.2 + 0.04 * k)
    sfx.add(at("footage", 0.9), rustle(0.4), -24, 0.0)
    # you: the zoom motor, then the bite and the chewing
    sfx.add(at("you", 0.08), servo(at("you", 0.38) - at("you", 0.08), 700, 900), -26)
    sfx.add(at("you", 0.17), bite(), -12)
    for u in (0.3, 0.5, 0.7, 0.88):
        sfx.add(at("you", u), chew(), -21)
    # gag: a rustle in the pocket
    sfx.add(at("gag", 0.48), rustle(0.35, 30, 1200, 6000), -18)

    # ------------------------------------------------------------------ music
    beat = 0.25                                                    # eighth notes at 120 bpm
    sneak = [110.0, 130.8, 164.8, 155.6, 146.8, 130.8, 110.0, None]          # A C E Eb D C A -
    prog = [[261.6, 329.6, 392.0], [349.2, 440.0, 523.3], [392.0, 493.9, 587.3], [261.6, 329.6, 392.0]]
    secs = [("sneak", at("grab", 0.0), at("fence", 0.0)),
            ("march1", at("fence", 0.0), at("still", 0.0)),
            ("march2", at("scarecrow", 0.0), at("anyway", 0.0)),
            ("march3", at("moat", 0.0), at("lasers", 0.0)),
            ("arp", at("lasers", 0.0), at("morning", 0.0)),
            ("sneak2", at("camera", 0.0), at("footage", 0.0)),
            ("pulse", at("footage", 0.0), word(12, 1) - 0.02)]
    for kind, a, b in secs:
        t, k = a + 0.02, 0
        while t < b - 0.05:
            if kind in ("sneak", "sneak2"):
                nt = sneak[k % 8]
                if nt:
                    mus.add(t, pluck(nt, 0.3, 1400), -22 if kind == "sneak" else -24, -0.2)
                if kind == "sneak2" and k % 2 == 0:
                    mus.add(t, hat(), -30, 0.4)
            elif kind.startswith("march"):
                ch = prog[(k // 8) % 4]
                g = {"march1": -21, "march2": -20, "march3": -19}[kind]
                mus.add(t, pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.3, 2600), g, ((k % 3) - 1) * 0.4)
                if k % 2 == 0:
                    mus.add(t, PS.kick(), g - 2)
                    mus.add(t, sine(ch[0] / 2, 0.4) * expdecay(sec(0.4), 0.15), g - 2)
                if kind != "march1" and k % 4 == 2:
                    mus.add(t, snare(), g - 4)
                if kind == "march3" and k % 8 in (0, 3, 6):
                    mus.add(t, brass(ch[2], 0.22, 2600), g - 1, 0.2)
            elif kind == "arp":
                ch = [220.0, 261.6, 329.6, 440.0, 523.3, 659.3]
                mus.add(t, pluck(ch[k % 6] * 2, 0.15, 5000), -23, ((k % 6) / 2.5 - 1) * 0.6)
                if k % 2 == 0:
                    mus.add(t, PS.kick(), -21)
                    mus.add(t, hat(), -26, 0.3)
            elif kind == "pulse":
                if k % 4 == 0:
                    mus.add(t, PS.kick(), -18)
                    mus.add(t + 0.18, PS.kick(), -22)
            t += beat if kind != "arp" else beat / 2
            k += 1
    # each time they still get in: the march deflates (two plucks down, a muted bass)
    for nm in ("still", "anyway"):
        t0 = at(nm, 0.0) + 0.05
        mus.add(t0, pluck(329.6, 0.5, 1800), -18)
        mus.add(t0 + 0.32, pluck(246.9, 0.9, 1200), -18)
        mus.add(t0 + 0.32, tuba(82.4, 0.9), -20)
    # the vault: a brass hit on the boom
    mus.add(at("vault", 0.36), hit([196.0, 261.6, 329.6], 1.0), -12)
    # every morning: a muted trombone, wah-wah-wah-waaah
    tw = at("morning", 0.55)
    for i, (fq, ln, sl, wb_) in enumerate(((233.1, 0.3, 0.0, 0), (220.0, 0.3, 0.0, 0), (207.7, 0.3, 0.0, 0), (196.0, 1.1, 0.04, 1.0))):
        mus.add(tw + i * 0.32, trombone(fq, ln, sl, wb_), -15)
    # suspense under the camera and the footage
    mus.add(at("camera", 0.0), drone(at("you", 0.0) - at("camera", 0.0) + 0.3, 55.0, 0.08), -24)
    mus.add(at("footage", 0.0), drone(at("you", 0.0) - at("footage", 0.0) + 0.3, 82.4, 0.12), -28)
    # "It's you": the hit; "Sleepwalking": a music box lullaby that winds down
    t_you = word(12, 1) - 0.03
    mus.add(t_you, hit([110.0, 130.8, 164.8], 1.4), -9)
    tl = word(12, 2) - 0.05
    lull = [(659.3, 0.0), (587.3, 0.3), (523.3, 0.6), (392.0, 0.95), (440.0, 1.5), (392.0, 1.85), (329.6, 2.3), (261.6, 2.9)]
    for fq, dt in lull:
        sp = 1 + 0.12 * dt                                          # winding down
        mus.add(tl + dt * sp, music_box(fq, 1.4), -19 - dt * 1.2, 0.15)
    # the pocket: a deadpan low bwomp, then one cricket
    tp = at("gag", 0.6)
    mus.add(tp, tuba(65.4, 0.7), -12)
    mus.add(tp, PS.kick(), -16)
    sfx.add(min(D - 0.5, at("gag", 0.92)), chirp(4400), -18, 0.5)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-3) ** env
    L = vo * db(-1) + (amb.L * db(-4) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-4) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
