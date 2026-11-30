"""YouTube Short (1080x1920, ~50 s) cut from the collider video's footage and graphics.

usage:
  python shorts.py voice  MODEL_DIR WORK_DIR
  python shorts.py prep   WORK_DIR FOOTAGE_DIR VIDEOS_JSON
  python shorts.py render WORK_DIR FOOTAGE_DIR GEO_DIR OUT.mp4 [--still i,t;...]
  python shorts.py sound  WORK_DIR OUT.wav

Layout: 16:9 visuals sit in the middle over a blurred copy of themselves; some beats are full-screen
vertical (photo, scale reveal, cost counter). Captions are big, word by word, with the current word in
yellow. The last line ("...filling with water.") cuts straight back to the first, so it loops.
"""
import cairo, json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import render as R
import render2 as R2
from visuals import VIS, SOURCES

VW, VH, FPS = 1080, 1920, 30
YEL = (1.0, 0.76, 0.05)
BLACK = "Inter Display Black"; XB = "Inter Display ExtraBold"; SB = "Inter SemiBold"

# (display text, spoken text or None, [visuals]); a visual is ("main", shot, k) for a main-video visual,
# ("vphoto", src, kb, grade), ("vcompare",), ("vcounter",)
LINES = [
    ("Under this field in Texas, there's a 14-mile tunnel nobody uses.",
     "Under this field in Texas, there's a fourteen-mile tunnel nobody uses.",
     [("vphoto", "ssc_mdl", (0.62, 0.55, 1.0, 0.55, 0.6, 1.25), "cold"), ("main", 3, 0)]),
    ("It was meant to hold the biggest machine ever built.", None, [("main", 5, 0)]),
    ("A 54-mile ring. Three times bigger than CERN's.", "A fifty-four-mile ring. Three times bigger than Cern's.", [("vcompare",)]),
    ("In 1987, Reagan approved it.", "In nineteen eighty-seven, Raygun approved it.", [("main", 25, 0)]),
    ("Ten thousand superconducting magnets.", None, [("main", 21, 1)]),
    ("Protons smashing together at 40 trillion electron volts.", "Protons smashing together at forty trillion electron volts.", [("main", 9, 0)]),
    ("The goal? Find the Higgs boson.", None, [("main", 19, 0)]),
    ("Then the cost exploded.", None, [("vcounter",)]),
    ("In 1991, the Soviet Union collapsed, and the Cold War reason to build it went with it.",
     "In nineteen ninety-one, the Soviet Union collapsed, and the Cold War reason to build it went with it.",
     [("main", 49, 0), ("main", 49, 1)]),
    ("In 1993, Congress killed it. $2 billion, already spent.",
     "In nineteen ninety-three, Congress killed it. Two billion dollars, already spent.", [("main", 35, 0), ("main", 56, 1)]),
    ("19 years later, Europe found the Higgs with a smaller machine.",
     "Nineteen years later, Europe found the Higgs with a smaller machine.", [("main", 63, 0), ("main", 63, 1)]),
    ("And the tunnel? It's still down there. Filling with water.", None,
     [("main", 67, 0), ("vphoto", "ssc_mdl", (0.5, 0.55, 1.3, 0.62, 0.55, 1.0), "cold")]),
]
GAP = 0.14

# ------------------------------------------------------------------ voice
def voice(model_dir, work):
    from kokoro_onnx import Kokoro
    import soundfile as sf
    k = Kokoro(os.path.join(model_dir, "kokoro-v1.0.onnx"), os.path.join(model_dir, "voices-v1.0.bin"))
    os.makedirs(work, exist_ok=True); t = 0.15; out = []
    for i, (disp, spoken, vis) in enumerate(LINES):
        a, sr = k.create(spoken or disp, voice="am_michael", speed=1.1, lang="en-us")
        nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(nz[0] - 400, 0): nz[-1] + 800]
        p = os.path.join(work, f"s_{i:02d}.wav"); sf.write(p, a, sr)
        d = len(a) / sr; out.append(dict(i=i, start=t, vo=d, dur=d + GAP, wav=p)); t += d + GAP
    json.dump(dict(total=t, lines=out), open(os.path.join(work, "short_timing.json"), "w"), indent=1)
    print("total %.1f s" % t)

# ------------------------------------------------------------------ timeline
def beats(timing):
    out = []
    for ln in timing["lines"]:
        vis = LINES[ln["i"]][2]; d = ln["dur"] / len(vis); t0 = ln["start"] if ln["i"] else 0.0
        if ln["i"] == 0: d = (ln["dur"] + ln["start"]) / len(vis)
        for k, v in enumerate(vis):
            out.append(dict(line=ln["i"], k=k, start=t0, dur=d, v=v, key=f"short_{ln['i']:02d}_{k}")); t0 += d
    return out

def words(timing):
    """Approximate word timings: spread each line's voice time over its words by spoken length."""
    out = []
    for ln in timing["lines"]:
        disp = LINES[ln["i"]][0].split()
        def wgt(w):
            base = len(w.strip(".,?!")) + 2
            if any(ch.isdigit() for ch in w): base += 7
            if w.endswith((".", "?", "!")): base += 4
            elif w.endswith(","): base += 2
            return base
        ws = [wgt(w) for w in disp]; tot = sum(ws); t = ln["start"]
        for w, x in zip(disp, ws):
            d = ln["vo"] * x / tot; out.append(dict(w=w, start=t, end=t + d, line=ln["i"])); t += d
    return out

# ------------------------------------------------------------------ prep clips for the short's own durations
def prep(timing, foot, videos_json):
    vids = json.load(open(videos_json))
    for b in beats(timing):
        if b["v"][0] != "main": continue
        v = VIS[b["v"][1]][b["v"][2]]
        if v.get("type") != "clip": continue
        out = os.path.join(foot, "clips", b["key"] + ".mp4")
        if os.path.exists(out): continue
        src = SOURCES[v["src"]]; need = b["dur"] + 0.8
        if "url" in src:
            inp = vids[src["url"]]["url"]; pre = ["-user_agent", "ResearchClient/1.0 (documentary research)"]
            vf = f"fps=30,scale=-2:720,pad=1280:720:(ow-iw)/2:0:black,{R2.GRADE_VF}"
        else:
            inp = os.path.join(foot, src["file"]); pre = []
            vf = f"fps=30,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,{R2.GRADE_VF}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *pre, "-ss", str(v["ss"]), "-i", inp, "-t", f"{need:.2f}", "-vf", vf,
                        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", out], check=True)
        print("clip", b["key"], v["src"])

# ------------------------------------------------------------------ vertical scenes
def font(c, f, s): c.select_font_face(f, 0, 0); c.set_font_size(s)

def outlined(c, s, x, y, size, fill=(1, 1, 1), f=BLACK, ow=14, align="c", alpha=1.0):
    font(c, f, size); w = c.text_extents(s)[4]
    x0 = x - w / 2 if align == "c" else x
    c.move_to(x0 + 5, y + 7); c.text_path(s); c.set_source_rgba(0, 0, 0, .5 * alpha); c.fill()
    c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, alpha); c.set_line_width(ow); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*fill, alpha); c.fill()
    return w

def v_photo(c, t, d, src, kb, grade):
    surf = R2.photo(src, grade)
    R2.draw_kb(c, surf, VW, VH, kb, t / max(d, .01))
    g = cairo.LinearGradient(0, VH * .45, 0, VH); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .6)
    c.set_source(g); c.paint()

def glow_circle(c, cx, cy, r, col, w, f=1.0):
    for ww, a in ((30, .07), (18, .13), (10, .3), (5, .8), (3, 1)):
        c.new_sub_path(); c.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * f)
        c.set_source_rgba(*col, a); c.set_line_width(w * ww / 4); c.stroke()

def v_compare(c, t, d):
    k = math.cos(math.radians(32.40)); sc = 330 / 0.1247
    def pr(lo, la): return 600 + (lo + 96.87) * k * sc, 800 - (la - 32.40) * sc
    c.set_source_rgb(.92, .90, .85); c.paint()
    r = random.Random(5)
    for i in range(60):
        y = r.uniform(0, VH); ph = r.uniform(0, 7); amp = r.uniform(8, 26); c.move_to(-10, y)
        for x in range(0, VW + 20, 16): c.line_to(x, y + amp * math.sin(x / r.uniform(70, 150) + ph))
        c.set_source_rgba(0, 0, 0, .07); c.set_line_width(1); c.stroke()
    for pts in ([(-96.80, 33.2), (-96.82, 32.78), (-96.86, 32.55), (-96.85, 32.39), (-96.95, 32.15), (-97.0, 31.6)],
                [(-97.32, 33.2), (-97.33, 32.75), (-97.1, 32.3), (-97.1, 31.6)]):
        q = [pr(*p) for p in pts]; c.move_to(*q[0]); [c.line_to(*x) for x in q[1:]]
        c.set_source_rgba(.25, .25, .25, .5); c.set_line_width(6); c.stroke()
    for lo, la, lab in ((-96.85, 32.39, "WAXAHACHIE"), (-96.99, 32.48, "MIDLOTHIAN")):
        x, y = pr(lo, la); c.arc(x, y, 10, 0, 2 * math.pi); c.set_source_rgb(.1, .1, .1); c.fill()
        font(c, XB, 30); c.move_to(x + 16, y - 12); c.show_text(lab)
    g = cairo.RadialGradient(540, 960, 200, 540, 960, 1300); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .6)
    c.set_source(g); c.paint()
    cx, cy = pr(-96.87, 32.40); Rr = 0.1247 * sc; f = R.eio(R.p(t, .05, 1.1))
    glow_circle(c, cx, cy, Rr, YEL, 9, f)
    lr = Rr * 26.7 / 87.1; lx, ly = 180, 1190; k2 = R.eo(R.p(t, .9, 1.4))
    if k2 > 0:
        c.arc(lx, ly, lr * k2, 0, 2 * math.pi); c.set_source_rgba(.18, .45, .92, .2); c.fill()
        c.arc(lx, ly, lr * k2, 0, 2 * math.pi); c.set_source_rgb(.18, .45, .92); c.set_line_width(10); c.stroke()
        outlined(c, "CERN's LHC", lx + 20, ly - lr - 30, 46, alpha=k2, ow=10)
    if t > 1.1:
        outlined(c, "54 MILES", cx, cy + 22, 92, YEL, alpha=R.eo(R.p(t, 1.1, 1.4)))
    if t > 1.5:
        s = 1 + .25 * (1 - R.eo(R.p(t, 1.5, 1.8)))
        c.save(); c.translate(540, 370); c.scale(s, s); outlined(c, "3× BIGGER", 0, 0, 150, ow=18); c.restore()

def v_counter(c, t, d):
    c.set_source_rgb(.07, .07, .07); c.paint(); c.set_source(R.textures()["hatch"]); c.paint()
    u = R.eio(R.p(t, .1, d * .9)); val = 4.4 + (11.0 - 4.4) * u; yr = int(round(1987 + 6 * u))
    # rising bars
    for i in range(7):
        h = (4.4 + (11 - 4.4) * (i / 6)) * 70 * R.eo(R.p(t, .1 + i * d * .11, .4 + i * d * .11))
        c.rectangle(110 + i * 128, 1500 - h, 96, h); c.set_source_rgba(*YEL, .25 + .1 * i); c.fill()
    font(c, SB, 40); c.set_source_rgba(1, 1, 1, .85); w = c.text_extents("ESTIMATED COST")[4]; c.move_to(540 - w / 2, 560); c.show_text("ESTIMATED COST")
    shake = (random.Random(int(t * 30)).uniform(-6, 6) if u > .7 else 0)
    c.save(); c.translate(shake, 0)
    outlined(c, f"${val:.1f}B", 500, 820, 200, YEL if u > .5 else (1, 1, 1), ow=20)
    c.restore()
    outlined(c, str(yr), 540, 960, 90, ow=12)
    # red arrow up
    k = max(R.eo(R.p(t, .3, .8)), .01); c.save(); c.translate(930, 600); c.scale(k * .75, k * .75)
    c.move_to(-26, 120); c.line_to(-26, 0); c.line_to(-60, 0); c.line_to(0, -80); c.line_to(60, 0); c.line_to(26, 0); c.line_to(26, 120); c.close_path()
    c.set_source_rgb(1, 1, 1); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(.93, .12, .12); c.fill(); c.restore()

# ------------------------------------------------------------------ composition
S16 = None
def frame16(b, t, T):
    """Render a main-video visual into a 1280x720 surface at local time t."""
    global S16
    if S16 is None: S16 = cairo.ImageSurface(cairo.FORMAT_RGB24, R.W, R.H)
    c = cairo.Context(S16)
    shot, k = b["v"][1], b["v"][2]
    vi = dict(shot=shot, k=k, start=0.0, dur=b["dur"], v=VIS[shot][k], key=b["key"])
    graphic = R2.draw_visual(c, vi, t, T)
    S16.flush()
    if graphic: R2.bloom(S16, .45)
    return S16

def blur_bg(surf16):
    a = np.ndarray((R.H, R.W, 4), np.uint8, buffer=surf16.get_data())
    im = Image.fromarray(a[..., [2, 1, 0]]).resize((160, 90), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    im = im.resize((int(1920 * 16 / 9), 1920), Image.BILINEAR)
    x0 = (im.width - VW) // 2; im = im.crop((x0, 0, x0 + VW, VH))
    arr = (np.asarray(im).astype(np.float32) * .45).astype(np.uint8)
    return R2.to_surface(arr)

def caption(c, ws, T):
    cur = [w for w in ws if w["start"] <= T < w["end"] + 0.05]
    if not cur: return
    w0 = cur[-1]; line_words = [w for w in ws if w["line"] == w0["line"]]
    idx = line_words.index(w0)
    # groups of up to 3 words that break at punctuation
    groups, g = [], []
    for w in line_words:
        g.append(w)
        if len(g) == 3 or w["w"].endswith((".", ",", "?", "!")): groups.append(g); g = []
    if g: groups.append(g)
    grp = next(gr for gr in groups if w0 in gr)
    size = 96; font(c, BLACK, size)
    texts = [w["w"].upper() for w in grp]
    widths = [c.text_extents(s + " ")[4] for s in texts]; total = sum(widths)
    if total > VW - 120: size = int(size * (VW - 120) / total); font(c, BLACK, size); widths = [c.text_extents(s + " ")[4] for s in texts]; total = sum(widths)
    pop = 1 + .12 * (1 - R.eo(R.p(T, grp[0]["start"], grp[0]["start"] + .12)))
    c.save(); c.translate(VW / 2, 1360); c.scale(pop, pop)
    x = -total / 2
    for w, s, ww in zip(grp, texts, widths):
        col = YEL if w is w0 else (1, 1, 1)
        outlined(c, s, x, 0, size, col, ow=16, align="l")
        x += ww
    c.restore()

def draw(c, surf, bl, ws, T, j):
    b = bl[j]; t = T - b["start"]; d = b["dur"]; kind = b["v"][0]
    if kind == "main":
        s16 = frame16(b, t, T)
        c.set_source_surface(blur_bg(s16), 0, 0); c.paint()
        pop = 1 + .04 * (1 - R.eo(R.p(t, 0, .25)))
        fw = VW * 1.0; fh = fw * 9 / 16; y0 = 560
        c.save(); c.translate(VW / 2, y0 + fh / 2); c.scale(pop, pop); c.translate(-VW / 2, -fh / 2)
        c.rectangle(0, 0, fw, fh); c.set_source_rgba(0, 0, 0, .5); c.fill()
        c.scale(fw / R.W, fh / R.H); c.set_source_surface(s16, 0, 0); c.get_source().set_filter(cairo.FILTER_GOOD); c.paint()
        c.restore()
        c.rectangle(0, y0 - 3, VW, 3); c.set_source_rgba(*YEL, .9); c.fill()
        c.rectangle(0, y0 + fh, VW, 3); c.set_source_rgba(*YEL, .9); c.fill()
    elif kind == "vphoto": v_photo(c, t, d, b["v"][1], b["v"][2], b["v"][3])
    elif kind == "vcompare": v_compare(c, t, d)
    elif kind == "vcounter": v_counter(c, t, d)
    # top tag (not on the full-screen graphics)
    if kind in ("main", "vphoto"):
        font(c, XB, 34); lab = "THE $2 BILLION HOLE"; w = c.text_extents(lab)[4]
        c.rectangle(VW / 2 - w / 2 - 22, 250, w + 44, 58); c.set_source_rgb(*YEL); c.fill()
        c.move_to(VW / 2 - w / 2, 292); c.set_source_rgb(.05, .05, .05); c.show_text(lab)
    caption(c, ws, T)
    # flash on cuts between lines
    if b["k"] == 0 and j > 0:
        fl = 1 - R.p(t, 0, .12)
        if fl > 0: c.set_source_rgba(1, 1, 1, .25 * fl); c.paint()
    c.set_source_surface(R.textures()["grain"][int(T * FPS) % 6], 0, 0); c.paint()
    c.set_source_surface(R.textures()["grain"][(int(T * FPS) + 2) % 6], 0, 1200); c.paint()

def render(work, foot, geo, out, still=None):
    R2.FOOT = foot; R.load_geo(geo)
    timing = json.load(open(os.path.join(work, "short_timing.json")))
    bl = beats(timing); ws = words(timing)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, VW, VH); c = cairo.Context(surf)
    if still:
        for item in still.split(";"):
            j, tt = item.split(","); j = int(j); T = bl[j]["start"] + bl[j]["dur"] * float(tt)
            c.set_source_rgb(0, 0, 0); c.paint(); draw(c, surf, bl, ws, T, j); surf.write_to_png(f"{out}_{j:02d}.png")
        return
    total = int(math.ceil(timing["total"] * FPS))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    j = 0
    for fi in range(total):
        T = fi / FPS
        while j + 1 < len(bl) and bl[j + 1]["start"] <= T: j += 1
        c.set_source_rgb(0, 0, 0); c.paint(); draw(c, surf, bl, ws, T, j); surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait(); print("wrote", out, total, "frames")

# ------------------------------------------------------------------ sound
def sound(work, out):
    import soundfile as sf
    from scipy.signal import butter, sosfilt, resample_poly
    SR = 48000; timing = json.load(open(os.path.join(work, "short_timing.json")))
    N = int((timing["total"] + .3) * SR); rng = np.random.default_rng(9); t = np.arange(N) / SR
    lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
    bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
    def add(buf, x, t0, g=1.0):
        i = int(t0 * SR)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(buf) - i)
        if n > 0: buf[i:i + n] += g * x[:n]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    # driving pulse bed: low drone + 8th-note pulse + minor chord swells, all quantised to 100 bpm
    beat = 60 / 100
    music = .5 * np.sin(2 * np.pi * hz(26) * t) + .25 * np.sin(2 * np.pi * hz(38) * t)
    pulse = np.zeros(N); tick = np.sin(2 * np.pi * 55 * np.arange(int(.18 * SR)) / SR) * np.exp(-np.arange(int(.18 * SR)) / SR * 22)
    hat = bp(rng.standard_normal(int(.04 * SR)), 5000, 12000) * np.exp(-np.arange(int(.04 * SR)) / SR * 120)
    b = 0
    while b * beat / 2 < timing["total"]:
        tt = b * beat / 2
        if b % 2 == 0: add(pulse, tick, tt, 1.0)
        add(pulse, hat, tt, .25)
        b += 1
    chords = [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 61]]
    pad = np.zeros(N); seg = beat * 8
    for i in range(int(timing["total"] / seg) + 1):
        tt = np.arange(int(seg * SR)) / SR; env = np.sin(np.pi * tt / seg) ** 1.2
        y = sum(np.sin(2 * np.pi * hz(m) * tt) + .3 * np.sin(4 * np.pi * hz(m) * tt) for m in chords[i % 4]) * env
        add(pad, y, i * seg)
    music = lp(music * .3 + pad * .08, 1600) + pulse * .35
    fx = np.zeros(N)
    def whoosh(sec=.35):
        tt = np.arange(int(sec * SR)) / SR; return bp(rng.standard_normal(len(tt)), 400, 3000) * np.sin(np.pi * tt / sec) ** 2
    def boom():
        tt = np.arange(int(2 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(30 + 60 * np.exp(-tt * 6)) / SR) * np.exp(-tt * 2.2)
    for bb in beats(timing):
        add(fx, whoosh(), bb["start"] - .15, .35)
        kind = bb["v"][0]
        if kind == "vcompare": add(fx, boom(), bb["start"] + 1.5, .7)
        if kind == "vcounter":
            for q in range(14): add(fx, hat * 3, bb["start"] + .1 + q * bb["dur"] * .065, .5)
            add(fx, boom(), bb["start"] + bb["dur"] * .8, .5)
        if bb["v"][0] == "main" and bb["v"][1] == 9: add(fx, boom(), bb["start"] + 1.6, .6)
        if bb["v"][0] == "main" and bb["v"][1] == 56: add(fx, boom(), bb["start"] + .5, .7)
    vo = np.zeros(N)
    for ln in timing["lines"]:
        a, sr = sf.read(ln["wav"]); add(vo, resample_poly(a, SR, sr), ln["start"])
    def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    env = lp(np.abs(vo), 3); env /= env.max(); speech = env > .04
    vo *= 10 ** ((-19 - db(vo[speech])) / 20); music *= 10 ** ((-29 - db(music)) / 20); fx *= 10 ** ((-26 - db(fx[np.abs(fx) > 1e-4])) / 20)
    duck = lp(1 - .5 * np.clip(env * 6, 0, 1), 2)
    mix = np.tanh((vo + music * duck + fx) * 1.4) / 1.4
    sf.write(out, np.stack([mix, mix], 1).astype(np.float32), SR); print("wrote", out)

if __name__ == "__main__":
    m = sys.argv[1]
    if m == "voice": voice(sys.argv[2], sys.argv[3])
    elif m == "prep": prep(json.load(open(os.path.join(sys.argv[2], "short_timing.json"))), sys.argv[3], sys.argv[4]); R2.FOOT = sys.argv[3]
    elif m == "render":
        still = sys.argv[sys.argv.index("--still") + 1] if "--still" in sys.argv else None
        render(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], still)
    elif m == "sound": sound(sys.argv[2], sys.argv[3])
