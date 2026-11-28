"""Sound design for the cat castle short, synthesised from scratch (no samples): a quiet living room
(room tone, birds muffled behind the window), soft paws, purring, meows and a trill (a sawtooth voice
through moving formants), the box cutter's clicks and rasps, cardboard flopping and boxes thumping
into place, the tower creaking as it wobbles, the tape gun's screech, hollow tube bonks, the ramp's
claw ticks, the owner's sigh, and a light pizzicato score: a sting on every "But...", a fanfare for
the castle, tiptoe plucks for the walk up, silence for the tiny box, and a comic tag.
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


# ----------------------------------------------------------------------------- voices
def svf_bp(x, fc, q):
    """Band-pass through a state-variable filter whose centre (an array, one per sample) can move."""
    out = np.zeros_like(x); low = band = 0.0
    fs = 2 * np.sin(np.pi * np.clip(fc, 20, SR / 6) / SR)
    for i in range(len(x)):
        low += fs[i] * band
        high = x[i] - low - band / q
        band += fs[i] * high
        out[i] = band
    return out


def meow(dur=0.7, f0=520, peak=760, end=430, bright=1.0):
    """A sawtooth voice with a rising-then-falling pitch, through formants that open ('m') then close."""
    n = sec(dur); u = np.linspace(0, 1, n)
    pitch = np.where(u < 0.35, f0 + (peak - f0) * np.sin(u / 0.35 * np.pi / 2), end + (peak - end) * np.cos((u - 0.35) / 0.65 * np.pi / 2))
    pitch = pitch * (1 + 0.012 * np.sin(2 * np.pi * 6.0 * u * dur))
    src = signal.sawtooth(2 * np.pi * np.cumsum(pitch) / SR) + 0.05 * noise(dur)[:n]
    opn = np.sin(np.clip(u / 0.85, 0, 1) * np.pi) ** 0.7
    f1 = 500 + 600 * opn; f2 = 1300 + 900 * opn * bright
    x = svf_bp(src, f1, 4.0) + 0.6 * svf_bp(src, f2, 6.0) + 0.25 * svf_bp(src, f2 * 1.6, 8.0)
    return norm(x * adsr(n, 0.05, dur * 0.6, 0.6, dur * 0.3))


def trill():
    """A short rolling 'mrrp' (a pulsed, low voice)."""
    dur = 0.32; n = sec(dur); u = np.linspace(0, 1, n)
    pitch = 300 + 140 * u
    src = signal.sawtooth(2 * np.pi * np.cumsum(pitch) / SR)
    roll = 0.55 + 0.45 * np.sin(2 * np.pi * 28 * u * dur)
    x = svf_bp(src, 450 + 350 * u, 3.0) + 0.5 * svf_bp(src, 1200 + 500 * u, 5.0)
    return norm(x * roll * adsr(n, 0.02, 0.2, 0.7, 0.08))


def purr(dur, rate=26.0):
    """Low rumble pulsed at ~26 Hz, louder on the out-breath, with a slow breathing cycle."""
    n = sec(dur); t = np.arange(n) / SR
    pulses = np.abs(np.sin(np.pi * rate * t)) ** 3
    breath = 0.55 + 0.45 * np.sin(2 * np.pi * t / 1.9) ** 2
    x = filt(brown(dur)[:n], "lp", 260) * 0.7 + filt(noise(dur)[:n], "bp", [120, 600]) * 0.3
    return norm(x * pulses * breath) * fade(np.ones(n), 0.25, 0.4)


def sigh():
    """The owner's long exhale."""
    dur = 1.1; n = sec(dur)
    return norm(K.sweep_bp(noise(dur)[:n], 1400, 500, 2.5) * adsr(n, 0.12, 0.3, 0.7, 0.6))


def paw():
    n = sec(0.08)
    return norm(filt(noise(0.08)[:n], "bp", [150, 900]) * expdecay(n, 0.012))


# ----------------------------------------------------------------------------- cardboard
def box_thump(size=1.0):
    """A cardboard box landing: a hollow low thud, a papery slap, a little rattle."""
    dur = 0.6; n = sec(dur)
    fq = 95 / size
    x = sine(fq, dur, fq * 0.7) * expdecay(n, 0.07 * size, 0.001)
    slap = filt(noise(dur)[:n], "bp", [250, 2600]) * expdecay(n, 0.025)
    x = x + slap * 0.7
    d = sec(0.045)
    x[d:] += slap[: n - d] * 0.25
    return norm(x)


def flop():
    """A cut-out piece of cardboard falling flat."""
    dur = 0.35; n = sec(dur)
    return norm(filt(noise(dur)[:n], "bp", [180, 1500]) * expdecay(n, 0.04) + sine(140, dur) * expdecay(n, 0.05) * 0.4)


def cutter_click():
    n = sec(0.25); x = np.zeros(n)
    for k in range(4):
        i = sec(0.045 * k); c = filt(noise(0.02), "hp", 2500) * expdecay(sec(0.02), 0.003)
        x[i:i + len(c)] += c[: n - i]
    return norm(x)


def rasp(dur):
    """The blade sawing through corrugated board: gritty, in jerky strokes."""
    n = sec(dur); t = np.arange(n) / SR
    strokes = 0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 5.5 * t + 0.6 * np.sin(2 * np.pi * 1.3 * t)))
    grit = 0.6 + 0.4 * (filt(noise(dur)[:n], "lp", 60) > 0)
    x = filt(noise(dur)[:n], "bp", [1200, 6500]) * strokes * grit + K.clicks(dur, 90, [2000, 7000])[:n] * 0.4
    return norm(x * adsr(n, 0.02, dur, 1.0, 0.05))


def tape_screech(dur=0.38):
    n = sec(dur)
    x = K.sweep_bp(noise(dur)[:n], 900, 2800, 7.0) + 0.4 * filt(noise(dur)[:n], "bp", [2500, 7000])
    x = x * adsr(n, 0.01, dur, 1.0, 0.04)
    snap = filt(noise(0.04), "hp", 1800) * expdecay(sec(0.04), 0.006)
    out = np.zeros(n + len(snap)); out[:n] = x; out[n:] += snap * 1.5
    return norm(out)


def tube_bonk(fq=420):
    dur = 0.7; n = sec(dur)
    x = sine(fq, dur) * expdecay(n, 0.16) + 0.5 * sine(fq * 2.76, dur) * expdecay(n, 0.07) + 0.3 * sine(fq * 5.4, dur) * expdecay(n, 0.03)
    x = x + filt(noise(dur)[:n], "bp", [500, 3000]) * expdecay(n, 0.01) * 0.6
    return norm(x)


def creak(dur):
    """Cardboard straining: a slow, rough, wavering squeak."""
    n = sec(dur); t = np.arange(n) / SR
    fq = 210 + 70 * np.sin(2 * np.pi * 1.5 * t) + 30 * np.sin(2 * np.pi * 3.7 * t)
    src = signal.sawtooth(2 * np.pi * np.cumsum(fq) / SR) * (0.5 + 0.5 * (filt(noise(dur)[:n], "lp", 30) > 0))
    return norm(filt(src, "bp", [300, 2400]) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 1.5 * t))) * adsr(n, 0.1, dur, 1.0, 0.2))


def rustle(dur):
    n = sec(dur)
    return norm(filt(noise(dur)[:n], "bp", [600, 5000]) * np.abs(filt(noise(dur)[:n], "lp", 14)) * 6 * adsr(n, 0.05, dur, 1.0, 0.1))


def claw():
    n = sec(0.03)
    return norm(filt(noise(0.03), "hp", 3000) * expdecay(n, 0.004))


def flutter(dur=0.4):
    n = sec(dur); t = np.arange(n) / SR
    return norm(filt(noise(dur)[:n], "bp", [300, 2500]) * (0.5 + 0.5 * np.sin(2 * np.pi * 18 * t)) * adsr(n, 0.01, dur, 0.8, 0.15))


def stab(freqs, dur=0.8, bright=1800):
    n = sec(dur); x = np.zeros(n)
    for fq in freqs:
        x += signal.sawtooth(2 * np.pi * fq * np.arange(n) / SR) * expdecay(n, 0.22)
    return norm(filt(x, "lp", bright) + sine(freqs[0] / 2, dur) * expdecay(n, 0.3) * 0.8)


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

    # the room: tone, a clock, birds through the glass
    birds = np.zeros(N)
    t = 0.3
    while t < D - 0.5:
        b = K.bird(); i = sec(t); birds[i:i + len(b)] += b[: N - i] * rng.uniform(0.2, 0.7); t += rng.uniform(0.6, 1.6)
    room = norm(PS.room_tone(D)[:N] * 0.8 + filt(birds, "lp", 2500) * 0.35)
    amb.L[:] += room; amb.R[:] += room

    # bed: paws walking past the bed (ignoring it)
    a, b = ends("bed")
    for k, fr in enumerate(range(a + 4, b, 5)):
        sfx.add(T(fr), paw(), -30, 0.3 - 0.6 * (fr - a) / (b - a))
    # box: settling into the box, then purring
    sfx.add(at("box", 0.05), rustle(0.6), -22)
    sfx.add(at("box", 0.3), purr(SHOT["box"][1] - at("box", 0.3) + 0.2), -20)
    # start: the box flaps closed, the cutter clicks out
    sfx.add(at("start", 0.02), box_thump(0.8), -20)
    sfx.add(at("start", 0.35), cutter_click(), -18, 0.2)
    # cut: door, door falls out, window
    sfx.add(at("cut", 0.0), rasp(T(F("cut", 0.22)) - at("cut", 0.0)), -16)
    sfx.add(T(F("cut", 0.22) + 6), flop(), -12)
    sfx.add(T(F("cut", 0.42) - 6), rasp(0.3), -18)
    # high: up on the shelf, a short "mew?"
    sfx.add(at("high", 0.8), meow(0.45, 600, 820, 700), -18, 0.2)
    # stack: B lands, the cat flinches; hole: cut, leap
    sfx.add(T(F("stack", 0.18) + 5), box_thump(1.0), -10)
    sfx.add(T(F("hole", 0.12) - 4), rasp(0.25), -18)
    sfx.add(at("hole", 0.3), K.whoosh(0.3, 400, 1200, 500), -26)
    sfx.add(T(ends("hole")[1] - 2), paw(), -16)
    # another: C and D land, the cat leaps up through them
    sfx.add(T(F("another", 0.08) + 5), box_thump(0.95), -11, -0.1)
    sfx.add(T(F("another", 0.36) + 5), box_thump(0.9), -11, 0.1)
    for u in (0.4, 0.66):
        sfx.add(at("another", u), K.whoosh(0.25, 400, 1200, 500), -28)
    for u in (0.64, 0.98):
        sfx.add(at("another", u), paw(), -18)
    # wobble: the tower creaks, the cat complains
    sfx.add(at("wobble", 0.0), creak(SHOT["wobble"][1] - SHOT["wobble"][0] + 0.6), -16)
    sfx.add(at("wobble", 0.62), meow(0.6, 560, 900, 520, 1.2), -15, 0.1)
    # tape: screeches along the seams
    a, b = ends("tape")
    for k in range(5):
        sfx.add(T(a + 2 + k * (b - a - 6) / 5), tape_screech(0.3 + 0.05 * (k % 2)), -17, 0.3 - 0.15 * k)
    # tubes: hollow bonks
    for i in range(6):
        sfx.add(at("tubes", 0.08 + 0.1 * i), tube_bonk(380 + 30 * (i % 3)), -17, (i % 2 - 0.5) * 0.6)
    sfx.add(at("tubes", 0.8), purr(1.2), -26)
    # ramp: towers land, the ramp clacks into place, the lookout, the hammock
    for key, u, sz, pan in (("R1", 0.02, 0.9, 0.4), ("R2", 0.08, 0.85, 0.4), ("L1", 0.38, 0.9, -0.4), ("L2", 0.44, 0.85, -0.4),
                            ("LK", 0.5, 0.7, -0.4)):
        sfx.add(T(F("ramp", u) + 5), box_thump(sz), -13, pan)
    sfx.add(T(F("ramp", 0.16)), PS.board_clack(), -16, 0.4)
    sfx.add(at("ramp", 0.62), flutter(0.5), -22, -0.3)
    # tunnel: five boxes in a row
    for i in range(5):
        sfx.add(T(F("tunnel", 0.08 + 0.13 * i) + 5), box_thump(0.8), -13, -0.1 - 0.12 * i)
    # castle: everything else lands, flags flutter
    a, b = ends("castle")
    for i in range(10):
        sfx.add(T(a + 1 + int(i * (b - a) * 0.4 / 10) + 5), box_thump(0.85 + 0.1 * (i % 3)), -15, ((i % 5) - 2) * 0.25)
    for i in range(3):
        sfx.add(at("castle", 0.42 + 0.06 * i), flutter(0.35), -24, (i - 1) * 0.5)
    # the walk: a trill at the gate, paws past the tower, claws up the ramp
    sfx.add(at("gate", 0.08), trill(), -17)
    for name, step in (("gate", 6), ("tower", 5)):
        a, b = ends(name)
        for fr in range(a + 3, b, step):
            sfx.add(T(fr), paw(), -26)
    a, b = ends("rampup")
    for fr in range(a + 2, b, 3):
        sfx.add(T(fr), claw(), -27, 0.1)
    # tiny: squeeze into the box, then a big contented purr to the end
    sfx.add(at("tiny", 0.3), rustle(0.9), -19)
    sfx.add(at("tiny", 0.62), purr(END - at("tiny", 0.62) + 0.3), -16)
    # of course it does: the owner's sigh, the cat's trill
    sfx.add(at("ofcourse", 0.24), sigh(), -17, 0.3)
    sfx.add(at("ofcourse", 0.6), trill(), -18, -0.2)

    # music: a light pizzicato groove; a stab on each "But..."; a fanfare for the castle
    beat = 60 / 112
    prog = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    buts = [timeline.s(1), timeline.s(4), timeline.s(7)]
    castle0 = SHOT["castle"][0]
    walk0, tiny0 = SHOT["gate"][0], timeline.s(14)

    def groove(t0, t1, g):
        t, k = t0, 0
        while t < t1 - 0.05:
            if not any(b - 0.05 < t < b + 0.55 for b in buts):
                ch = prog[(k // 8) % 4]
                mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.3, 2000), g, ((k % 3) - 1) * 0.4)
                if k % 2 == 0:
                    mus.add(t, PS.kick(), g - 6)
                if k % 4 == 2:
                    mus.add(t, PS.shaker(), g - 10, 0.3)
            t += beat / 2; k += 1
    groove(0.15, castle0 - 0.1, -24)
    for b in buts:
        mus.add(b - 0.03, stab([233.1, 277.2, 349.2]), -16)
    # the castle: a bright fanfare and a warm held chord
    t = castle0 + 0.05
    for fq in (392.0, 523.3, 659.3, 784.0):
        mus.add(t, PS.mallet(fq, 0.9), -17); t += beat / 3
    mus.add(t, K.pad(SHOT["castle"][1] - t + 0.3, [261.6, 329.6, 392.0, 523.3], 1400), -21)
    mus.add(castle0 + 0.4, PS.sting(), -20)
    # the walk up: tiptoe plucks climbing step by step
    t, k = walk0 + 0.1, 0
    climb = [196.0, 0, 220.0, 0, 246.9, 0, 261.6, 0, 293.7, 0, 329.6, 0, 349.2, 0, 392.0, 0, 440.0, 0, 493.9, 0, 523.3]
    while t < tiny0 - 0.15:
        fq = climb[k % len(climb)]
        if fq:
            mus.add(t, PS.pluck(fq, 0.22, 1500), -21, 0.2 * ((k // 2) % 2 * 2 - 1))
        t += beat / 2; k += 1
    # the tiny box: everything stops but one plink; then the comic tag after "Of course it does."
    mus.add(tiny0 + 0.9, PS.mallet(1046.5, 1.2), -22)
    t = timeline.e(15) + 0.25
    for fq in (523.3, 0, 392.0, 0, 329.6, 349.2, 392.0, 0, 261.6):
        if fq:
            mus.add(t, PS.pluck(fq, 0.25, 1700), -20, -0.2)
        t += beat / 2
    mus.add(t + 0.1, PS.mallet(196.0, 1.3), -18)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-4) ** env
    L = vo * db(-1) + (amb.L * db(-27) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-27) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
