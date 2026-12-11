"""Music + real sound effects + voiceover for shorts #46-#47 (xt: cats and Christmas trees, yc: the Yule Cat).
Every sound effect is a real recording of the thing it stands for (Freesound CC0, one CC BY 4.0 recording of a tree being
decorated, BigSoundBank room tone). Only the music is synthesized.
usage: mix_xmas.py vo.wav sounds_dir words.json out.wav stems_dir key"""
import sys, math, json, importlib.util, numpy as np, soundfile as sf
from scipy import signal

SR = 48000
KEY = sys.argv[6]
DUR = {'xt': 968, 'yc': 1035}[KEY] / 30
vo_path, snd_dir, words_path, out_path, stems_dir = sys.argv[1:6]
N = int(round(DUR * SR))
rng = np.random.default_rng(7)

def db(x): return 10 ** (x / 20)
def lp(x, f, order=2): b, a = signal.butter(order, f / (SR / 2), 'low'); return signal.lfilter(b, a, x)
def hp(x, f, order=2): b, a = signal.butter(order, f / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def bp(x, lo, hi, order=2): b, a = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
def norm(x): return x / (np.max(np.abs(x)) + 1e-9)
def env_adsr(n, a, d, s, r):
    tt = np.arange(n) / SR
    e = np.where(tt < a, tt / max(a, 1e-6), np.where(tt < a + d, 1 - (1 - s) * (tt - a) / max(d, 1e-6), s))
    return e * np.clip((n / SR - tt) / max(r, 1e-6), 0, 1)
def place(track, clip, t, gain_db=0.0, pan=0.0):
    i = int(round(t * SR)); j0 = max(0, -i); i = max(0, i); n = min(len(clip) - j0, N - i)
    if n <= 0: return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    track[0, i:i + n] += clip[j0:j0 + n] * db(gain_db) * l * 1.414
    track[1, i:i + n] += clip[j0:j0 + n] * db(gain_db) * r * 1.414

# ---------------- real recordings ----------------
_cache = {}
def rec(i, s0, s1, fi=0.004, fo=0.03, rate=1.0):
    """A slice of a recording (BigSoundBank number, or fs<id> for Freesound), mono, 48 kHz, peak-normalized, with short fades."""
    if i not in _cache:
        a, sr = sf.read(f'{snd_dir}/{i}.wav', dtype='float64'); a = a if a.ndim == 1 else a.mean(1)
        if sr != SR: a = signal.resample_poly(a, SR, sr)
        _cache[i] = a
    a = _cache[i]; x = a[int(s0 * SR):int(s1 * SR)].copy()
    if rate != 1.0: x = signal.resample_poly(x, 100, int(round(100 * rate)))
    x = hp(x, 40); n = len(x); f1, f2 = max(1, int(fi * SR)), max(1, int(fo * SR))
    x[:f1] *= np.linspace(0, 1, f1); x[-f2:] *= np.linspace(1, 0, f2)
    return norm(x)

fx = np.zeros((2, N)); amb = np.zeros((2, N))
W = json.load(open(words_path))
C = {}
for w in W:
    k = ''.join(ch for ch in w['w'].lower() if ch.isalpha())
    C.setdefault(k, []).append(w['s'])
def c(k, i=0): return C[k][i]
def place_wrap(track, clip, t, gain_db=0.0, pan=0.0):
    """place a clip; whatever runs past the end wraps round to the start (the loop point)"""
    i = int(round(t * SR)); n1 = min(len(clip), N - i); place(track, clip[:n1], t, gain_db, pan)
    if len(clip) > n1: place(track, clip[n1:], 0.0, gain_db, pan)
def loop_bed(i, s0, gain_db, lowpass=None, fade=0.6):
    """a continuous bed as long as the video whose end crossfades into its start, so the loop has no seam"""
    F = int(fade * SR); x = rec(i, s0, s0 + DUR + fade + 0.05, 0.001, 0.001)[:N + F]
    if lowpass: x = lp(x, lowpass)
    out = x[:N].copy(); r = np.linspace(0, 1, F); out[:F] = x[:F] * r + x[N:N + F] * (1 - r)
    return out * db(gain_db)
def gate(spans, ramp=0.06):
    """a gain curve: 1 inside the (t0, t1) spans, 0 outside, with short ramps"""
    tt = np.arange(N) / SR; g = np.zeros(N)
    for a, b in spans: g = np.maximum(g, np.clip((tt - a) / ramp + 1, 0, 1) * np.clip((b - tt) / ramp, 0, 1))
    return g
END = DUR

def echo(x, delays=(0.16, 0.33, 0.52), gains=(-6, -11, -17), lowpass=(2400, 1500, 900)):
    """a real recording with fading, darker repeats (an echo in a hollow tube)"""
    n = len(x) + int(max(delays) * SR) + 10; y = np.zeros(n); y[:len(x)] += x
    for d, g, f in zip(delays, gains, lowpass): i = int(d * SR); y[i:i + len(x)] += lp(x, f) * db(g)
    return norm(y)
def tile_bed(i, s0, s1, gain_db, lowpass=None, xf=0.4):
    """a bed made by tiling a real segment with equal-power crossfades; the tiles divide the video length exactly,
    so the last tile's tail crossfades into the first tile's head at the loop point"""
    seg_ = rec(i, s0, s1, 0.001, 0.001); F = int(xf * SR)
    if len(seg_) >= N + F:  # long enough: one piece whose overhang crossfades into its own start
        x = seg_[:N + F].copy(); o = x[:N].copy(); o[:F] = x[:F] * np.sin(np.linspace(0, np.pi / 2, F)) + x[N:N + F] * np.cos(np.linspace(0, np.pi / 2, F))
        if lowpass: o = lp(o, lowpass)
        return o * db(gain_db)
    n_t = int(np.ceil(N / (len(seg_) - F))); L2 = N / n_t
    ov = int(len(seg_) - L2); F = min(F, ov); w = np.ones(len(seg_)); w[:F] = np.sin(np.linspace(0, np.pi / 2, F)); w[len(seg_) - F:] = np.cos(np.linspace(0, np.pi / 2, F))
    out = np.zeros(N + len(seg_) + 2)
    for k in range(n_t): st = int(round(k * L2)); x = seg_ * w; x[:max(0, ov - F)] *= 1.0; out[st:st + len(seg_)] += x
    o = out[:N].copy(); rest = out[N:]
    while len(rest): n_ = min(N, len(rest)); o[:n_] += rest[:n_]; rest = rest[n_:]
    if lowpass: o = lp(o, lowpass)
    return o * db(gain_db)

# ---------------- cues (seconds): the shot cuts ----------------
CUTS = {'xt': [2.3, 3.26, 4.95, 7.2, 9.9, 11.9, 13.0, 14.6, 16.1, 18.4, 20.95, 24.5, 26.6, 28.25, 30.15, 31.5],
        'yc': [1.94, 4.18, 5.72, 8.96, 12.14, 13.98, 17.36, 19.34, 21.3, 23.56, 25.9, 27.64, 30.0, 32.44, 34.18]}[KEY]
SW = [('fs719637', 0.0, 0.49), ('fs719636', 0.0, 0.55), ('fs855844', 0.0, 0.62), ('fs352719', 0.0, 0.6), ('fs257713', 0.0, 0.47), ('fs391448', 0.6, 1.4)]
for i, tc in enumerate(CUTS + [DUR]):
    nm, a, b = SW[i % len(SW)]; x = rec(nm, a, b, 0.003, 0.08)
    pk = int(np.argmax(np.abs(x))) / SR
    place_wrap(fx, x, (tc - pk) % DUR if tc < DUR else DUR - pk, -16 - 2 * (i % 2), 0.3 if i % 2 else -0.3)
room = tile_bed('2387', 30.0, 120.0, -27)
def spans(pairs): return gate(pairs, 0.08)
def at_peak(track, clip, t, g=0.0, pan=0.0):
    """place a clip so that its loudest moment lands on t"""
    pk = int(np.argmax(np.abs(clip))) / SR; place_wrap(track, clip, (t - pk) % DUR, g, pan)
def first_onset(i, s0, s1, length, pre=0.02):
    """the first loud attack inside [s0, s1] of a recording, as a clip `length` seconds long"""
    x = rec(i, s0, s1, 0.001, 0.001); e = np.abs(x); k = int(np.argmax(e > 0.5 * e.max())) / SR
    return rec(i, s0 + max(0, k - pre), s0 + k - pre + length, 0.002, 0.05)
def giant(x, rate=0.62, f=900):
    """a real recording slowed and darkened, for something enormous (pitch drops with the speed)"""
    return norm(lp(signal.resample_poly(x, 100, int(round(100 * rate))), f))
if KEY == 'xt':
    living = spans([(0, 20.95), (24.5, 26.6), (28.25, DUR + 1)])
    place(amb, room * living, 0.0)
    place(amb, tile_bed('fs532191', 2.0, 58.0, -25, lowpass=6000) * living, 0.0)                # a fire crackling in the stove
    at_peak(fx, rec('fs850103', 0.3, 2.2, 0.01, 0.2), 2.55, -9, 0.1)                             # "It's hunting": a real cat chattering and trilling
    place(fx, rec('fs863322', 1.9, 4.6, 0.02, 0.3), 5.05, -10, -0.2)                             # baubles: a real tree being decorated
    at_peak(fx, rec('fs863322', 3.3, 3.8, 0.003, 0.15), 6.27, -9, 0.2)                           # the tap: glass on glass
    at_peak(fx, rec('fs850110', 0.0, 1.4, 0.01, 0.2), 8.2, -10, 0.15)                            # a cat chattering at prey
    at_peak(fx, rec('fs498845', 1.7, 2.4, 0.003, 0.2), 12.1, -7)                                 # the pounce: a real cat jumping
    at_peak(fx, rec('fs210886', 0.0, 0.375, 0.001, 0.1), 12.64, -3)                              # a real Christmas tree ball smashing
    place(fx, rec('fs673770', 0.9, 3.4, 0.002, 0.6), 12.66, -12, 0.2)                            # and the pieces skittering
    place(fx, rec('fs538891', 6.0, 7.6, 0.02, 0.2), 13.02, -6, -0.2)                             # climbing: real pine branches shaking
    place(fx, rec('fs538891', 11.2, 12.8, 0.02, 0.3), 13.8, -8, 0.2)
    place(fx, rec('fs538891', 19.0, 20.4, 0.03, 0.5), 14.7, -14)                                 # settling at the top
    at_peak(fx, rec('fs412017', 0.3, 1.5, 0.01, 0.2), 15.5, -12)                                 # a short meow from the top
    place(fx, rec('fs71273', 1.0, 3.2, 0.01, 0.2), 18.9, -11, 0.2)                               # tinsel: real foil crinkling
    place(fx, rec('fs71273', 6.6, 8.0, 0.01, 0.3), 19.9, -13, -0.2)
    place(amb, lp(tile_bed('fs213347', 1.0, 18.0, -17), 500) * spans([(20.95, 24.5)]), 0.0)      # inside the cat: a real purr, muffled
    place(fx, rec('fs345983', 40.0, 42.4, 0.05, 0.3), 24.7, -3)                                  # lapping: a real cat drinking
    place(amb, tile_bed('fs366159', 20.0, 60.0, -15, lowpass=3000) * spans([(26.6, 28.25)]), 0.0) # under the microscope: water
    at_peak(fx, rec('fs863322', 2.0, 2.6, 0.003, 0.2), 30.45, -14, 0.25)                         # glass, high up
elif KEY == 'yc':
    outside = spans([(0, 8.96), (12.14, 17.36), (34.18, DUR + 1)]); inside = spans([(8.96, 12.14), (17.36, 27.64), (32.44, 34.18)])
    place(amb, tile_bed('fs117136', 2.0, 58.0, -17) * outside, 0.0)                              # an Arctic wind
    place(amb, tile_bed('fs448196', 20.0, 120.0, -21, lowpass=2500) * outside, 0.0)             # wind recorded in Iceland
    place(amb, tile_bed('fs117136', 2.0, 58.0, -26, lowpass=500) * inside, 0.0)                 # the same wind through turf walls
    place(amb, room * inside, 0.0)
    place(amb, tile_bed('fs532191', 2.0, 58.0, -23, lowpass=6000) * inside, 0.0)                # a stove fire inside
    step = giant(first_onset('fs543385', 0.1, 0.9, 0.7))                                         # a real heavy step in snow, slowed for a giant
    at_peak(fx, step, 2.79, -3)                                                                  # the paw comes down
    for k, tt in enumerate([6.15, 6.85, 7.55, 8.25]): at_peak(fx, step, tt, -9 - (k % 2), 0.2 if k % 2 else -0.2)   # it prowls past the farm
    growl = giant(rec('fs437971', 0.05, 2.4, 0.01, 0.3), 0.72, 1400)                             # a real cat growling, slowed
    place(fx, growl, 4.45, -7)
    place(fx, growl, 12.3, -5)
    place(fx, giant(rec('fs437971', 0.6, 2.4, 0.01, 0.3), 0.75, 1200), 26.0, -9)
    at_peak(fx, rec('fs242867', 0.0, 0.8, 0.003, 0.2), 13.19, -12, 0.2)                           # the window goes dark: a candle blown out
    at_peak(fx, rec('fs219499', 0.2, 1.0, 0.01, 0.2), 9.3, -15, -0.2)                            # an old door creaks
    at_peak(fx, rec('fs463789', 2.5, 3.2, 0.01, 0.15), 14.7, -9, 0.1)                            # a real mouse squeaking
    at_peak(fx, rec('fs463789', 9.3, 10.0, 0.01, 0.15), 16.1, -10, -0.1)
    place(fx, rec('fs505487', 20.0, 24.2, 0.05, 0.4), 21.35, -3)                                 # real knitting needles
    place(amb, tile_bed('fs121762', 100.0, 140.0, -17) * spans([(27.64, 32.44)]), 0.0)          # a Reykjavík street (Sjafnargata)
# ---------------- music: synthesized ----------------
BAR = DUR / 16
def note(m): return 440 * 2 ** ((m - 69) / 12)
def pizz(f, dur=0.32, bright=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.55 * bright * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 14) + 0.3 * bright * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 22)) * np.exp(-tt * 11) * np.minimum(1, tt / 0.003)
def celesta(f, dur=0.9):
    n = int(dur * SR); tt = np.arange(n) / SR; return (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 6) + 0.15 * np.sin(2 * np.pi * f * 3.01 * tt) * np.exp(-tt * 9)) * np.exp(-tt * 3.2) * np.minimum(1, tt / 0.002)
def pad(chord, dur, bright=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for m in chord: x += sum(np.sin(2 * np.pi * note(m + 12) * h * tt + rng.random() * 6) / h ** 1.7 for h in range(1, 5))
    return lp(x, 1400 * bright) * env_adsr(n, 0.25, 0.2, 0.85, 0.3)
CH = {'xt': [[48, 52, 55], [45, 48, 52], [41, 45, 48], [43, 47, 50]],      # C, Am, F, G: bright and playful
      'yc': [[50, 53, 57], [46, 50, 53], [45, 49, 52], [50, 53, 57]]}[KEY] # Dm, Bb, A, Dm: a dark folk tale
music = np.zeros((2, N))
for b in range(16):
    t0 = b * BAR; ch = CH[b % 4]
    if KEY == 'xt':
        place_wrap(music, pad(ch, BAR, 0.7) * 0.045, t0)
        for k in range(8):
            ts = t0 + k * BAR / 8
            if k in (0, 4): place_wrap(music, pizz(note(ch[0] - 12), 0.5, 0.5) * 0.4, ts)
            if k in (1, 2, 3, 5, 6, 7): place_wrap(music, celesta(note(ch[[0, 1, 2, 2, 1, 0][[1, 2, 3, 5, 6, 7].index(k)]] + 24), 0.8) * 0.085, ts, 0, 0.35 if k % 2 else -0.35)
    else:
        place_wrap(music, pad(ch, BAR * 1.05, 0.45) * 0.08, t0)
        for k in (0, 3, 5): place_wrap(music, pizz(note(ch[0] - 12), 0.8, 0.35) * 0.38, t0 + k * BAR / 8)
        for k in (2, 6): place_wrap(music, celesta(note(ch[k // 3] + 24), 1.6) * 0.07, t0 + k * BAR / 8, 0, 0.3 if k == 2 else -0.3)
music = music / np.max(np.abs(music))

# ---------------- voice ----------------
vo, vsr = sf.read(vo_path, dtype='float32')
if vo.ndim > 1: vo = vo.mean(1)
vo = signal.resample_poly(vo, SR, vsr); vo = vo[:N]; vo = np.pad(vo, (0, N - len(vo)))
vo = hp(vo, 80); vo = vo / np.max(np.abs(vo))
env = np.sqrt(np.maximum(lp(vo ** 2, 15), 0)); env = np.maximum(env, 1e-4); gain = np.minimum(1, (0.25 / env) ** 0.4); vo = vo * gain; vo /= np.max(np.abs(vo))
voice = np.stack([vo, vo])
def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
speech = np.abs(vo) > 0.02
v_rms = rms_db(vo[speech]); m_rms = rms_db(music[0][np.abs(music[0]) > 1e-5])
music *= db(v_rms - m_rms - 15.5)
duck = lp(np.convolve(speech.astype(float), np.ones(int(0.15 * SR)) / int(0.15 * SR), 'same'), 4)
music *= db(-3 * np.clip(duck, 0, 1))
fx_ref = rms_db(fx[0][np.abs(fx[0]) > 1e-3]); fx *= db(v_rms - fx_ref - 7.0)
amb *= db(v_rms - fx_ref - 7.0)
fx *= db(-2.5 * np.clip(duck, 0, 1))
mix = voice + music + fx + amb
mix /= np.max(np.abs(mix)) * 1.05     # no fade at the end: the last sample flows into the first on loop
sf.write(out_path, mix.T, SR, subtype='PCM_24')
for name, x in (('voice', voice), ('music', music), ('fx', fx + amb)): sf.write(f"{stems_dir}/{name}.wav", (x / (np.max(np.abs(x)) + 1e-9) * 0.9).T, SR, subtype='PCM_24')
print('mix written', mix.shape, 'voice rms', round(v_rms, 1), 'bar', round(BAR, 4), 'bpm', round(240 / BAR, 2))
