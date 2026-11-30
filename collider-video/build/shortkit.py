"""Reusable fast-cut YouTube Shorts engine (1080x1920): story data in, finished Short out.

usage:
  python shortkit.py voice  STORY MODEL_DIR WORK
  python shortkit.py prep   STORY WORK ASSET_DIR
  python shortkit.py render STORY WORK ASSET_DIR GEO_DIR OUT.mp4 [--still "j,t;..."]
  python shortkit.py sound  STORY WORK OUT.wav

A story (stories.py) is a list of narration lines, each with 1-2 scenes. Every scene runs under a camera
move with a kick at its start; cuts are motion-blurred whips or zoom-throughs; captions are word by word.
On-screen text (texts / stamp) is drawn after the camera so it never gets cropped by a push-in.
"""
import cairo, json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import render as R
import render2 as R2
import shorts as SH
import shorts2 as K2
from stories import STORIES

VW, VH, FPS = 1080, 1920, 30
YEL = (1.0, 0.76, 0.05); RED = (0.93, 0.12, 0.12); ICE = (.62, .88, 1.0); WHITE = (1, 1, 1)
COL = {"y": YEL, "r": RED, "w": WHITE, "i": ICE, "g": (.45, .95, .45)}
BLACK, XB, SB = "Inter Display Black", "Inter Display ExtraBold", "Inter SemiBold"
eo, eio, p, lerp = R.eo, R.eio, R.p, R.lerp
outlined = SH.outlined
ASSETS = None; STORY = None

# ------------------------------------------------------------------ timeline
def voice(story, model_dir, work):
    from kokoro_onnx import Kokoro
    import soundfile as sf
    k = Kokoro(os.path.join(model_dir, "kokoro-v1.0.onnx"), os.path.join(model_dir, "voices-v1.0.bin"))
    os.makedirs(work, exist_ok=True); t = 0.1; out = []
    for i, (disp, spoken, _) in enumerate(STORIES[story]["lines"]):
        a, sr = k.create(spoken or disp, voice="am_michael", speed=1.15, lang="en-us")
        nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(nz[0] - 300, 0): nz[-1] + 600]
        pth = os.path.join(work, f"v_{i:02d}.wav"); sf.write(pth, a, sr)
        d = len(a) / sr; out.append(dict(i=i, start=t, vo=d, dur=d + .08, wav=pth)); t += d + .08
    json.dump(dict(total=t, lines=out), open(os.path.join(work, "timing.json"), "w"), indent=1)
    print(story, "total %.1f s" % t)

def scenes(story, timing):
    out = []; n = 0
    for ln in timing["lines"]:
        vis = STORIES[story]["lines"][ln["i"]][2]; t0 = 0.0 if ln["i"] == 0 else ln["start"]
        dtot = ln["dur"] + (ln["start"] if ln["i"] == 0 else 0)
        ws = [v.get("w", 1.0) for v in vis]
        for k, v in enumerate(vis):
            d = dtot * ws[k] / sum(ws)
            out.append(dict(n=n, line=ln["i"], name=v["s"], cam=v.get("cam", "push"), prm=v, start=t0, dur=d)); t0 += d; n += 1
    return out

def words(story, timing):
    saved = SH.LINES; SH.LINES = STORIES[story]["lines"]
    try: return SH.words(timing)
    finally: SH.LINES = saved

# ------------------------------------------------------------------ clips
def prep(story, work, adir):
    os.makedirs(os.path.join(adir, "clips"), exist_ok=True)
    timing = json.load(open(os.path.join(work, "timing.json")))
    vids = json.load(open(os.path.join(adir, "videos.json"))) if os.path.exists(os.path.join(adir, "videos.json")) else {}
    for sc in scenes(story, timing):
        if sc["name"] != "clip": continue
        c = STORIES[story]["clips"][sc["prm"]["key"]]
        out = os.path.join(adir, "clips", f"{story}_{sc['n']:02d}.mp4")
        if os.path.exists(out): continue
        src = c["src"]; pre = []
        if src.startswith("commons:"): src = vids[src[8:]]["url"]; pre = ["-user_agent", "ResearchClient/1.0 (documentary research)"]
        else: src = os.path.join(adir, src)
        sp = c.get("speed", 1.0); dur = (sc["dur"] + .6) * sp
        if c.get("mode", "film") == "film":
            vf = f"setpts=PTS/{sp},fps=30,scale=1080:810:force_original_aspect_ratio=increase,crop=1080:810,eq=contrast=1.08:saturation=0.9"
        else:
            vf = f"crop=ih*9/16:ih:(iw-ow)*{c.get('cx', .5)}:0,scale={VW}:{VH},setpts=PTS/{sp},fps=30,{R2.GRADE_VF}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *pre, "-ss", str(c["ss"]), "-i", src, "-t", f"{dur:.2f}", "-vf", vf, "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)
        print("clip", story, sc["n"], c["src"][:40])

class Clip:
    def __init__(self, path):
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
        self.w, self.h = map(int, pr.stdout.strip().split(",")[:2])
        self.path = path; self.proc = None; self.next = 0
        self.buf = bytearray(self.w * self.h * 4); self.surf = cairo.ImageSurface.create_for_data(self.buf, cairo.FORMAT_RGB24, self.w, self.h, self.w * 4)
    def frame(self, f):
        n = self.w * self.h * 4
        if self.proc is None or f < self.next or f > self.next + 5:
            if self.proc: self.proc.kill()
            self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f / FPS:.3f}", "-i", self.path, "-f", "rawvideo", "-pix_fmt", "bgr0", "-"], stdout=subprocess.PIPE)
            self.next = f
        while self.next <= f:
            d = self.proc.stdout.read(n)
            if len(d) < n: break
            self.buf[:] = d; self.next += 1
        return self.surf
CLIPS = {}

# ------------------------------------------------------------------ helpers
def font(c, f, s): c.select_font_face(f, 0, 0); c.set_font_size(s)
PH = {}
def still(key, grade="default", blur=0):
    k = (key, grade, blur)
    if k not in PH:
        import glob
        im = Image.open(sorted(glob.glob(os.path.join(ASSETS, "stills", key + ".*")))[0]).convert("RGB")
        if max(im.size) > 2600: im.thumbnail((2600, 2600), Image.LANCZOS)
        if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
        PH[k] = R2.to_surface(R2.grade_arr(np.asarray(im), grade))
    return PH[k]

def film_frame(c, surf, t, label=None):
    """Archive look: blurred fill behind a 4:3 print with a white border and shadow."""
    bg = blurred(surf); c.set_source_surface(bg, 0, 0); c.paint()
    iw, ih = surf.get_width(), surf.get_height(); fw = 980; fh = fw * 3 / 4
    c.save(); c.translate(VW / 2, 900); c.rotate(-.02)
    c.rectangle(-fw / 2 - 14 + 12, -fh / 2 - 14 + 16, fw + 28, fh + 28); c.set_source_rgba(0, 0, 0, .6); c.fill()
    c.rectangle(-fw / 2 - 14, -fh / 2 - 14, fw + 28, fh + 28); c.set_source_rgb(.93, .92, .89); c.fill()
    c.save(); c.rectangle(-fw / 2, -fh / 2, fw, fh); c.clip()
    sc = max(fw / iw, fh / ih); c.scale(sc, sc); c.translate(-iw / 2, -ih / 2)
    c.set_source_surface(surf, 0, 0); c.get_source().set_filter(cairo.FILTER_GOOD); c.paint(); c.restore()
    fl = random.Random(int(t * FPS)).uniform(0, .07); c.rectangle(-fw / 2, -fh / 2, fw, fh); c.set_source_rgba(0, 0, 0, fl); c.fill()
    c.restore()

BLUR = {}
def blurred(surf):
    key = id(surf)
    a = np.ndarray((surf.get_height(), surf.get_width(), 4), np.uint8, buffer=surf.get_data())
    im = Image.fromarray(a[..., [2, 1, 0]]).resize((90, 160), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((VW, VH), Image.BILINEAR)
    return R2.to_surface((np.asarray(im).astype(np.float32) * .4).astype(np.uint8))

def dark_bg(c, style="dark"):
    if style == "ice":
        g = cairo.LinearGradient(0, 0, 0, VH); g.add_color_stop_rgb(0, .03, .08, .14); g.add_color_stop_rgb(1, .08, .2, .3)
    elif style == "space":
        g = cairo.LinearGradient(0, 0, 0, VH); g.add_color_stop_rgb(0, .0, .0, .02); g.add_color_stop_rgb(1, .02, .03, .08)
    elif style == "red":
        g = cairo.LinearGradient(0, 0, 0, VH); g.add_color_stop_rgb(0, .18, .02, .02); g.add_color_stop_rgb(1, .05, .0, .0)
    else:
        g = cairo.LinearGradient(0, 0, 0, VH); g.add_color_stop_rgb(0, .05, .05, .06); g.add_color_stop_rgb(1, .09, .09, .1)
    c.set_source(g); c.paint()
    if style == "dark": c.set_source(R.textures()["hatch"]); c.paint()
    if style == "space":
        r = random.Random(1)
        for i in range(300): R.dot(c, r.uniform(0, VW), r.uniform(0, VH), r.uniform(.6, 2.2), WHITE, r.uniform(.2, .9))

def pop(c, t, t0, s, y, size, col=WHITE, x=VW / 2, ow=16):
    if t < t0: return
    font(c, BLACK, size); w = c.text_extents(s)[4]
    if w > VW - 80: size = size * (VW - 80) / w
    k = 1 + .45 * (1 - eo(p(t, t0, t0 + .16)))
    c.save(); c.translate(x, y); c.scale(k, k); outlined(c, s, 0, 0, size, col, ow=ow); c.restore()

def stamp(c, t, t0, s, col=RED, y=980, size=150, rot=-.16):
    if t < t0: return
    k = eo(p(t, t0, t0 + .18)); font(c, BLACK, size); w = c.text_extents(s)[4]
    if w > VW - 220: size = size * (VW - 220) / w; font(c, BLACK, size); w = c.text_extents(s)[4]
    c.save(); c.translate(VW / 2, y); c.rotate(rot); sc = 1 + 2.2 * (1 - k); c.scale(sc, sc)
    c.rectangle(-w / 2 - 30, -size * .95, w + 60, size * 1.25); c.set_source_rgba(*col, k); c.set_line_width(size * .1); c.stroke()
    c.move_to(-w / 2, size * .05); c.set_source_rgba(*col, k); c.show_text(s); c.restore()

def overlay(c, t, d, prm):
    for item in prm.get("texts", []):
        t0, s, y, size, col = item; pop(c, t, t0, s, y, size, COL[col])
    if prm.get("stamp"):
        t0, s = prm["stamp"][:2]; col = COL[prm["stamp"][2]] if len(prm["stamp"]) > 2 else RED
        stamp(c, t, t0, s, col)

# ------------------------------------------------------------------ generic scenes
def sc_photo(c, t, d, prm):
    surf = still(prm["src"], prm.get("grade", "default"))
    if prm.get("frame") == "film": film_frame(c, surf, t)
    else: K2.cover(c, surf, prm.get("fx", .5), prm.get("fy", .5)); K2.shade(c, .3, .5)

def sc_clip(c, t, d, prm, key):
    if key not in CLIPS:
        for k in list(CLIPS):
            if CLIPS[k].proc: CLIPS[k].proc.kill()
            CLIPS.pop(k)
        CLIPS[key] = Clip(os.path.join(ASSETS, "clips", key + ".mp4"))
    surf = CLIPS[key].frame(int(t * FPS))
    if CLIPS[key].h == VH: c.set_source_surface(surf, 0, 0); c.paint(); K2.shade(c, .25, .45)
    else: film_frame(c, surf, t)

def sc_counter(c, t, d, prm):
    if prm.get("bg") in (None, "dark", "ice", "space", "red"): dark_bg(c, prm.get("bg") or "dark")
    else: K2.cover(c, still(prm["bg"], "night", blur=2), .5, .5); c.set_source_rgba(0, 0, 0, .35); c.paint()

def post_counter(c, t, d, prm):
    u = eo(p(t, .05, d * .8)); v = lerp(prm["a"], prm["b"], u)
    s = prm.get("pre", "") + (f"{v:,.{prm.get('dec', 0)}f}") + prm.get("suf", "")
    shake = random.Random(int(t * 30)).uniform(-5, 5) if .3 < u < .99 else 0
    c.save(); c.translate(shake, 0); pop(c, 0, -1, s, 900, prm.get("size", 210), COL[prm.get("col", "y")]); c.restore()
    if prm.get("label"): pop(c, t, .15, prm["label"], 1060, 84, WHITE, ow=12)

def sc_bigtext(c, t, d, prm):
    dark_bg(c, prm.get("bg", "dark"))

def sc_map(c, t, d, prm):
    lon0, lon1, lat0, lat1 = prm["view"]; z = lerp(prm.get("z0", 1.0), 1.0, eio(p(t, 0, d * .7)))
    clon, clat = (lon0 + lon1) / 2, (lat0 + lat1) / 2; k = math.cos(math.radians(clat))
    sc = min(VW / ((lon1 - lon0) * k), VH / (lat1 - lat0)) * z
    def pr(lo, la): return VW / 2 + (lo - clon) * k * sc, VH / 2 - (la - clat) * sc
    c.set_source_rgb(.06, .07, .09); c.paint()
    for name, rings in R.GEO["countries"].items():
        hl = name in prm.get("hl", [])
        for rg in rings:
            pts = [pr(lo, la) for lo, la in rg]
            if max(x for x, _ in pts) < -50 or min(x for x, _ in pts) > VW + 50: continue
            R.path(c, pts); c.set_source_rgb(*((.95, .78, .25) if hl else (.85, .83, .78))); c.fill_preserve()
            c.set_source_rgba(.2, .2, .2, .6); c.set_line_width(1.2); c.stroke()
    for (lo, la, lab) in prm.get("pins", []):
        x, y = pr(lo, la); kk = eo(p(t, .2, .5))
        for j in range(2):
            ph = (t * .9 + j * .5) % 1; R.arc(c, x, y, 10 + ph * 50, 0, 2 * math.pi, RED, 3, (1 - ph) * kk)
        R.dot(c, x, y, 12 * kk, RED); font(c, XB, 40); lw = c.text_extents(lab)[4]
        lx = x + 22 if x + 22 + lw < VW - 30 else x - 22 - lw
        c.rectangle(lx - 10, y - 58, lw + 20, 52); c.set_source_rgba(1, 1, 1, .85 * kk); c.fill()
        c.set_source_rgb(.05, .05, .05); c.move_to(lx, y - 18); c.show_text(lab)
    if prm.get("arc"):
        (a_lo, a_la), (b_lo, b_la) = prm["arc"][:2]; (x0, y0), (x1, y1) = pr(a_lo, a_la), pr(b_lo, b_la)
        mx, my = (x0 + x1) / 2, min(y0, y1) - 260; f = eio(p(t, .3, d * .75))
        pts = [((1 - q) ** 2 * x0 + 2 * (1 - q) * q * mx + q * q * x1, (1 - q) ** 2 * y0 + 2 * (1 - q) * q * my + q * q * y1) for q in np.linspace(0, f, 60)]
        R.poly(c, pts, 1, RED, 9); R.dot(c, pts[-1][0], pts[-1][1], 14, RED)

# ------------------------------------------------------------------ story-specific graphics
def ice_xsec(c, t, d, prm):
    """Greenland ice sheet cross-section: tunnels, then missiles / crushing / waste."""
    mode = prm.get("mode")
    g = cairo.LinearGradient(0, 0, 0, 520); g.add_color_stop_rgb(0, .55, .7, .85); g.add_color_stop_rgb(1, .85, .9, .95)
    c.set_source(g); c.paint()
    ice = cairo.LinearGradient(0, 500, 0, VH); ice.add_color_stop_rgb(0, .86, .93, .98); ice.add_color_stop_rgb(1, .35, .55, .72)
    c.rectangle(0, 500, VW, VH); c.set_source(ice); c.fill()
    r = random.Random(3)
    for i in range(30):
        y = 560 + i * 45; c.move_to(0, y)
        for x in range(0, VW + 40, 40): c.line_to(x, y + 6 * math.sin(x / 120 + i))
        c.set_source_rgba(1, 1, 1, .25); c.set_line_width(2); c.stroke()
    squeeze = eo(p(t, .2, d)) if mode == "crush" else 0
    for row in range(3):
        y = 820 + row * 260
        for col in range(3):
            x = 120 + col * 300; hgt = 120 * (1 - .55 * squeeze)
            c.rectangle(x, y + (120 - hgt) / 2, 240, hgt); c.set_source_rgb(.08, .1, .13); c.fill()
            if mode == "missiles":
                k = eo(p(t, .2 + (row * 3 + col) * .07, .4 + (row * 3 + col) * .07))
                for m in range(4 if k > .01 else 0):
                    mx = x + 30 + m * 55; c.save(); c.translate(mx, y + 100); c.scale(1, k)
                    c.move_to(-10, 0); c.line_to(-10, -70); c.line_to(0, -90); c.line_to(10, -70); c.line_to(10, 0); c.close_path()
                    c.set_source_rgb(*RED); c.fill(); c.restore()
            if mode == "waste":
                k = eo(p(t, .2 + (row * 3 + col) * .06, .4 + (row * 3 + col) * .06))
                for m in range(3):
                    bx = x + 40 + m * 70; c.rectangle(bx, y + 120 - 70 * k, 46, 70 * k); c.set_source_rgb(.95, .78, .1); c.fill()
                    if k > .9: R.dot(c, bx + 23, y + 85, 10, (0, 0, 0))
    if mode == "crush":
        for side in (-1, 1):
            x = VW / 2 + side * 470; ah = 60
            c.move_to(x, 1100); c.line_to(x + side * -90, 1100 - ah); c.line_to(x + side * -90, 1100 + ah); c.close_path(); c.set_source_rgb(*RED); c.fill()

def lake_xsec(c, t, d, prm):
    """Lake Peigneur: lake on top, salt mine below; modes drill / hit / drain / refill."""
    mode = prm.get("mode")
    c.set_source_rgb(.55, .72, .86); c.paint()
    ground_y = 620
    c.rectangle(0, ground_y, VW, VH); c.set_source_rgb(.55, .42, .28); c.fill()
    c.rectangle(0, ground_y + 450, VW, VH); c.set_source_rgb(.82, .82, .80); c.fill()   # salt dome
    font(c, XB, 40); c.set_source_rgba(.2, .2, .2, .8); c.move_to(60, ground_y + 530); c.show_text("SALT DOME")
    for i in range(4):  # mine galleries
        c.rectangle(150 + i * 200, ground_y + 760 + (i % 2) * 180, 150, 90); c.set_source_rgb(.15, .15, .17); c.fill()
    level = {"drill": 1.0, "hit": 1.0, "drain": 1 - eio(p(t, .1, d)), "refill": eio(p(t, 0, d * .8))}[mode]
    lake_depth = 160 if mode != "refill" else 160 + 700 * eo(p(t, 0, d))
    c.rectangle(80, ground_y, VW - 160, lake_depth * level); c.set_source_rgb(.15, .35, .55); c.fill()
    if mode in ("drill", "hit"):
        dp = eio(p(t, 0, d * .8)) * (760 if mode == "hit" else 520)
        c.rectangle(VW / 2 - 70, ground_y - 160, 140, 40); c.set_source_rgb(.3, .3, .32); c.fill()
        c.move_to(VW / 2 - 50, ground_y - 120); c.line_to(VW / 2, ground_y - 330); c.line_to(VW / 2 + 50, ground_y - 120)
        c.set_source_rgb(.25, .25, .28); c.set_line_width(10); c.stroke()
        c.rectangle(VW / 2 - 5, ground_y - 120, 10, dp + 120); c.set_source_rgb(.1, .1, .1); c.fill()
        if mode == "hit" and t > d * .8:
            k = p(t, d * .8, d)
            for i in range(12):
                a = i / 12 * 2 * math.pi; c.move_to(VW / 2, ground_y + 760); c.line_to(VW / 2 + 120 * k * math.cos(a), ground_y + 760 + 120 * k * math.sin(a))
                c.set_source_rgb(*RED); c.set_line_width(5); c.stroke()
    if mode == "drain":
        w = 30 + 380 * eio(p(t, 0, d))
        c.move_to(VW / 2 - w, ground_y); c.line_to(VW / 2 + w, ground_y); c.line_to(VW / 2 + w * .3, ground_y + 900); c.line_to(VW / 2 - w * .3, ground_y + 900); c.close_path()
        c.set_source_rgb(.15, .35, .55); c.fill()
        for i in range(14):
            a = t * 6 + i; R.dot(c, VW / 2 + math.sin(a) * w * .6 * (1 - i / 14), ground_y + 60 + i * 60, 8, WHITE, .5)

def ship_scale(c, t, d, prm):
    dark_bg(c, "ice")
    L = 2000; ships = [("TITANIC", 882, (.8, .8, .8)), ("HABAKKUK", 2000, ICE)]
    sc = 900 / L
    for i, (nm, ln, col) in enumerate(ships):
        k = eo(p(t, .1 + i * .35, .6 + i * .35)); y = 760 + i * 380; w = ln * sc * k; x0 = (VW - 900) / 2
        c.move_to(x0, y); c.line_to(x0 + w, y); c.line_to(x0 + w - 40 * k, y + 110); c.line_to(x0 + 30, y + 110); c.close_path()
        c.set_source_rgb(*col); c.fill()
        font(c, XB, 46); c.set_source_rgb(*WHITE); c.move_to(x0, y - 24); c.show_text(f"{nm}  {ln:,} FT")

def bullet(c, t, d, prm):
    dark_bg(c, "ice")
    c.rectangle(560, 640, 360, 560); c.set_source_rgb(.82, .9, .95); c.fill()
    r = random.Random(5)
    for i in range(160): R.dot(c, r.uniform(570, 910), r.uniform(650, 1190), r.uniform(1, 3), (.55, .45, .3), .7)
    font(c, XB, 44); c.set_source_rgb(.1, .1, .1); c.move_to(600, 1250); c.set_source_rgb(*WHITE); c.show_text("PYKRETE")
    hit = d * .45
    if t < hit: x = lerp(-40, 560, t / hit); y = 920
    else: x = lerp(560, 120, (t - hit) / (d - hit)); y = lerp(920, 560, (t - hit) / (d - hit))
    c.save(); c.translate(x, y); c.rectangle(-36, -10, 50, 20); c.set_source_rgb(.85, .65, .25); c.fill(); c.arc(14, 0, 10, -1.57, 1.57); c.fill(); c.restore()
    if t > hit:
        k = p(t, hit, hit + .25)
        for i in range(10):
            a = math.pi * (.6 + .8 * i / 9); c.move_to(560, 920); c.line_to(560 + 90 * k * math.cos(a), 920 + 90 * k * math.sin(a))
            c.set_source_rgba(1, 1, 1, 1 - k); c.set_line_width(4); c.stroke()

def melt(c, t, d, prm):
    dark_bg(c, "ice")
    for i in range(3):
        k = eo(p(t, .1 + i * d * .27, .5 + i * d * .27)); h = 600 - i * 200 - 200 * k
        x = 120 + i * 300; c.rectangle(x, 1300 - max(h, 40), 240, max(h, 40)); c.set_source_rgb(*ICE); c.fill()
        font(c, XB, 40); c.set_source_rgb(*WHITE); c.move_to(x + 20, 1380); c.show_text(f"SUMMER {i + 1}")
        R.dot(c, x + 120, 560, 50 * k, YEL, .9)

def space(c, t, d, prm):
    mode = prm.get("mode", "flash"); dark_bg(c, "space")
    cx, cy, rr = VW / 2, VH + 900, 1500
    g = cairo.RadialGradient(cx, cy, rr - 40, cx, cy, rr + 120); g.add_color_stop_rgba(0, .2, .5, 1, .9); g.add_color_stop_rgba(1, .2, .5, 1, 0)
    c.set_source(g); c.paint()
    c.arc(cx, cy, rr, 0, 2 * math.pi); c.set_source_rgb(.04, .1, .22); c.fill()
    if mode == "flash":
        fx, fy = VW / 2, 760; k = p(t, d * .25, d)
        if t > d * .25:
            gg = cairo.RadialGradient(fx, fy, 0, fx, fy, 200 + 1200 * eo(k)); gg.add_color_stop_rgba(0, 1, 1, .95, 1 - .6 * k); gg.add_color_stop_rgba(.3, 1, .6, .3, .6 * (1 - k)); gg.add_color_stop_rgba(1, 1, .3, .1, 0)
            c.set_source(gg); c.paint()
        else:
            R.dot(c, fx, lerp(VH, fy, t / (d * .25)), 8, YEL)
    else:  # radiation belts
        for i in range(5):
            a = .25 + .15 * math.sin(t * 3 + i)
            c.save(); c.translate(cx, 1100); c.scale(1, .45); c.arc(0, 0, 420 + i * 90, 0, 2 * math.pi); c.restore()
            c.set_source_rgba(1, .35 + i * .1, .1, a * eo(p(t, i * .1, .5 + i * .1))); c.set_line_width(30); c.stroke()
        c.arc(cx, 1100, 300, 0, 2 * math.pi); c.set_source_rgb(.1, .3, .6); c.fill()

def lamps(c, t, d, prm):
    dark_bg(c, "space")
    for i in range(6):
        x = 120 + i * 170; off = t > d * (.25 + i * .09)
        c.rectangle(x - 6, 900, 12, 700); c.set_source_rgb(.3, .3, .32); c.fill()
        c.rectangle(x - 40, 880, 80, 26); c.set_source_rgb(.35, .35, .37); c.fill()
        if not off:
            g = cairo.RadialGradient(x, 910, 0, x, 910, 260); g.add_color_stop_rgba(0, 1, .85, .4, .7); g.add_color_stop_rgba(1, 1, .85, .4, 0)
            c.set_source(g); c.paint()

def waterfall(c, t, d, prm):
    c.set_source_rgb(.55, .72, .86); c.paint()
    c.rectangle(0, 700, 540, VH); c.set_source_rgb(.45, .35, .22); c.fill()
    c.rectangle(540, 1300, 540, VH); c.set_source_rgb(.15, .35, .55); c.fill()
    c.rectangle(0, 640, 560, 60); c.set_source_rgb(.15, .35, .55); c.fill()
    r = random.Random(int(t * 20))
    for i in range(80):
        x = 540 + r.uniform(0, 70); y0 = 700 + r.uniform(0, 600)
        c.move_to(x, y0); c.line_to(x + r.uniform(5, 25), y0 + r.uniform(60, 160)); c.set_source_rgba(.85, .93, 1, .7); c.set_line_width(4); c.stroke()
    R.poly(c, [(980, 700), (980, 1300)], eo(p(t, .2, .8)), YEL, 6)

SCENES = {"photo": sc_photo, "counter": sc_counter, "bigtext": sc_bigtext, "map": sc_map, "ice": ice_xsec, "lake": lake_xsec,
          "ship": ship_scale, "bullet": bullet, "melt": melt, "space": space, "lamps": lamps, "waterfall": waterfall}

def render_scene(story, sc, t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, VW, VH); c = cairo.Context(surf)
    c.set_source_rgb(0, 0, 0); c.paint()
    c.save(); K2.camera(c, sc["cam"], t, sc["dur"], sc["n"])
    if sc["name"] == "clip": sc_clip(c, t, sc["dur"], sc["prm"], f"{story}_{sc['n']:02d}")
    else: SCENES[sc["name"]](c, t, sc["dur"], sc["prm"])
    c.restore()
    if sc["name"] == "counter": post_counter(c, t, sc["dur"], sc["prm"])
    overlay(c, t, sc["dur"], sc["prm"])
    surf.flush()
    if sc["name"] in ("counter", "bigtext", "space", "map"): K2.bloom_v(surf, .4)
    return surf

TD = .16
def compose(story, c, scs, ws, T):
    j = max(i for i, s in enumerate(scs) if s["start"] <= T or i == 0); sc = scs[j]; t = T - sc["start"]
    nxt = scs[j + 1] if j + 1 < len(scs) else None
    if nxt and nxt["start"] - T < TD: a, b, tb = sc, nxt, T - nxt["start"]
    elif j > 0 and t < TD: a, b, tb = scs[j - 1], sc, t
    else: a = None
    if a is None:
        c.set_source_surface(render_scene(story, sc, t), 0, 0); c.paint()
    else:
        kind = K2.TRANS[b["n"] % len(K2.TRANS)]; u = (tb + TD) / (2 * TD)
        sa = render_scene(story, a, min(T - a["start"], a["dur"] - .01)); sb = render_scene(story, b, max(tb, 0))
        c.set_source_rgb(0, 0, 0); c.paint()
        if kind.startswith("whip"):
            vx, vy = {"whipL": (-1, 0), "whipR": (1, 0), "whipU": (0, -1), "whipD": (0, 1)}[kind]
            L = VW if vy == 0 else VH; e = eio(u); blur = 260 * math.sin(math.pi * u)
            K2.blit_blur(c, sa, vx * L * e, vy * L * e, 1, 7, (vx * blur, vy * blur))
            K2.blit_blur(c, sb, -vx * L * (1 - e), -vy * L * (1 - e), 1, 7, (vx * blur, vy * blur))
        else:
            if u < .5: K2.blit_blur(c, sa, 0, 0, 1 + 1.6 * eio(u * 2), 5, (0, 0))
            else: K2.blit_blur(c, sb, 0, 0, 1.35 - .35 * eo((u - .5) * 2), 5, (0, 0))
            c.set_source_rgba(1, 1, 1, .35 * math.sin(math.pi * u)); c.paint()
    SH.caption(c, ws, T)
    c.set_source_surface(R.textures()["grain"][int(T * FPS) % 6], 0, 0); c.paint()
    c.set_source_surface(R.textures()["grain"][(int(T * FPS) + 3) % 6], 0, 1200); c.paint()

def render(story, work, adir, geo, out, still_spec=None):
    global ASSETS, STORY
    ASSETS = adir; STORY = STORIES[story]; R2.FOOT = adir; R.load_geo(geo)
    timing = json.load(open(os.path.join(work, "timing.json"))); scs = scenes(story, timing); ws = words(story, timing)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, VW, VH); c = cairo.Context(surf)
    if still_spec:
        for item in still_spec.split(";"):
            j, tt = item.split(","); j = int(j); T = scs[j]["start"] + scs[j]["dur"] * float(tt)
            compose(story, c, scs, ws, T); surf.write_to_png(f"{out}_{j:02d}.png")
        return
    total = int(math.ceil(timing["total"] * FPS))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(total):
        compose(story, c, scs, ws, fi / FPS); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait(); print("wrote", out, total, "frames")

# ------------------------------------------------------------------ sound (shared bed + per-scene hits)
def sound(story, work, out):
    import soundfile as sf
    from scipy.signal import butter, sosfilt, resample_poly
    SR = 48000; timing = json.load(open(os.path.join(work, "timing.json"))); scs = scenes(story, timing)
    N = int((timing["total"] + .3) * SR); rng = np.random.default_rng(abs(hash(story)) % 1000)
    lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
    bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
    def add(buf, x, t0, g=1.0):
        i = int(t0 * SR)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(buf) - i)
        if n > 0: buf[i:i + n] += g * x[:n]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    beat = 60 / STORIES[story].get("bpm", 118)
    ar = lambda s: np.arange(int(s * SR)) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-ar(.3) * 30)) / SR) * np.exp(-ar(.3) * 12)
    hat = bp(rng.standard_normal(int(.035 * SR)), 6000, 14000) * np.exp(-ar(.035) * 140)
    music = np.zeros(N); b = 0
    while b * beat / 2 < timing["total"]:
        t0 = b * beat / 2
        if b % 2 == 0: add(music, kick, t0, 1.0)
        add(music, hat, t0, .3 if b % 2 else .18); b += 1
    notes = STORIES[story].get("bass", [38, 38, 34, 36]); seg = beat * 4
    for i in range(int(timing["total"] / seg) + 1):
        x = ar(seg); f = hz(notes[i % len(notes)])
        add(music, lp((np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x)) * np.minimum(1, x * 20) * np.exp(-x * .6), 400), i * seg, .6)
        pad = sum(np.sin(2 * np.pi * hz(notes[i % len(notes)] + 24 + iv) * x) for iv in (0, 3, 7)) * np.sin(np.pi * x / seg) ** 2
        add(music, lp(pad, 1500), i * seg, .08)
    fx = np.zeros(N)
    whoosh = lambda s=.32: bp(rng.standard_normal(int(s * SR)), 500, 5000) * np.sin(np.pi * ar(s) / s) ** 2
    boom = lambda: np.sin(2 * np.pi * np.cumsum(30 + 70 * np.exp(-ar(1.6) * 7)) / SR) * np.exp(-ar(1.6) * 2.5)
    ding = lambda: np.sin(2 * np.pi * 1800 * ar(.25)) * np.exp(-ar(.25) * 20)
    for s in scs:
        if s["n"]: add(fx, whoosh(), s["start"] - TD, .5)
        prm = s["prm"]
        if prm.get("stamp"): add(fx, boom(), s["start"] + prm["stamp"][0], .8)
        if s["name"] == "counter":
            for q in range(16): add(fx, ding(), s["start"] + .05 + q * s["dur"] * .05, .14)
        if s["name"] in ("space",) and prm.get("mode", "flash") == "flash": add(fx, boom(), s["start"] + s["dur"] * .25, 1.0)
        if s["name"] == "bullet": add(fx, ding(), s["start"] + s["dur"] * .45, .9); add(fx, boom(), s["start"] + s["dur"] * .45, .3)
        if s["name"] == "lake" and prm.get("mode") == "hit": add(fx, boom(), s["start"] + s["dur"] * .8, .8)
        if s["name"] in ("lake", "waterfall") and prm.get("mode", "") in ("drain", ""): add(fx, lp(rng.standard_normal(int(s["dur"] * SR)), 900) * .6, s["start"], .5)
        for item in prm.get("texts", []):
            add(fx, ding(), s["start"] + item[0], .08)
    vo = np.zeros(N)
    for ln in timing["lines"]:
        a, sr = sf.read(ln["wav"]); add(vo, resample_poly(a, SR, sr), ln["start"])
    def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    env = lp(np.abs(vo), 3); env /= env.max(); speech = env > .04
    vo *= 10 ** ((-19 - db(vo[speech])) / 20); music *= 10 ** ((-28 - db(music)) / 20); fx *= 10 ** ((-25 - db(fx[np.abs(fx) > 1e-4])) / 20)
    duck = lp(1 - .45 * np.clip(env * 6, 0, 1), 2)
    mix = np.tanh((vo + music * duck + fx) * 1.4) / 1.4
    sf.write(out, np.stack([mix, mix], 1).astype(np.float32), SR); print("wrote", out)

if __name__ == "__main__":
    m, story = sys.argv[1], sys.argv[2]
    if m == "voice": voice(story, sys.argv[3], sys.argv[4])
    elif m == "prep": prep(story, sys.argv[3], sys.argv[4])
    elif m == "render":
        st = sys.argv[sys.argv.index("--still") + 1] if "--still" in sys.argv else None
        render(story, sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], st)
    elif m == "sound": sound(story, sys.argv[3], sys.argv[4])
