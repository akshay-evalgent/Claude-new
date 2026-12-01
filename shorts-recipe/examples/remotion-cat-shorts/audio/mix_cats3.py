"""Music + real sound effects + voiceover for the Remotion cat shorts (dn, fx, bx, tg, hb, pp).
Every sound effect is a real CC0 recording (Freesound, BigSoundBank); only the music is synthesized.
usage: mix_cats3.py vo.wav sounds_dir words.json out.wav stems_dir key"""
import sys, math, json, importlib.util, numpy as np, soundfile as sf
from scipy import signal

SR = 48000
KEY = sys.argv[6]
DUR = {'dn': 893, 'fx': 962, 'bx': 1012, 'tg': 995, 'hb': 936, 'pp': 1057}[KEY] / 30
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

# ---------------- cues (seconds): shot cuts follow the narration ----------------
CUTS = {'dn': [2.55, 4.2, 5.4, 6.95, 9.4, 11.0, 13.1, 14.65, 16.85, 19.2, 20.3, 21.95, 23.85, 25.95, 28.3, 29.05],
        'fx': [2.05, 3.8, 5.7, 7.2, 8.75, 10.45, 12.1, 13.8, 15.35, 16.4, 18.3, 19.8, 21.9, 24.35, 26.05, 28.5, 30.85],
        'bx': [1.75, 3.9, 6.0, 8.45, 10.15, 13.6, 16.75, 19.75, 22.25, 23.95, 27.4, 29.3, 31.3, 32.9],
        'tg': [2.98, 4.42, 5.52, 8.1, 11.05, 12.02, 14.13, 16.65, 18.7, 21.87, 25.35, 27.7, 29.5, 31.65],
        'hb': [2.9, 4.25, 5.75, 8.15, 10.9, 13.85, 17.35, 19.75, 21.95, 23.9, 26.35, 27.45, 30.05],
        'pp': [2.55, 5.2, 8.15, 11.5, 13.5, 15.65, 17.65, 19.45, 22.45, 25.65, 28.95, 31.7, 32.45]}[KEY]
# a real swish (bamboo, a stick, a coat hanger, a shirt) on every cut, the fast ones louder
SW = [('fs719637', 0.0, 0.49), ('fs719636', 0.0, 0.55), ('fs855844', 0.0, 0.62), ('fs352719', 0.0, 0.6), ('fs257713', 0.0, 0.47), ('fs391448', 0.6, 1.4)]
for i, tc in enumerate(CUTS + [DUR]):
    nm, a, b = SW[i % len(SW)]; x = rec(nm, a, b, 0.003, 0.08)
    pk = int(np.argmax(np.abs(x))) / SR
    place_wrap(fx, x, (tc - pk) % DUR if tc < DUR else DUR - pk, -14 - 2 * (i % 2), 0.3 if i % 2 else -0.3)
room = tile_bed('2387', 30.0, 120.0, -27)
def spans(pairs): return gate(pairs, 0.08)
if KEY == 'dn':
    cold = [(0, 19.2), (25.95, DUR + 1)]
    place(amb, room, 0.0)
    place(amb, tile_bed('fs627793', 10.0, 120.0, -16, lowpass=1800) * spans(cold), 0.0)        # wind gusting at an old window
    place(amb, tile_bed('fs157778', 5.0, 120.0, -15) * spans([(21.95, 25.95)]), 0.0)            # a summer garden
    place(fx, rec('fs271010', 0.0, 0.6), 2.55, -9); place(fx, rec('fs271010', 0.0, 0.6), 11.0, -10); place(fx, rec('fs271010', 0.0, 0.6), 23.85, -10)   # thermal camera shutter
    place(fx, rec('fs626659', 2.0, 3.4, 0.01, 0.1), 4.45, -12, 0.3)                              # thermostat dial clicks
    place(fx, rec('fs626659', 5.0, 6.2, 0.01, 0.1), 19.3, -11, 0.3); place(fx, rec('fs626659', 9.0, 9.8, 0.01, 0.1), 28.35, -11, 0.3)
    place(fx, rec('fs112846', 1.0, 4.0, 0.2, 0.8), 19.7, -15, -0.2)                               # the boiler fires up
    place(fx, rec('fs801960', 20.0, 26.0, 0.4, 0.6), 13.1, -12, 0.0)                              # a cat breathing as it sleeps
    place(fx, rec('fs502051', 2.0, 4.8, 0.3, 0.5), 5.4, -17, 0.0); place(fx, rec('fs502051', 6.0, 8.6, 0.3, 0.5), 20.3, -15, 0.0)
    place_wrap(fx, rec('fs502051', 10.0, 13.2, 0.3, 0.6), 29.1, -18, 0.0)                         # purring across the loop point
elif KEY == 'fx':
    place(amb, room * spans([(0, 5.7), (13.8, 16.4), (18.3, 19.8), (30.85, DUR + 1)]), 0.0)
    place(amb, tile_bed('fs261473', 5.0, 70.0, -15) * spans([(24.35, 30.85)]), 0.0)                 # a street by day
    place(fx, rec('fs429129', 0.0, 1.2, 0.002, 0.1), 2.15, -9, 0.2)                                 # sneakers dropped on the floor
    place(fx, rec('fs848385', 0.0, 1.8, 0.02, 0.2), 2.4, -8, -0.1); place(fx, rec('fs848385', 2.0, 3.6, 0.02, 0.2), 3.85, -10, 0.1)   # sniffing
    place(fx, rec('fs801960', 40.0, 42.5, 0.2, 0.4), 13.9, -9); place(fx, rec('fs801960', 60.0, 61.6, 0.2, 0.4), 18.4, -11)          # breathing through the open mouth
    place(fx, rec('fs848385', 2.6, 4.2, 0.02, 0.2), 16.45, -12)                                     # the scent drawn in
    place(fx, rec('fs439280', 12.0, 14.2, 0.05, 0.5), 19.9, -7, 0.1)                                 # a real tiger, growling
    place(fx, rec('fs471903', 3.0, 5.6, 0.05, 0.3), 26.1, -10, 0.0)                                  # newspaper pages
    place_wrap(fx, rec('fs848385', 0.3, 1.9, 0.02, 0.2), 31.0, -10)
elif KEY == 'tg':
    place(amb, room, 0.0)
    place(fx, rec('fs467080', 1.5, 3.0, 0.01, 0.2), 0.05, -13)                                        # a lick, over the hooks
    place(fx, rec('fs511967', 0.0, 1.45, 0.005, 0.1), 3.05, -15, 0.2)                                 # a ticking clock under the counter
    for k, tt in enumerate([9.95, 12.35, 12.8, 13.3]): place(fx, rec('fs257349', [0.9, 2.1, 3.4, 4.6][k], [1.5, 2.7, 4.0, 5.2][k], 0.002, 0.15), tt, -12 - 2 * (k > 0), [0, -0.3, 0.3, 0][k])   # drops: the scoops fill
    place(fx, rec('fs844503', 12.6, 13.8, 0.02, 0.2), 11.05, -9)                                      # the cat licks its paw
    place(fx, rec('fs844503', 13.8, 16.4, 0.05, 0.3), 14.15, -11, 0.1)                                # the tongue rakes through fur
    place(fx, rec('fs257349', 5.6, 7.0, 0.002, 0.2), 16.85, -15)                                      # spit left on the skin
    place(fx, rec('fs467080', 3.0, 6.0, 0.05, 0.3), 18.8, -14, -0.1)
    place(fx, rec('fs213347', 4.0, 7.4, 0.2, 0.4), 21.9, -10)                                         # purring and licking
    place(fx, rec('fs511967', 1.5, 2.9, 0.005, 0.1), 23.05, -17, -0.2)                                # "a quarter of their waking hours"
    place(fx, rec('fs271010', 0.0, 0.6), 25.4, -10)                                                   # thermal camera
    place(fx, rec('fs213347', 9.0, 12.0, 0.2, 0.4), 25.6, -18)
    place(fx, rec('fs467080', 6.0, 8.2, 0.05, 0.3), 29.6, -11, 0.1)                                   # licking the hand
    place(fx, rec('fs461180', 0.0, 2.0, 0.01, 0.3), 30.5, -11)
    place(fx, rec('fs764684', 0.9, 2.2, 0.01, 0.3), 31.55, -11)                                       # sandpaper
    place_wrap(fx, rec('fs502051', 9.0, 12.0, 0.3, 0.6), 32.3, -18)                                   # purring across the loop point
elif KEY == 'hb':
    place(amb, room * spans([(0, 2.9), (4.25, 10.9), (13.85, 17.35), (19.75, 23.9), (26.35, DUR + 1)]), 0.0)
    place(amb, room * spans([(2.9, 4.25), (10.9, 13.85), (17.35, 19.75), (23.9, 26.35)]) * db(-8), 0.0)      # scent vision: quieter
    place(fx, rec('fs843098', 5.0, 8.2, 0.2, 0.4), 0.0, -14)                                         # purring as it bunts
    for tt in [0.4, 1.9, 4.1, 8.9, 26.55]: place(fx, rec('fs843665', 0.0, 0.6, 0.01, 0.15), tt, -10, 0.15)   # fur rubbing on the hand
    for tt in [2.92, 10.92]: place(fx, rec('fs423512', 0.0, 0.3, 0.002, 0.1), tt, -12, -0.2)          # a light switch: "if you could see it"
    place(fx, rec('fs850104', 0.0, 1.0, 0.01, 0.15), 4.35, -11)                                       # a trill
    place(fx, rec('fs843098', 20.0, 23.0, 0.2, 0.4), 8.2, -16)
    place(fx, rec('fs200336', 1.0, 2.6, 0.02, 0.3), 13.95, -11, 0.2)                                  # two cats: a trill and purring
    place(fx, rec('fs843098', 40.0, 43.4, 0.3, 0.4), 14.0, -15, -0.2)
    place(fx, rec('fs843665', 0.0, 0.6, 0.01, 0.15), 20.85, -7)                                       # the headbutt into the lens
    place(fx, rec('fs668825', 0.0, 0.86, 0.01, 0.15), 21.15, -11)                                     # a trill: "you're one of us"
    place(fx, rec('fs843098', 50.0, 52.0, 0.3, 0.3), 22.0, -14)                                       # purring: trust
    place(fx, rec('fs832062', 3.0, 5.8, 0.2, 0.4), 23.95, -11)                                        # hands washed under a tap
    place(fx, rec('fs637486', 0.0, 1.7, 0.005, 0.2), 27.5, -9, 0.3)                                   # the front door and keys
    place(fx, rec('fs855106', 0.4, 3.0, 0.02, 0.3), 28.0, -10, -0.2)                                  # paws running on the floor
    place_wrap(fx, rec('fs843098', 60.0, 62.6, 0.4, 0.6), 29.9, -15)                                  # purring across the loop point
elif KEY == 'pp':
    place(amb, room * spans([(0, 2.55), (32.45, DUR + 1)]), 0.0)
    place(amb, room * spans([(8.15, 15.65)]) * db(-6), 0.0)                                            # the studio: hushed
    place(amb, tile_bed('fs659927', 20.0, 140.0, -14) * spans([(2.55, 5.2), (17.65, 32.45)]), 0.0)      # a garden by day: birds
    place(amb, tile_bed('fs436528', 1.0, 50.0, -16) * spans([(5.2, 8.15), (15.65, 17.65)]), 0.0)       # night: crickets
    place(fx, rec('fs502051', 1.0, 3.6, 0.3, 0.5), 0.0, -17)
    place(fx, rec('fs364712', 0.0, 2.0, 0.05, 0.3), 19.6, -12, 0.2)                                   # stalking in the grass
    place(fx, rec('fs364712', 2.6, 4.4, 0.05, 0.3), 22.6, -13, -0.2)
    place(fx, rec('fs525268', 0.0, 1.5, 0.01, 0.3), 24.75, -8)                                         # the pounce
    place(fx, rec('fs496131', 5.5, 8.6, 0.1, 0.5), 29.5, -9, 0.1)                                     # a real tiger growling
    place_wrap(fx, rec('fs502051', 9.0, 12.0, 0.3, 0.6), 33.4, -17)                                   # purring across the loop point
elif KEY == 'bx':
    place(amb, room * spans([(0, 23.95), (27.4, DUR + 1)]), 0.0)
    place(amb, tile_bed('fs22973', 0.5, 9.0, -17) * spans([(23.95, 27.4)]), 0.0)                    # a shelter: cats and dogs
    for k, tt in enumerate([6.3, 6.85, 7.4]): place(fx, rec('fs471903', 1.0 + 2 * k, 1.7 + 2 * k, 0.01, 0.15), tt, -10, [-0.3, 0, 0.3][k])   # paper shapes laid down
    place(fx, rec('fs742620', 0.0, 1.6, 0.01, 0.2), 16.8, -11, 0.2)                                  # tape on the floor
    place(fx, rec('fs502051', 1.0, 3.6, 0.3, 0.5), 0.2, -17); place(fx, rec('fs502051', 5.0, 8.0, 0.3, 0.5), 13.7, -16)
    place(fx, rec('fs334215', 0.0, 2.0, 0.01, 0.2), 19.8, -10, 0.1)                                 # the cat shifts in the box
    place(fx, rec('fs440866', 0.4, 2.6, 0.02, 0.4), 22.45, -9, -0.4)                                 # something big outside: a big dog
    place(fx, rec('fs465450', 0.0, 0.8, 0.002, 0.2), 23.1, -10, 0.0)                                  # the cat ducks, the box knocks
    place(fx, rec('fs271010', 0.0, 0.6), 27.45, -10)                                                 # thermal camera
    place(fx, rec('fs459447', 0.0, 1.8, 0.01, 0.2), 29.4, -11, 0.2)                                 # cardboard flaps
    place(fx, rec('fs466211', 0.0, 1.7, 0.01, 0.2), 31.4, -11, -0.2)                                # packing tape (the box it came in)
    place(fx, rec('fs418160', 0.2, 2.6, 0.05, 0.4), 32.0, -14)
    place_wrap(fx, rec('fs502051', 9.0, 12.0, 0.3, 0.6), 32.95, -17)
desert_sp = []
# ---------------- music: cosy and a little sly; sparse in the desert ----------------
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
COSY = {'dn': [[48, 52, 55], [45, 48, 52], [41, 45, 48], [43, 47, 50]], 'fx': [[50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 49, 52]], 'bx': [[48, 52, 55], [41, 45, 48], [45, 48, 52], [43, 47, 50]],
        'tg': [[45, 48, 52], [41, 45, 48], [43, 47, 50], [40, 44, 47]], 'hb': [[48, 52, 55], [43, 47, 50], [45, 48, 52], [41, 45, 48]], 'pp': [[50, 53, 57], [46, 50, 53], [45, 48, 52], [43, 46, 50]]}[KEY]   # gentle, curious
def style(t):
    for a, b in desert_sp:
        if a <= t < b: return 'desert'
    return 'cosy'
music = np.zeros((2, N))
for b in range(16):
    t0 = b * BAR; ch = COSY[b % 4]
    for k in range(8):
        ts = t0 + k * BAR / 8; st = style(ts + 0.01)
        if st == 'cosy':
            if k in (0, 3, 6): place_wrap(music, pizz(note(ch[0] - 12), 0.5, 0.4) * 0.4, ts)
            if k in (2, 5, 7): place_wrap(music, celesta(note(ch[[1, 2, 1][(k - 2) // 3 if k < 7 else 2]] + 24), 1.0) * 0.11, ts, 0, 0.3 if k == 2 else -0.3)
            if k == 0: place_wrap(music, pad(ch, BAR, 0.6) * 0.05, ts)
        else:
            if k in (0, 4): place_wrap(music, pizz(note(ch[0] - 24), 0.9, 0.25) * 0.5, ts)
            if k == 0: place_wrap(music, pad(ch, BAR, 0.4) * 0.08, ts)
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
