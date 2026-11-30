"""Sound design for "How A Hole In Your Yard Becomes A Fridge", synthesised from scratch (no samples)
with the shared toolkits (../lightning/sound.py as K, ../pool/sound.py as PS), like ../snowshelter: a
summer back yard (birds, breeze, a distant mower) that becomes a hushed earthy room tone in the
cutaways, a winter gust on the season flip, spade crunches and soil thuds, stones knocking into place,
logs dropping, soil pouring, pipes clunking through the roof, whooshes for the cold air in and the warm
air out, pops as the shelves fill, the basket set down and a creak as the potatoes sprout, over a
light build groove. Mixed under the narration with ducking.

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


def yard(dur):
    """Summer garden: a soft breeze, a far mower, birds scattered through it."""
    x = PS.wind(dur) * 0.5 + PS.mower(dur) * 0.06
    n = len(x)
    t = 0.3
    while t < dur - 0.4:
        b = K.bird(); i = sec(t)
        x[i:i + len(b)] += b[: n - i] * rng.uniform(0.15, 0.35)
        t += rng.uniform(0.25, 1.1)
    return norm(x)


def cellar(dur):
    """Underground: a low, close room tone with the yard far above it."""
    return norm(filt(PS.room_tone(dur), "lp", 300) + filt(brown(dur), "lp", 90) * 0.5)


def stone_knock():
    n = sec(0.25)
    x = sum(sine(fq, 0.25) * expdecay(n, tau, 0.001) for fq, tau in ((310, 0.05), (520, 0.03), (870, 0.02)))
    return norm(x + filt(noise(0.25), "bp", [500, 3000]) * expdecay(n, 0.015) * 0.6)


def pour(dur):
    """Soil sliding off a spade: a gritty hiss that swells and stops."""
    n = sec(dur)
    return norm(filt(noise(dur), "bp", [300, 2500]) * adsr(n, 0.05, dur * 0.5, 0.5, dur * 0.4) * (0.6 + 0.4 * rng.random(n)))


def pop():
    n = sec(0.09)
    return norm(sine(rng.uniform(500, 800), 0.09, 1400) * expdecay(n, 0.02, 0.001))


def build():
    vo, vsr = sf.read(os.path.join(SCRATCH, "vo.wav"))
    if vo.ndim > 1:
        vo = vo.mean(1)
    if vsr != SR:
        vo = signal.resample_poly(vo, SR, vsr)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    amb, sfx, mus = Track(), Track(), Track()
    D = END + 0.3

    out = yard(D)[:N]
    down = cellar(D)[:N]
    winter = norm(PS.wind(D) * 1.0 + filt(noise(D), "bp", [500, 1500]) * 0.25)[:N]
    flip = at("seasons", 0.42)
    for name, t0, t1, v in SHOTS:
        i0, i1 = sec(t0), min(N, sec(t1))
        if v == "ext":
            seg = out[i0:i1] * 1.0
        else:
            # cutaways before the roof still hear the yard; once roofed, the cellar hush
            roofed = name in ("hook", "bury", "pipes", "rise", "floor", "shelves", "cool", "months", "apples", "sprout")
            seg = down[i0:i1] * 0.7 + out[i0:i1] * (0.25 if roofed else 0.7)
        seg = fade(seg, 0.015, 0.015)
        amb.L[i0:i1] += seg; amb.R[i0:i1] += seg
    i0, i1 = sec(flip), sec(SHOT["seasons"][1])
    w = fade(winter[i0:i1], 0.08, 0.05) * 1.6
    amb.L[i0:i1] += w; amb.R[i0:i1] += w
    sfx.add(flip - 0.2, K.whoosh(0.6, 300, 1800, 400), -16)

    # the spade bites the lawn; digging
    sfx.add(at("yard", 0.4), PS.crunch(), -12, 0.2)
    a, b, _ = SHOT["dig"]
    tt = a + 0.05
    while tt < b - 0.1:
        sfx.add(tt, PS.crunch(), -14, 0.1); sfx.add(tt + 0.2, PS.thud(), -22, -0.2); tt += 10 / FPS
    sfx.add(at("ten", 0.0), PS.thud(), -20)
    # stones knocked into place, one per course
    a, b, _ = SHOT["stone"]
    for k in range(9):
        sfx.add(a + (b - a) * 0.92 * k / 9 + 0.05, stone_knock(), -15, rng.uniform(-0.4, 0.4))
    # logs landing
    fa, fb = f(SHOT["logs"][0]), f(SHOT["logs"][1]) - 1
    for i in range(12):
        land = fa + 2 + int((fb - fa - 6) * i / 12)          # as shots_rc.py drops them
        sfx.add((land - 1) / FPS, PS.thud(), -14, (i - 6) / 8)
    # soil heaped on the roof
    a, b, _ = SHOT["bury"]
    tt = a + 0.05
    while tt < b - 0.15:
        sfx.add(tt, PS.crunch(), -17, -0.3); sfx.add(tt + 0.18, pour(0.4), -20, 0.1); tt += 10 / FPS
    # pipes through the roof, then the air
    sfx.add(at("pipes", 0.1), PS.clunk(), -13, -0.3)
    sfx.add(at("pipes", 0.18), PS.clunk(), -15, 0.3)
    sfx.add(at("pipes", 0.35), K.whoosh(1.1, 1800, 600, 250), -18, -0.3)      # cold air falling in
    sfx.add(at("rise", 0.15), K.whoosh(1.2, 300, 900, 2200), -18, 0.3)        # warm air rising out
    # the floor: a palm on the earth
    for u in (0.15, 0.3, 0.45):
        sfx.add(at("floor", u), PS.thud(), -24)
    # shelves and food pop in
    a, b, _ = SHOT["shelves"]
    sfx.add(a + 0.05, PS.board_clack(), -16)
    sfx.add(a + 0.2, PS.board_clack(), -18)
    for k in range(10):
        sfx.add(a + 0.45 + k * (b - a - 0.7) / 10, pop(), -20, rng.uniform(-0.4, 0.4))
    # the basket set down, the sprouts creaking out
    sfx.add(at("apples", 0.66), PS.thud(), -14)
    sfx.add(at("sprout", 0.08), K.creak(1.6), -24, -0.2)

    # music: a light build groove, a cool pad underground, a tag on the warning
    beat = 60 / 112
    prog = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7], [164.8, 207.7, 246.9]]
    t, k = 0.3, 0
    while t < SHOT["hot"][0] - 0.1:
        ch = prog[(k // 8) % 4]
        mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.28, 1700), -26, ((k % 3) - 1) * 0.4)
        if k % 2 == 0:
            mus.add(t, PS.kick(), -32)
        if k % 4 == 2:
            mus.add(t, PS.shaker(), -34, 0.3)
        t += beat / 2; k += 1
    mus.add(SHOT["hot"][0], K.pad(SHOT["hot"][1] - SHOT["hot"][0] + 0.2, [110.0, 138.6, 164.8], 900), -22)
    mus.add(SHOT["cool"][0], K.pad(SHOT["apples"][1] - SHOT["cool"][0], [220.0, 277.2, 329.6, 440.0], 1300), -23)
    t = at("sprout", 0.35)
    for fq in (659.3, 0, 523.3, 392.0):
        if fq:
            mus.add(t, PS.pluck(fq, 0.25, 1600), -19, 0.2)
        t += beat / 2
    mus.add(min(t, END - 0.6), PS.mallet(196.0, 1.2), -18)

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
