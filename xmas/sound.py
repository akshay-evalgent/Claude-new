"""Sound design for the Christmas lights short, synthesised from scratch (no samples): a winter night
(wind, snow hush), the click of a switch and a sparkle every time a display lights, sleigh bells for
the reindeer, a rising chime as a spiral climbs a tree, a boom when the snowman tops out, thunks as the
arches pop on, a car's lock chirp, and an electrical hum that grows with every display you add. The
score is a festive pizzicato groove that gains a layer with every step of the rivalry, a sting on
"But then...", and a full bell show (the four-note "Shchedryk" ostinato, Leontovych 1916, public
domain) when the lights sync to music. The last plug: a strained whine, crackle, a deep power-down
thunk and silence; then a music box (the opening of "Silent Night", Gruber 1818, public domain) for
the one string still lit.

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
from timeline import SHOT, SHOTS, END, FPS, f, s, w, e, NB_ON, SYNC_T, BLACKOUT  # noqa: E402

_spec = importlib.util.spec_from_file_location("psound", os.path.join(HERE, "..", "pool", "sound.py"))
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
K = PS.K
sec, noise, pink, brown, filt, adsr, expdecay, sine, norm, db, fade, Track = (
    K.sec, K.noise, K.pink, K.brown, K.filt, K.adsr, K.expdecay, K.sine, K.norm, K.db, K.fade, K.Track)
SCRATCH = os.environ["QS_SCRATCH"]
SR, N = K.SR, K.N
rng = np.random.default_rng(29)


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
def bell(fq, dur=0.6, bright=1.0):
    """A small metal bell: inharmonic partials, fast decay."""
    n = sec(dur); x = np.zeros(n)
    for ratio, amp, tau in ((1.0, 1.0, 0.35), (2.76, 0.5 * bright, 0.18), (5.4, 0.25 * bright, 0.09), (8.93, 0.12 * bright, 0.05)):
        x += sine(fq * ratio, dur) * expdecay(n, tau * dur / 0.6) * amp
    return norm(x)


def sparkle(dur=0.5, f0=1800, f1=5200, density=60, rise=True):
    """Many tiny bell plinks rising (or falling) in pitch: lights switching on."""
    x = np.zeros(sec(dur) + sec(0.4))
    k = int(dur * density)
    for i in range(k):
        u = i / max(1, k - 1)
        fq = (f0 + (f1 - f0) * (u if rise else 1 - u)) * rng.uniform(0.92, 1.08)
        b = bell(fq, 0.25, 0.6) * rng.uniform(0.4, 1.0)
        j = sec(u * dur)
        x[j:j + len(b)] += b[: len(x) - j]
    return norm(x)


def switch_click():
    n = sec(0.05)
    return norm(filt(noise(0.05)[:n], "bp", [1500, 6000]) * expdecay(n, 0.004) + sine(900, 0.05) * expdecay(n, 0.006) * 0.4)


def relay():
    """A heavy contactor closing: click plus a low thunk."""
    n = sec(0.3)
    x = switch_click()
    th = sine(70, 0.3, 45) * expdecay(n, 0.05)
    out = np.zeros(n); out[:len(x)] += x; out += th * 0.9
    return norm(out)


def jingle(dur=1.0, rate=11.0):
    """Sleigh bells shaken: clusters of tiny jingle hits."""
    x = np.zeros(sec(dur) + sec(0.3))
    t = 0.0
    while t < dur:
        for _ in range(rng.integers(3, 7)):
            fq = rng.uniform(3800, 7600)
            b = bell(fq, 0.12, 1.4) * rng.uniform(0.3, 1.0)
            j = sec(t + rng.uniform(0, 0.03))
            x[j:j + len(b)] += b[: len(x) - j]
        t += 1.0 / rate * rng.uniform(0.8, 1.2)
    return norm(filt(x, "hp", 2500))


def chirp():
    """A car's lock chirp, twice."""
    x = np.zeros(sec(0.5))
    for t0 in (0.0, 0.2):
        n = sec(0.09)
        c = signal.square(2 * np.pi * np.cumsum(np.linspace(2200, 2600, n)) / SR) * adsr(n, 0.004, 0.02, 0.8, 0.02)
        j = sec(t0); x[j:j + n] += filt(c, "bp", [1500, 5000])
    return norm(x)


def boom():
    n = sec(1.6)
    return norm(sine(55, 1.6, 38) * expdecay(n, 0.45) + filt(brown(1.6)[:n], "lp", 180) * expdecay(n, 0.3) * 0.6)


def thunk(fq=110):
    n = sec(0.25)
    return norm(sine(fq, 0.25, fq * 0.7) * expdecay(n, 0.05) + filt(noise(0.25)[:n], "lp", 900) * expdecay(n, 0.02) * 0.4)


def hum(dur, f0=60.0, f1=60.0, grit=0.3):
    """Mains hum: fundamental and harmonics, a little buzz."""
    n = sec(dur)
    fq = np.linspace(f0, f1, n)
    ph = 2 * np.pi * np.cumsum(fq) / SR
    x = np.sin(ph) + 0.6 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph) + 0.2 * np.sin(5 * ph)
    x += grit * filt(signal.sawtooth(2 * ph), "bp", [200, 1800])
    return x / 2.2


def crackle(dur, rate=40):
    n = sec(dur); x = np.zeros(n)
    idx = rng.integers(0, n, int(dur * rate)); x[idx] = rng.uniform(-1, 1, len(idx))
    return norm(filt(x, "hp", 1200) + filt(np.convolve(x, np.ones(60) / 60, "same"), "bp", [300, 3000]))


def power_down():
    """The transformer gives up: a deep thunk and a falling whine."""
    n = sec(2.4)
    whine = sine(900, 2.4, 60) * expdecay(n, 0.35) * 0.35
    th = sine(48, 2.4, 30) * expdecay(n, 0.5)
    hit = filt(noise(2.4)[:n], "lp", 400) * expdecay(n, 0.08) * 0.8
    return norm(whine + th + hit)


def wind(dur):
    x = filt(pink(dur), "bp", [150, 1200])
    swell = 0.7 + 0.3 * np.sin(np.linspace(0, dur * 0.6, len(x)) + 1.3)
    return norm(x * swell)


def sip():
    n = sec(0.55)
    x = filt(noise(0.55)[:n], "bp", [700, 3000]) * adsr(n, 0.08, 0.2, 0.6, 0.2)
    return norm(x * (0.6 + 0.4 * np.sin(np.linspace(0, 30, n))))


def music_box(fq, dur=1.6):
    n = sec(dur)
    x = sine(fq, dur) * expdecay(n, 0.5) + 0.35 * sine(fq * 3.01, dur) * expdecay(n, 0.12) + 0.15 * sine(fq * 5.4, dur) * expdecay(n, 0.05)
    x[: sec(0.004)] *= np.linspace(0, 1, sec(0.004))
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
    blk = T(f(BLACKOUT))
    plug_in = T(F("plug", 0.6))

    # the winter night
    wd = wind(D)[:N]
    amb.L[:len(wd)] += wd; amb.R[:len(wd)] += np.roll(wd, 900)

    # the neighbour's string: his switch on the battery box, a gentle sparkle
    t_nb = T(f(NB_ON))
    sfx.add(t_nb - 0.03, switch_click(), -14, -0.3)
    sfx.add(t_nb, sparkle(0.35, 2200, 4200, 40), -22, -0.2)
    # your roof: a relay, then the rows sparkling on, bottom to top
    roof_on = T(F("roof", 0.12))
    sfx.add(roof_on - 0.03, relay(), -12)
    sfx.add(roof_on, sparkle(1.4, 1200, 6000, 90), -16)
    # his reindeer: a sparkle and a little jingle
    sfx.add(at("reindeer", 0.32) - 0.03, switch_click(), -16, -0.3)
    sfx.add(at("reindeer", 0.32), sparkle(0.3, 3000, 5000, 40), -20, -0.3)
    sfx.add(at("reindeer", 0.36), jingle(0.6, 9), -24, -0.3)
    # eight reindeer, one plink each, climbing; sleigh bells for the sleigh
    herd_on = F("herd", 0.06)
    for k in range(8):
        sfx.add(T(herd_on + k * 3.2), bell(880 * 2 ** (k / 12 * 2), 0.5, 0.8), -18, -0.5 + k * 0.12)
        sfx.add(T(herd_on + k * 3.2), sparkle(0.15, 3000, 4500, 30), -26)
    sfx.add(T(f(w(3, 0.62))) - 0.03, relay(), -15)
    sfx.add(T(f(w(3, 0.62))), jingle(1.4, 12), -15)
    # his tree: a chime rising with the spiral
    sfx.add(at("tree", 0.3), sparkle(0.6, 900, 4200, 50), -18, -0.2)
    # yours: every tree, the fence, the mailbox (three quick zips)
    for name, u, f0, f1 in (("trees", 0.12, 900, 4500), ("fence", 0.05, 2000, 5000), ("mailbox", 0.12, 2500, 6000)):
        sfx.add(at(name, u) - 0.03, switch_click(), -15)
        sfx.add(at(name, u), sparkle(0.5, f0, f1, 70), -17)
    # the snowman: a long rising sweep, a boom as it tops out
    sm_on = F("snowman", 0.06)
    sfx.add(T(sm_on) - 0.03, relay(), -12)
    sfx.add(T(sm_on), sparkle(1.3, 500, 3500, 80), -15)
    sfx.add(T(sm_on + 34), boom(), -11)
    sfx.add(T(sm_on + 34), sparkle(0.4, 3000, 6000, 50), -18)
    # arches: one thunk, then ten in a run
    sfx.add(at("arch", 0.2), thunk(120), -12)
    sfx.add(at("arch", 0.2), sparkle(0.25, 2500, 4000, 40), -20)
    more = f(w(7, 0.62))
    for k in range(1, 11):
        sfx.add(T(more + (k - 1) * 2.2), thunk(100 + k * 9), -15, (k % 2 - 0.5) * 0.4)
        sfx.add(T(more + (k - 1) * 2.2), bell(1000 * 2 ** (k / 12 * 1.5), 0.3, 0.7), -24)
    # the car: lock chirp, sparkle
    sfx.add(at("car", 0.12), chirp(), -16, 0.2)
    sfx.add(at("car", 0.2), sparkle(0.5, 1500, 5000, 60), -17)
    # the plug: the prongs bite, a fat spark; the hum strains, crackles, and the street dies
    sfx.add(plug_in, switch_click(), -8)
    sfx.add(plug_in, K.zap(0.3), -16)
    sfx.add(blk - 9 / FPS, crackle(9 / FPS + 0.1, 220), -10)
    sfx.add(blk - 0.02, power_down(), -5)
    # the electrical hum: louder with every display, straining after the last plug, gone at the blackout
    steps = [(roof_on, 0.3), (T(herd_on), 0.45), (at("trees", 0.12), 0.55), (T(sm_on), 0.7), (at("arch", 0.2), 0.8),
             (at("car", 0.2), 0.9), (plug_in, 1.4)]
    hm = hum(blk + 0.05, 60, 60)
    gain = np.zeros(len(hm))
    for t0, g in steps:
        gain[sec(t0):] = g
    gain = filt(gain, "lp", 3)
    strain = hum(blk - plug_in + 0.05, 60, 67, 0.8)
    hm[sec(plug_in):sec(plug_in) + len(strain)] = strain[: len(hm) - sec(plug_in)]
    hm *= gain
    hm[-sec(0.02):] *= np.linspace(1, 0, sec(0.02))
    sfx.add(0.0, filt(hm, "lp", 1600), -24)
    # the dark: wind up a little, a sip of cocoa, a tiny ting on the toast
    sfx.add(at("battery", 0.25), sip(), -20, -0.1)
    sfx.add(at("battery", 0.62), bell(2093, 1.2, 0.8), -20)

    # ------------------------------------------------------------------ music
    beat = 0.5                                                      # 120 bpm (the light show's beat)
    prog = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    but = s(2)
    sync0, sync1 = SYNC_T
    show_end = SHOT["bulbs"][1]

    def layer_gain(t):
        g = -30
        for t0, add in ((roof_on, 3), (T(herd_on), 2), (at("trees", 0.12), 2), (T(sm_on), 2), (at("arch", 0.2), 2)):
            if t >= t0:
                g += add
        return g
    t, k = t_nb + 0.1, 0
    while t < sync0 - 0.06:
        if not (but - 0.05 < t < but + 0.6):
            g = layer_gain(t)
            ch = prog[(k // 8) % 4]
            mus.add(t, PS.pluck(ch[k % 3] * (2 if k % 4 == 3 else 1), 0.3, 2200), g, ((k % 3) - 1) * 0.4)
            if k % 2 == 0 and t > roof_on:
                mus.add(t, PS.kick(), g - 5)
            if t > T(herd_on):
                mus.add(t, jingle(0.12, 30), g - 9, 0.4 if k % 2 else -0.4)
            if t > T(sm_on) and k % 4 == 0:
                mus.add(t, PS.mallet(ch[0] * 2, 0.5), g - 4)
        t += beat / 2; k += 1
    mus.add(but - 0.03, PS.sting(), -16)
    # the show: the four-note ostinato on bells over a pumping bass, loud, through "fifty thousand bulbs"
    motif = [(466.2, 1.0), (440.0, 0.5), (466.2, 0.5), (392.0, 1.0)]   # Bb A Bb G, in 3/4
    t = sync0 - 0.02
    bar = 0
    while t < show_end - 0.1:
        tt = t
        for fq, ln in motif:
            if tt < show_end - 0.05:
                mus.add(tt, bell(fq * 2, 0.6, 0.9), -12)
                mus.add(tt, PS.pluck(fq, 0.4, 3000), -16)
            tt += ln * beat / 1.5
        mus.add(t, PS.kick(), -12)
        mus.add(t, sine(98.0 if bar % 2 == 0 else 87.3, 0.9) * expdecay(sec(0.9), 0.35), -14)
        mus.add(t, jingle(0.9, 16), -18)
        t += 3 * beat / 1.5; bar += 1
    # the plug: the music holds its breath (one high string note), stopped dead by the blackout
    n_hold = sec(blk - show_end)
    hold = sine(1174.7, blk - show_end) * np.linspace(0.2, 1.0, n_hold) * (1 + 0.15 * np.sin(np.linspace(0, 40, n_hold)))
    mus.add(show_end, filt(hold, "lp", 3000), -28)
    # one string still lit: a music box, the opening of "Silent Night"
    t = w(12, 0.55)
    q = 0.42
    for fq, ln in ((392.0, 1.5), (440.0, 0.5), (392.0, 1.0), (329.6, 3.0), (392.0, 1.5), (440.0, 0.5), (392.0, 1.0), (329.6, 3.0)):
        if t < END + 0.2:
            mus.add(t, music_box(fq * 2, 1.8), -19, 0.15)
        t += ln * q

    env = filt(np.abs(vo), "lp", 6)
    env = np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    duck = db(-7) ** env
    sduck = db(-3) ** env
    L = vo * db(-1) + (amb.L * db(-26) + mus.L) * duck + sfx.L * sduck
    R = vo * db(-1) + (amb.R * db(-26) + mus.R) * duck + sfx.R * sduck
    st = np.stack([L, R], 1)
    st = st / max(1.0, np.abs(st).max() / 0.97)
    sf.write(os.path.join(SCRATCH, "mix.wav"), st.astype(np.float32), SR)
    print("wrote mix.wav", round(N / SR, 2), "s")


if __name__ == "__main__":
    build()
