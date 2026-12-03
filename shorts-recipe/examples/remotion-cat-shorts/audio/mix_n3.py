"""Music + real sound effects + voiceover for shorts #43-#45 (ic: ice, hi: hibernation, mg: mind games).
Every sound effect is a real recording of the thing it stands for: Freesound (CC0, plus two real MRI scanner
recordings under CC BY 4.0), BigSoundBank, and the U.S. National Park Service (public domain). Only the music is synthesized.
usage: mix_n3.py vo.wav sounds_dir words.json out.wav stems_dir key"""
import sys, math, json, importlib.util, numpy as np, soundfile as sf
from scipy import signal

SR = 48000
KEY = sys.argv[6]
DUR = {'ic': 1048, 'hi': 987, 'mg': 1014}[KEY] / 30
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
CUTS = {'ic': [2.0, 4.05, 6.6, 9.95, 12.6, 15.3, 18.95, 22.4, 25.0, 28.0, 30.9, 33.0],
        'hi': [2.1, 4.5, 5.9, 8.4, 11.1, 13.4, 14.5, 16.85, 19.6, 23.1, 25.7, 28.2, 30.6],
        'mg': [1.2, 2.3, 4.3, 6.8, 9.38, 12.3, 15.05, 18.0, 20.3, 22.6, 25.3, 27.0, 28.85, 30.9, 33.0]}[KEY]
SW = [('fs719637', 0.0, 0.49), ('fs719636', 0.0, 0.55), ('fs855844', 0.0, 0.62), ('fs352719', 0.0, 0.6), ('fs257713', 0.0, 0.47), ('fs391448', 0.6, 1.4)]
for i, tc in enumerate(CUTS + [DUR]):
    nm, a, b = SW[i % len(SW)]; x = rec(nm, a, b, 0.003, 0.08)
    pk = int(np.argmax(np.abs(x))) / SR
    place_wrap(fx, x, (tc - pk) % DUR if tc < DUR else DUR - pk, -15 - 2 * (i % 2), 0.3 if i % 2 else -0.3)
room = tile_bed('2387', 30.0, 120.0, -27)
def spans(pairs): return gate(pairs, 0.08)
def at_peak(track, clip, t, g=0.0, pan=0.0):
    """place a clip so that its loudest moment lands on t"""
    pk = int(np.argmax(np.abs(clip))) / SR; place_wrap(track, clip, (t - pk) % DUR, g, pan)
def first_onset(i, s0, s1, length, pre=0.02):
    """the first loud attack inside [s0, s1] of a recording, as a clip `length` seconds long"""
    x = rec(i, s0, s1, 0.001, 0.001); e = np.abs(x); k = int(np.argmax(e > 0.5 * e.max())) / SR
    return rec(i, s0 + max(0, k - pre), s0 + k - pre + length, 0.002, 0.05)
if KEY == 'ic':
    lake = spans([(0, 9.95), (12.6, 15.3), (30.9, DUR + 1)])
    place(amb, tile_bed('fs546871', 2.0, 50.0, -19, lowpass=2200) * lake, 0.0)                  # cold wind over the lake
    place(amb, tile_bed('fs818918', 1.0, 50.0, -17) * lake, 0.0)                                 # a frozen lake (low booms)
    place(amb, tile_bed('fs260707', 30.0, 120.0, -17) * spans([(9.95, 12.6)]), 0.0)              # people skating on a lake
    place(amb, tile_bed('fs779044', 0.5, 18.0, -22, lowpass=5000) * spans([(15.3, 30.9)]), 0.0)  # singing ice, under the molecules
    at_peak(fx, first_onset('fs563745', 0.7, 1.4, 0.5), 33.93, -7)                               # the boot lands on the ice (loop point)
    place_wrap(fx, rec('fs488508', 0.0, 1.1, 0.01, 0.3), 0.85, -9, 0.1)                          # and starts to slide: boots sliding on ice
    place(fx, rec('fs420392', 37.4, 39.9, 0.02, 0.5), 2.05, -9, -0.1)                            # the slip: a long slide on a frozen road
    at_peak(fx, rec('fs675895', 10.45, 12.2, 0.002, 0.3), 3.95, -6)                              # going down: a body falls on hard snow
    for k, (a, tt) in enumerate([(5.7, 8.0), (6.45, 8.55), (8.65, 9.15)]):
        at_peak(fx, rec('fs168712', a, a + 0.55, 0.003, 0.2), tt, -8 + k, [-0.3, 0.2, -0.1][k])   # real ice cracking, spreading from the boot
    place(fx, lp(rec('fs737896', 8.0, 11.5, 0.02, 0.8), 1800), 7.95, -9)                         # the lake answers: a deep fracture
    place(fx, rec('fs593623', 0.3, 3.1, 0.03, 0.4), 10.0, -7, 0.25)                              # a skate blade gliding
    place(fx, rec('fs593623', 3.3, 5.6, 0.03, 0.5), 11.25, -9, -0.25)
    place(fx, rec('fs168712', 14.3, 16.2, 0.02, 0.4), 25.2, -15)                                 # the top layers scramble: tiny crackles
    place(fx, rec('fs168712', 12.0, 13.6, 0.02, 0.4), 28.35, -14)                                # even at -263 degrees
    place(fx, rec('fs262635', 0.0, 1.1, 0.002, 0.2), 30.95, -14, 0.3)                            # a last creak as we surface
elif KEY == 'hi':
    bed = spans([(0, 4.5), (30.6, DUR + 1)])
    place(amb, room * bed, 0.0)
    place(amb, tile_bed('fs546871', 2.0, 50.0, -21, lowpass=900) * bed, 0.0)                     # winter wind outside the window
    place_wrap(fx, rec('fs432997', 0.6, 2.9, 0.2, 0.6), 0.25, -15)                               # someone asleep, snoring softly
    place(fx, rec('fs432997', 4.8, 7.2, 0.2, 0.6), 31.0, -16)
    for k, f in enumerate([2.45, 2.72, 2.99, 3.26, 3.53]):                                      # calendar pages flipping
        clip = first_onset('fs457767', 0.0, 0.7, 0.45) if k % 2 == 0 else first_onset('fs393843', 0.5, 1.3, 0.45)
        place(fx, clip, f + 0.03, -9 + (k % 2), 0.25)
    den = spans([(4.5, 5.9), (11.1, 16.85)])
    place(amb, tile_bed('fs580931', 0.2, 15.4, -20) * den, 0.0)                                  # water dripping in the den
    place(amb, tile_bed('fs546871', 8.0, 56.0, -19, lowpass=1200) * den, 0.0)                    # wind at the mouth of the den
    place(fx, lp(rec('nps_griz_voc', 1.3, 4.3, 0.15, 0.6), 3000), 4.75, -12)                    # a real grizzly breathing (Yellowstone, NPS)
    place(fx, lp(rec('nps_griz_voc', 54.4, 57.3, 0.2, 0.8), 3000), 11.45, -10)                  # the one breath a minute
    place(fx, rec('fs546871', 9.0, 11.0, 0.3, 0.5), 13.4, -12)                                   # months pass: a gust of snow
    # the heart: one real heartbeat on every beat of the on-screen rate (55 bpm slowing to 9), with a monitor blip
    bpm = lambda t: 55 - 46 * (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - 9.25) / 1.0)))
    beats = []; ph = 0.75; t = 4.0
    while t < 14:
        ph += bpm(t) / 60 / 240
        if ph >= 1: ph -= 1; beats.append(t)
        t += 1 / 240
    hb = rec('fs616836', 0.04, 0.6, 0.002, 0.15); blip = first_onset('fs243638', 62.2, 62.7, 0.25)   # a real heartbeat; a real ECG monitor's beep
    for b in beats:
        if 5.9 <= b < 11.1: place(fx, hb, b - 0.02, -6); place(fx, blip, b + 0.01, -17, 0.2)
    place(amb, tile_bed('fs417532', 1.0, 100.0, -14) * spans([(16.85, 23.1)]), 0.0)              # a forest at night
    ship = spans([(23.1, 30.6)])
    place(amb, tile_bed('fs524286', 0.5, 60.0, -15, lowpass=2500) * ship, 0.0)                   # the ship's hum: a real deep ventilation hum
    place(fx, rec('fs131302', 1.35, 1.9, 0.002, 0.15), 25.75, -11, -0.2)                         # a pod's seal: a real pneumatic air release
    for tt in (26.6, 28.1, 29.6): place(fx, blip, tt, -16, -0.2)                                  # slow vital-sign blips in the pod
elif KEY == 'mg':
    desk = spans([(0, 2.3), (4.3, 6.8), (33.0, DUR + 1)])
    place(amb, room * desk, 0.0)
    place_wrap(fx, rec('fs740413', 0.0, 0.9, 0.003, 0.15), 33.7, -12)                             # thumbs on a controller (across the loop)
    at_peak(fx, rec('fs535545', 2.95, 3.7, 0.002, 0.15), 1.1, -9, 0.4)                           # the controller lands: a real game controller dropped
    place(fx, rec('fs502653', 0.3, 1.4, 0.01, 0.2), 1.2, -14, -0.1)                               # typing...
    at_peak(fx, rec('fs390450', 0.7, 1.6, 0.002, 0.2), 2.27, -8, -0.4)                           # ...then the keyboard goes too: a real keyboard slammed down
    coin = rec('fs347174', 0.0, 0.5, 0.001, 0.1)
    for tt in (4.5, 5.45, 6.4): place(fx, coin, tt, -18, 0.2)                                     # the game on the monitor
    for tt in (7.35, 8.3, 9.25, 15.9, 16.85, 17.8, 29.2, 30.15): place(fx, coin, tt, -11, 0.15)   # the avatar collects the orbs
    for tt in (19.2,): place(fx, rec('fs427455', 0.0, 0.12, 0.001, 0.05), tt, -11)               # an older system: stuck at the wall
    mri = spans([(9.38, 15.05), (30.9, 33.0)])
    place(amb, tile_bed('fs708208', 5.0, 160.0, -20) * mri, 0.0)                                  # a scanner room
    place(amb, tile_bed('fs442835', 5.0, 100.0, -15) * mri, 0.0)                                 # a real 1.5 T MRI scanner running a sequence
    place(fx, rec('fs336851', 0.3, 3.3, 0.05, 0.3), 9.38, -14)                                     # a real MRI scanner (UMC Utrecht)
    for k in range(2):                                                                            # a new brain image every 2 s
        place(fx, rec('fs336851', 3.5 + 1.7 * k, 5.2 + 1.7 * k, 0.02, 0.25), 12.38 + 2 * k, -11)
    place(fx, rec('fs336852', 3.0, 5.3, 0.05, 0.5), 30.9, -14)
    place(amb, tile_bed('fs688301', 0.1, 6.6, -16) * spans([(25.3, 27.0)]), 0.0)                  # birds over a park
    place(fx, rec('fs682128', 0.1, 1.7, 0.02, 0.3), 25.35, -12, 0.2)                              # footsteps on the worn path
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
def pluck(f, dur=0.25):
    n = int(dur * SR); tt = np.arange(n) / SR; x = sum(np.sin(2 * np.pi * f * h * tt) / h for h in range(1, 7)) * np.exp(-tt * 16) * np.minimum(1, tt / 0.002)
    return lp(x, 2600)
CH = {'ic': [[45, 48, 52], [41, 45, 48], [48, 52, 55], [43, 47, 50]],       # cold and curious (A minor)
      'hi': [[41, 45, 48], [45, 48, 52], [38, 41, 45], [43, 47, 50]],       # slow and sleepy
      'mg': [[50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 48, 52]]}[KEY]  # a pulse (D minor)
music = np.zeros((2, N))
for b in range(16):
    t0 = b * BAR; ch = CH[b % 4]
    if KEY == 'hi':
        place_wrap(music, pad(ch, BAR * 1.05, 0.5) * 0.09, t0)
        for k in (0, 4): place_wrap(music, pizz(note(ch[0] - 12), 0.9, 0.3) * 0.35, t0 + k * BAR / 8)
        for k in (3, 6): place_wrap(music, celesta(note(ch[k // 3] + 24), 1.4) * 0.08, t0 + k * BAR / 8, 0, 0.3 if k == 3 else -0.3)
    elif KEY == 'ic':
        place_wrap(music, pad(ch, BAR, 0.7) * 0.05, t0)
        for k in range(8):
            ts = t0 + k * BAR / 8
            if k in (0, 3, 6): place_wrap(music, pizz(note(ch[0] - 12), 0.5, 0.4) * 0.4, ts)
            if k in (1, 2, 5, 7): place_wrap(music, celesta(note(ch[[2, 1, 2, 0][[1, 2, 5, 7].index(k)]] + 24), 1.0) * 0.1, ts, 0, 0.35 if k % 2 else -0.35)
    else:
        place_wrap(music, pad(ch, BAR, 0.6) * 0.045, t0)
        for k in range(16):
            ts = t0 + k * BAR / 16
            place_wrap(music, pluck(note(ch[[0, 1, 2, 1][k % 4]] + 12), 0.22) * (0.16 if k % 4 == 0 else 0.1), ts, 0, 0.25 if k % 2 else -0.25)
            if k in (0, 6, 10): place_wrap(music, pizz(note(ch[0] - 12), 0.45, 0.5) * 0.42, ts)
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
