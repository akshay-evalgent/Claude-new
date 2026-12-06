"""Sound design for the don't-look-outside short, synthesised from scratch (no samples): the emergency
broadcast tone and the TV's hiss, the curtain rings yanked shut, hammering and planks clacking on, the
fridge's seal and hum, footsteps on the lawn and the rope creaking, the blindfold sliding and a sting
as one eye sees daylight, the tarp tunnel snapping up, foil crinkling over the walls, spikes clinking
on, floodlights thunking on one by one, two sirens wailing, then silence in the hall and three slow
knocks; in the morning the drone spins up out of the chimney in a puff of soot, the video link
crackles in, a lawnmower and a jogger's steps across the road, and the street's birds.

The score is a low pulse that gains a layer with every new defence and drops away on each "But...",
a held breath before the knocks, a dissonant hit when the feed finds the neighbour, a heavier one on
"The whole street is wearing blindfolds" and a slow, wrong-sounding music box to end on.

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
rng = np.random.default_rng(91)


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


def mix_in(x, t, y):
    i = sec(t)
    if i < len(x):
        x[i:i + len(y)] += y[: len(x) - i]


# ----------------------------------------------------------------------------- sound objects
def eas_tone(dur):
    """The two-tone emergency alert, through a small TV speaker."""
    n = sec(dur)
    x = sine(853.0, dur) + sine(960.0, dur)
    x = filt(np.clip(x * 0.8, -0.9, 0.9), "bp", [400, 3500])
    return norm(x * adsr(n, 0.01, 0.05, 1.0, 0.03))


def tv_hiss(dur):
    n = sec(dur)
    return norm(filt(noise(dur)[:n], "bp", [1500, 9000]) + 0.3 * TS.hum(dur, 60.0, 0.2))


def rings(dur):
    """Curtain rings racing along the rail."""
    x = np.zeros(sec(dur) + sec(0.1))
    t = 0.0
    while t < dur:
        n = sec(0.04)
        c = sum(sine(fq * rng.uniform(0.97, 1.03), 0.04) for fq in (2900, 4300)) * expdecay(n, 0.008)
        mix_in(x, t, c * rng.uniform(0.5, 1.0))
        t += rng.uniform(0.012, 0.03)
    return norm(x)


def hammer():
    """A hammer driving a nail into a plank: a bright metal tick on a woody knock."""
    n = sec(0.3)
    tick = sum(sine(fq, 0.3) * expdecay(n, tau) for fq, tau in ((2350, 0.03), (3900, 0.02), (5600, 0.012)))
    return norm(tick * 0.6 + TS.knock(rng.uniform(260, 340), 0.3, 0.5, 0.5))


def fridge_open():
    """The seal letting go, then the compressor's hum."""
    n = sec(0.2)
    pop = filt(noise(0.2)[:n], "bp", [300, 2500]) * expdecay(n, 0.02) + sine(140, 0.2, 90) * expdecay(n, 0.03) * 0.6
    return norm(pop)


def footstep():
    return TS.step_grass()


def rope_creak():
    return norm(TS.creak(0.35) * 0.8)


def cloth_slide(dur=0.35):
    n = sec(dur)
    x = filt(noise(dur)[:n], "bp", [900, 5000]) * adsr(n, 0.04, 0.1, 0.6, 0.15)
    return norm(x * (0.6 + 0.4 * np.sin(np.linspace(0, 30, n)) ** 2))


def stinger(dur=1.1):
    """Strings scraping high: a few detuned saws sliding up, with a breathy edge."""
    n = sec(dur)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for fq in (1480.0, 1568.0, 1661.0):
        fqs = fq * (1 + 0.04 * t / dur) * (1 + 0.006 * np.sin(2 * np.pi * 6.5 * t))
        x += signal.sawtooth(2 * np.pi * np.cumsum(fqs) / SR)
    x = filt(x, "bp", [900, 7000]) + filt(noise(dur)[:n], "hp", 4000) * 0.3
    return norm(x * adsr(n, 0.01, 0.15, 0.6, 0.4))


def tarp(dur):
    """Plastic sheeting snapping taut, segment by segment."""
    n = sec(dur)
    x = filt(noise(dur)[:n], "bp", [500, 6000]) * (0.3 + 0.7 * np.clip(filt(np.abs(noise(dur)[:n]), "lp", 30) * 8, 0, 1))
    return norm(x * adsr(n, 0.02, 0.1, 0.8, 0.1))


def crinkle(dur, rate=900):
    """Foil being smoothed over a wall: dense random crackle."""
    n = sec(dur)
    x = np.zeros(n)
    k = int(dur * rate)
    idx = rng.integers(0, n, k); x[idx] = rng.uniform(-1, 1, k)
    x = filt(x, "bp", [2500, 11000]) * 2.5 + filt(noise(dur)[:n], "bp", [3000, 9000]) * 0.15
    am = 0.5 + 0.5 * np.clip(filt(np.abs(noise(dur)[:n]), "lp", 12) * 7, 0, 1)
    return norm(x * am * adsr(n, 0.05, 0.1, 1.0, 0.15))


def clink():
    n = sec(0.18)
    fq = rng.uniform(3000, 4400)
    x = sum(sine(fq * h, 0.18) * expdecay(n, 0.05 / h) for h in (1.0, 2.76, 5.4))
    return norm(x + filt(noise(0.18)[:n], "hp", 4000) * expdecay(n, 0.004))


def flood_on():
    """A stadium light's contactor: a heavy clunk, then the ballast's buzz."""
    n = sec(0.5)
    clunk = PS.clunk()[:n]
    clunk = np.pad(clunk, (0, n - len(clunk)))
    return norm(clunk + K.buzz(0.5, 100, 0.2)[:n] * adsr(n, 0.02, 0.1, 0.4, 0.3) * 0.3)


def siren(dur, period=1.4, lo=650, hi=1350, phase=0.0):
    n = sec(dur)
    t = np.arange(n) / SR
    fq = lo + (hi - lo) * (0.5 - 0.5 * np.cos(2 * np.pi * (t / period + phase)))
    x = signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR, 0.5)
    return norm(filt(x, "bp", [400, 4000]) * adsr(n, 0.15, 0.1, 1.0, 0.2))


def door_knock():
    """A fist on a heavy door: a low boom and a woody slap, with the hall ringing after."""
    n = sec(0.9)
    x = TS.knock(110, 0.9, 0.5, 0.6) * 0.8 + filt(brown(0.9)[:n], "lp", 180) * expdecay(n, 0.12) * 0.9
    x += sine(62, 0.9, 50) * expdecay(n, 0.2) * 0.7
    return norm(x)


def rotors(dur, f0=170.0, spin_up=0.0):
    """A small drone: four rotors' buzz beating against each other."""
    n = sec(dur)
    t = np.arange(n) / SR
    ramp = 1.0 if spin_up <= 0 else np.clip(t / spin_up, 0, 1) ** 0.6
    x = np.zeros(n)
    for k, d in enumerate((0.0, 0.013, -0.009, 0.021)):
        fq = f0 * (0.55 + 0.45 * ramp) * (1 + d + 0.01 * np.sin(2 * np.pi * (0.7 + k * 0.3) * t))
        ph = 2 * np.pi * np.cumsum(fq) / SR
        x += np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph) + 0.25 * signal.sawtooth(ph)
    x = filt(x, "bp", [120, 5000]) + filt(noise(dur)[:n], "bp", [800, 5000]) * 0.25
    return norm(x * (ramp if np.ndim(ramp) else 1.0))


def puff():
    return norm(K.whoosh(0.6, 200, 900, 150) * 0.8 + filt(brown(0.6)[: sec(0.6)], "lp", 200) * expdecay(sec(0.6), 0.15))


def link_glitch(dur=0.3):
    """The video link coming up: bursts of digital noise and a data warble."""
    n = sec(dur)
    x = noise(dur)[:n] * (rng.random(n) > 0.4)
    gate = np.repeat(rng.random(int(dur * 40) + 1) > 0.35, sec(1 / 40))[:n]
    x = filt(x, "bp", [600, 9000]) * np.pad(gate, (0, n - len(gate)))
    x += signal.square(2 * np.pi * 1200 * np.arange(n) / SR) * 0.15 * (np.sin(np.linspace(0, 60, n)) > 0)
    return norm(x * adsr(n, 0.005, 0.05, 0.9, 0.05))


def radio_bed(dur):
    n = sec(dur)
    return norm(filt(noise(dur)[:n], "bp", [2500, 7500]) * 0.6 + filt(pink(dur)[:n], "bp", [200, 900]) * 0.4)


def mower_engine(dur):
    n = sec(dur)
    t = np.arange(n) / SR
    x = signal.sawtooth(2 * np.pi * 28 * t * (1 + 0.02 * np.sin(2 * np.pi * 0.4 * t)))
    put = (np.sin(2 * np.pi * 28 * t) > 0.6).astype(float)
    return norm(filt(x, "bp", [60, 900]) * 0.6 + filt(put * noise(dur)[:n], "bp", [200, 1800]) * 0.5)


def bass(fq, dur):
    n = sec(dur)
    x = sine(fq, dur) + 0.3 * sine(fq * 2, dur)
    return norm(x * adsr(n, 0.01, 0.2, 0.6, 0.15))


def tick():
    n = sec(0.06)
    return norm(filt(noise(0.06)[:n], "bp", [2500, 8000]) * expdecay(n, 0.006))


def low_hit(freqs, dur=1.6):
    """A dark, dissonant stab: low strings, a boom and a reversed swell's tail."""
    n = sec(dur)
    x = sum(TS.brass(fq, dur, 1600) for fq in freqs) / len(freqs)
    return norm(x + TS.boom(dur)[:n] * 0.9)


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
        if v in ("day", "morning", "feed"):
            amb.add(t0, PS.wind(dur), -36 if v != "feed" else -44)
            p = 0.25 if v == "day" else 0.6           # day is too quiet; the morning has its birds back
            k = 0
            while k * 0.5 < dur - 0.2:
                if rng.random() < p:
                    amb.add(t0 + k * 0.5 + rng.uniform(0, 0.3), K.bird(), -26 - rng.uniform(0, 6) - (8 if v == "feed" else 0), rng.uniform(-0.8, 0.8))
                k += 1
        if v in ("dusk", "night"):
            for fq, per, pan in ((4300, 0.62, -0.6), (4750, 0.81, 0.5)):
                amb.add(t0, TS.crickets(dur, fq, per), -26, pan)
        if v in ("tvroom", "dark", "hall"):
            amb.add(t0, PS.room_tone(dur), -34)
    amb.add(at("tv", 0.0), tv_hiss(length("shut", 0, 1) + length("tv")), -30, -0.4)

    # ------------------------------------------------------------------ tv: the alert tone, the TV hiss
    for k in range(2):
        sfx.add(at("tv", 0.0) + 0.05 + k * 0.62, eas_tone(0.5), -21, -0.4)
    # shut: the hand on the curtain, the rings racing along the rail, a thump at the end
    sfx.add(at("shut", 0.42), cloth_slide(0.25), -22, -0.2)
    sfx.add(at("shut", 0.5), K.whoosh(0.35, 400, 2400, 600), -16, -0.3)
    sfx.add(at("shut", 0.5), rings(0.22), -18, -0.3)
    sfx.add(at("shut", 0.58), TS.thud(0.3, 300), -20, -0.3)
    # boards: hammer blows, planks clacking on across the windows
    for u in (0.1, 0.3, 0.5, 0.7, 0.9):
        sfx.add(at("boards", u), hammer(), -11, -0.25)
    a, b = at("boards", 0.05), at("boards", 0.72)
    for k in range(10):
        sfx.add(a + (b - a) * k / 9 + rng.uniform(0, 0.04), PS.board_clack(), -19 - rng.uniform(0, 4), rng.uniform(-0.7, 0.7))
    # fridge: the seal, the hum, the hinge, then nothing in it
    sfx.add(at("fridge", 0.02), fridge_open(), -14, -0.1)
    sfx.add(at("fridge", 0.05), TS.hum(length("fridge", 0.05, 1.0), 55.0, 0.2), -30, -0.1)
    sfx.add(at("fridge", 0.08), TS.creak(0.35), -28, -0.1)
    # rope: slow, careful steps, the rope creaking, the bags rustling
    for k in range(7):
        u = 0.06 + 0.88 * k / 6
        sfx.add(at("rope", u), footstep(), -20, -0.1 + 0.05 * k)
        if k % 2 == 0:
            sfx.add(at("rope", u) + 0.1, rope_creak(), -26, 0.2)
    sfx.add(at("rope", 0.3), TS.rustle(0.5, 22, 1500, 7000), -26, 0.3)
    # slip: the band slides, a sting as daylight hits the eye, the hand slaps over it
    sfx.add(at("slip", 0.18), cloth_slide(0.3), -16)
    sfx.add(at("slip", 0.3), stinger(1.0), -14)
    sfx.add(at("slip", 0.56), TS.thud(0.2, 900), -20, 0.2)
    # tunnel: tarp snapping up segment by segment
    a, b = at("tunnel", 0.04), at("tunnel", 0.75)
    sfx.add(a, tarp(b - a + 0.2), -18, 0.2)
    for k in range(8):
        sfx.add(a + (b - a) * k / 7, K.whoosh(0.18, 600, 3000, 900), -22, -0.5 + k * 0.14)
    # foil: a sweep of crinkle up the walls
    sfx.add(at("foil", 0.02), crinkle(length("foil", 0.02, 0.9)), -15)
    sfx.add(at("foil", 0.02), K.whoosh(length("foil", 0.02, 0.9), 800, 5000, 3000), -24)
    # spikes: a quick shower of clinks
    a, b = at("spikes", 0.0), at("spikes", 0.85)
    for k in range(16):
        sfx.add(a + (b - a) * (k / 15) ** 0.9, clink(), -19 - rng.uniform(0, 5), rng.uniform(-0.8, 0.8))
    # floods: clunk, clunk, clunk...
    for j in range(6):
        sfx.add(at("flood", 0.08 + 0.12 * j), flood_on(), -12 - j * 0.5, (-0.6, 0.6, -0.2, 0.3, -0.4, 0.5)[j])
    # sirens: two, out of phase, starting together, carrying into the hall muffled
    sl = length("sirens", 0.05, 1.0) + 0.1
    sfx.add(at("sirens", 0.05), siren(sl, 1.3, 650, 1350, 0.0), -15, -0.5)
    sfx.add(at("sirens", 0.05), siren(sl, 1.1, 700, 1450, 0.4), -16, 0.5)
    sfx.add(at("knock", 0.0), filt(siren(1.0, 1.3, 650, 1350, 0.6), "lp", 700) * np.linspace(1, 0, sec(1.0)), -26)
    # knock: silence... then three slow knocks
    for u in (0.5, 0.58, 0.66):
        sfx.add(at("knock", u), door_knock(), -6, 0.0)
    # drone: soot puff from the chimney, the rotors spinning up
    sfx.add(at("drone", 0.12), puff(), -18, 0.2)
    sfx.add(at("drone", 0.0), rotors(length("drone") + 0.1, 175.0, 0.6), -20, 0.2)
    # see / street: the link crackles in; the feed has the rotors muffled under a radio bed
    sfx.add(at("see", 0.0), link_glitch(0.24), -14)
    feed = length("see") + length("street")
    sfx.add(at("see", 0.0), radio_bed(feed), -34)
    sfx.add(at("see", 0.0), filt(rotors(feed, 182.0), "lp", 1800), -28)
    # across the road: the mower, the jogger's steps
    sfx.add(at("street", 0.0), mower_engine(length("street") + length("house")), -30, -0.5)
    for k in range(10):
        sfx.add(at("street", 0.05 + 0.09 * k), TS.step_grass(), -32, -0.3 + 0.07 * k)
    # house: the drone hovering, the mower, the jogger passing
    sfx.add(at("house", 0.0), rotors(length("house"), 178.0), -32, 0.1)
    for k in range(9):
        sfx.add(at("house", 0.24 + 0.085 * k), TS.step_grass(), -26, -0.6 + 0.15 * k)

    # ------------------------------------------------------------------ music
    # a low pulse that builds with each defence and drops out on each "But..."
    beat = 60 / 112 / 2
    layers = [("tv", "shut", 0), ("boards", "boards", 1), ("rope", "rope", 1), ("tunnel", "foil", 2), ("spikes", "sirens", 3)]
    root = {0: 55.0, 1: 55.0, 2: 58.27, 3: 61.74}
    for a_name, b_name, lvl in layers:
        a, b = at(a_name, 0.0), at(b_name, 1.0)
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
    # the high drone of dread underneath everything until the knock
    mus.add(at("tv", 0.0), TS.drone(at("knock", 0.0) - at("tv", 0.0) + 0.2, 110.0, 0.05), -32)
    # each "But...": a falling pair of notes
    for nm in ("fridge", "slip", "knock"):
        t0 = at(nm, 0.0) + 0.05
        mus.add(t0, TS.pluck(233.1, 0.5, 1600), -20)
        mus.add(t0 + 0.28, TS.pluck(174.6, 0.9, 1100), -20)
    # the knock: a held, rising drone; cut dead on the first knock
    kd = at("knock", 0.5) - at("knock", 0.0)
    rise = TS.drone(kd, 55.0, 0.25) * np.linspace(0.3, 1.0, sec(kd)) ** 2
    mus.add(at("knock", 0.0), rise, -20)
    # the camera goes out: a nervous tick and a low pad
    mus.add(at("drone", 0.0), K.pad(length("drone") + length("see"), [110.0, 130.8, 155.6], 700), -26)
    t = at("drone", 0.0)
    while t < at("see", 1.0):
        mus.add(t, tick(), -28, 0.3); t += beat
    # "you see it": a dissonant hit when the feed finds her; heavier on "The whole street..."
    mus.add(word(11, 3) - 0.02, low_hit([73.4, 77.8, 110.0], 1.4), -12)
    mus.add(at("street", 0.0) + 0.02, low_hit([55.0, 58.3, 82.4, 87.3], 2.2), -9)
    mus.add(at("street", 0.0), K.pad(length("street") + 0.5, [110.0, 116.5, 164.8], 900), -22)
    # "Because of your house.": a slow music box, slightly out of tune, winding down
    tl = word(13, 0) - 0.05
    notes = [(659.3, 0.0), (622.3, 0.35), (523.3, 0.7), (493.9, 1.15), (466.2, 1.7), (392.0, 2.3), (369.99, 3.0)]
    for fq, dt in notes:
        sp = 1 + 0.1 * dt
        mus.add(tl + dt * sp, TS.music_box(fq * 1.006, 1.4), -19 - dt * 1.3, 0.15)
    mus.add(tl, TS.drone(D - tl, 55.0, -0.03), -27)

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
