"""Sound design for "How A Pile Of Snow Becomes A Shelter", synthesised from scratch (no samples) with
the shared toolkits (../lightning/sound.py as K, ../pool/sound.py as PS), the same way as
../doghouse/sound.py: a howling blizzard outside that becomes a muffled hush in the cutaways, shovel
crunches, sticks pushed into packed snow, scraping inside, a match strike for the candle and a drip at
the end, over a light build groove. Mixed under the narration with ducking.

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
rng = np.random.default_rng(17)


def at(name, u):
    a, b = f(SHOT[name][0]), f(SHOT[name][1]) - 1
    return (a + (b - a) * u - 1) / FPS


def blizzard(dur):
    """Gusting wind: band noise whose level and pitch swell slowly, with a whistle on top."""
    n = sec(dur); t = np.arange(n) / SR
    gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t) * np.sin(2 * np.pi * 0.31 * t + 1.0)
    body = filt(noise(dur), "bp", [250, 1800]) * gust
    low = filt(brown(dur), "lp", 160) * 0.8
    whistle = K.sweep_bp(noise(dur), 900, 1500, q=12.0) * 0.4 * (gust > 0.75)
    return norm(body + low + whistle)


def snow_crunch():
    n = sec(0.35)
    return norm(K.clicks(0.35, 900, [1200, 7000]) * expdecay(n, 0.08) + filt(noise(0.35), "bp", [300, 2500]) * expdecay(n, 0.05) * 0.6)


def scrape(dur=0.5):
    n = sec(dur)
    return norm(filt(noise(dur), "bp", [700, 4000]) * adsr(n, 0.04, dur * 0.6, 0.6, dur * 0.3))


def match():
    """A match strike: scratch, flare, then the soft hiss of the flame."""
    n = sec(1.2)
    scratch = filt(noise(1.2), "bp", [2000, 8000]) * adsr(n, 0.005, 0.12, 0.0)
    flare = filt(noise(1.2), "bp", [300, 3000]) * expdecay(n, 0.25, 0.08) * 0.8
    return norm(scratch + flare)


def build():
    vo, vsr = sf.read(os.path.join(SCRATCH, "vo.wav"))
    if vo.ndim > 1:
        vo = vo.mean(1)
    if vsr != SR:
        vo = signal.resample_poly(vo, SR, vsr)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    amb, sfx, mus = Track(), Track(), Track()
    D = END + 0.3

    storm = blizzard(D)[:N]
    inside = norm(filt(storm, "lp", 350) * 0.6 + PS.room_tone(D)[:N] * 0.4)
    for name, t0, t1, v in SHOTS:
        i0, i1 = sec(t0), min(N, sec(t1))
        bed = storm if v == "ext" else inside
        g = 1.4 if name in ("storm", "outside") else (1.0 if v == "ext" else 0.5)
        seg = fade(bed[i0:i1], 0.015, 0.015) * g
        amb.L[i0:i1] += seg; amb.R[i0:i1] += seg

    # shovelling: a crunch on every bite, a soft thump as it lands on the pile
    for name in ("pile", "mound"):
        a, b, _ = SHOT[name]
        tt = a + 0.05
        while tt < b - 0.1:
            sfx.add(tt, snow_crunch(), -14, 0.2); sfx.add(tt + 0.22, PS.thud(), -24, -0.2); tt += 12 / FPS
    # sticks pushed in
    a, b, _ = SHOT["sticks"]
    for k in range(9):
        sfx.add(a + 0.15 + k * (b - a - 0.3) / 9, scrape(0.25), -20, 0.3)
    # digging the tunnel, scraping inside, the bench, the vent pushing through
    for name, step, g in (("tunnel", 9, -15), ("hollow", 8, -18), ("hit", 8, -18), ("bench", 10, -20)):
        a, b, _ = SHOT[name]
        tt = a + 0.05
        while tt < b - 0.15:
            sfx.add(tt, scrape(0.35) if name != "tunnel" else snow_crunch(), g, rng.uniform(-0.3, 0.3)); tt += step / FPS
    sfx.add(at("hit", 0.55), PS.click(), -12)                       # the stick: stop
    sfx.add(at("vent", 0.55), snow_crunch(), -12)
    sfx.add(at("vent", 0.6), K.whoosh(0.5, 400, 1500, 300), -26)   # a breath of outside air
    sfx.add(at("door", 0.2), scrape(0.7), -16)
    sfx.add(at("door", 0.75), PS.thud(), -14)                       # pack in the doorway: the wind drops
    sfx.add(at("candle", 0.4), match(), -12)
    sfx.add(at("melt", 0.58), K.drip(), -8)

    # music: a light build groove, a hush for the payoff, a tag on the warning
    beat = 60 / 110
    prog = [[196.0, 246.9, 293.7], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    t, k = 0.3, 0
    while t < SHOT["outside"][0] - 0.1:
        ch = prog[(k // 8) % 4]
        mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.28, 1600), -26, ((k % 3) - 1) * 0.4)
        if k % 2 == 0:
            mus.add(t, PS.kick(), -32)
        t += beat / 2; k += 1
    mus.add(SHOT["outside"][0], K.pad(SHOT["outside"][1] - SHOT["outside"][0] + 0.2, [65.4, 98.0, 155.6], 500), -21)
    mus.add(SHOT["inside"][0], K.pad(SHOT["candle"][1] - SHOT["inside"][0], [196.0, 246.9, 293.7, 392.0], 1400), -22)
    t = at("melt", 0.62)
    for fq in (523.3, 0, 392.0, 329.6):
        if fq:
            mus.add(t, PS.pluck(fq, 0.25, 1600), -19, 0.2)
        t += beat / 2
    mus.add(min(t, END - 0.6), PS.mallet(196.0, 1.2), -18)

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-4) ** env
    L = vo * db(-1) + (amb.L * db(-22) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-22) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
