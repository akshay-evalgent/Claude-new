"""Short #2: fast-cut, full-screen vertical (1080x1920), new scene every ~2 s, camera always moving.

usage:
  python shorts2.py voice  MODEL_DIR WORK
  python shorts2.py prep   WORK FOOTAGE_DIR CERN_FILES_JSON
  python shorts2.py render WORK FOOTAGE_DIR GEO_DIR OUT.mp4 [--still "j,t;..."]
  python shorts2.py sound  WORK OUT.wav

Every scene runs under a camera move (push, pull, pan, dive, orbit) with a 0.2 s "kick" at its start,
and scenes are joined by motion-blurred whip/zoom transitions. Captions: big, word by word.
"""
import cairo, json, math, os, random, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import render as R
import render2 as R2
import shorts as SH

VW, VH, FPS = 1080, 1920, 30
YEL = (1.0, 0.76, 0.05); RED = (0.93, 0.12, 0.12)
BLACK, XB, SB = "Inter Display Black", "Inter Display ExtraBold", "Inter SemiBold"
eo, eio, p, lerp = R.eo, R.eio, R.p, R.lerp
R2.SOURCES["capitol_hi"] = dict(kind="still", file="raw/capitol_hi.jpg", credit="Architect of the Capitol", lic="Public domain")

# (display, spoken or None, [(scene, camera, params)])
LINES = [
    ("This field in Texas hides a tunnel 14 miles long.", "This field in Texas hides a tunnel fourteen miles long.",
     [("photo", "push", dict(src="ssc_mdl", fx=.62, fy=.55, grade="cold")), ("dive", "dive", {})]),
    ("In 1987, America started building a ring 54 miles around,",
     "In nineteen eighty-seven, America started building a ring fifty-four miles around,",
     [("ring", "none", dict(mode="flyin")), ("mapzoom", "none", {})]),
    ("to smash protons at nearly the speed of light.", None, [("clip", "push", dict(key="v_tunnel"))]),
    ("10,000 magnets, chilled to minus 269 degrees.", "Ten thousand magnets, chilled to minus two hundred sixty-nine degrees.",
     [("photo", "panL", dict(src="doe_magnet", fx=.5, fy=.45, grade="default", big="10,000", sub="MAGNETS")), ("frost", "pull", {})]),
    ("Each proton would have lapped the ring 3,000 times... every second.",
     "Each proton would have lapped the ring over three thousand times... every second.",
     [("ring", "none", dict(mode="chase")), ("laps", "push", {})]),
    ("But the cost more than doubled.", None, [("cost", "push", {})]),
    ("The Soviet Union fell.", None, [("photo", "pull", dict(src="berlin_gate", fx=.5, fy=.45, grade="default"))]),
    ("And in 1993, Congress pulled the plug.", "And in nineteen ninety-three, Congress pulled the plug.",
     [("cancel", "push", dict(src="capitol_hi", fx=.5, fy=.5))]),
    ("$2 billion... gone.", "Two billion dollars... gone.", [("money", "shake", {})]),
    ("The site was sold. The tunnel flooded.", None,
     [("photo", "panR", dict(src="ssc_mdl", fx=.4, fy=.55, grade="cold", tag="SOLD")), ("water", "push", {})]),
    ("And the discovery it was built for?", None, [("particles", "push", {})]),
    ("Europe made it instead.", None, [("clip", "pull", dict(key="v_collision", flash=1.15))]),
]
TRANS = ["whipL", "zoom", "whipU", "whipR", "zoom", "whipL", "whipD", "zoom", "whipR", "whipU"]

# ------------------------------------------------------------------ voice + timeline
def voice(model_dir, work):
    from kokoro_onnx import Kokoro
    import soundfile as sf
    k = Kokoro(os.path.join(model_dir, "kokoro-v1.0.onnx"), os.path.join(model_dir, "voices-v1.0.bin"))
    os.makedirs(work, exist_ok=True); t = 0.1; out = []
    for i, (disp, spoken, _) in enumerate(LINES):
        a, sr = k.create(spoken or disp, voice="am_michael", speed=1.15, lang="en-us")
        nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(nz[0] - 300, 0): nz[-1] + 600]
        pth = os.path.join(work, f"z_{i:02d}.wav"); sf.write(pth, a, sr)
        d = len(a) / sr; out.append(dict(i=i, start=t, vo=d, dur=d + .08, wav=pth)); t += d + .08
    json.dump(dict(total=t, lines=out), open(os.path.join(work, "z_timing.json"), "w"), indent=1)
    print("total %.1f s" % t)

def scenes(timing):
    out = []; n = 0
    for ln in timing["lines"]:
        vis = LINES[ln["i"]][2]; t0 = 0.0 if ln["i"] == 0 else ln["start"]
        dtot = ln["dur"] + (ln["start"] if ln["i"] == 0 else 0)
        for k, (name, camm, prm) in enumerate(vis):
            d = dtot / len(vis); out.append(dict(n=n, line=ln["i"], name=name, cam=camm, prm=prm, start=t0, dur=d)); t0 += d; n += 1
    return out

def words(timing):
    saved = SH.LINES; SH.LINES = [(d, s, v) for d, s, v in LINES]
    try: return SH.words(timing)
    finally: SH.LINES = saved

# ------------------------------------------------------------------ prep: vertical 4K crops of CERN footage
CLIPS = {"v_tunnel": ("2782251", 29.0, 1.35), "v_collision": ("3027526", 72.0, 1.0)}
def prep(work, foot, cern_json):
    cern = json.load(open(cern_json)); timing = json.load(open(os.path.join(work, "z_timing.json")))
    need = {s["prm"]["key"]: s["dur"] for s in scenes(timing) if s["name"] == "clip"}
    for key, (rid, ss, speed) in CLIPS.items():
        out = os.path.join(foot, "clips", key + ".mp4")
        if os.path.exists(out): continue
        url = cern[rid].get("2160p") or cern[rid]["1080p"]
        dur = (need[key] + .6) * speed
        vf = f"crop=ih*9/16:ih:(iw-ow)/2:0,scale={VW}:{VH},setpts=PTS/{speed},fps=30,{R2.GRADE_VF}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", url, "-t", f"{dur:.2f}", "-vf", vf, "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)
        print("clip", key)

class VClip:
    def __init__(self, path):
        self.path = path; self.proc = None; self.next = 0
        self.buf = bytearray(VW * VH * 4); self.surf = cairo.ImageSurface.create_for_data(self.buf, cairo.FORMAT_RGB24, VW, VH, VW * 4)
    def frame(self, f):
        if self.proc is None or f < self.next or f > self.next + 5:
            if self.proc: self.proc.kill()
            self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f / FPS:.3f}", "-i", self.path, "-f", "rawvideo", "-pix_fmt", "bgr0", "-"], stdout=subprocess.PIPE)
            self.next = f
        while self.next <= f:
            d = self.proc.stdout.read(VW * VH * 4)
            if len(d) < VW * VH * 4: break
            self.buf[:] = d; self.next += 1
        return self.surf
VC = {}

# ------------------------------------------------------------------ camera
def camera(c, mode, t, d, n):
    u = t / max(d, .01); kick = 1 - eo(p(t, 0, .22))
    z, dx, dy, rot = 1.0, 0.0, 0.0, 0.0
    if mode == "push": z = lerp(1.0, 1.3, eio(u) * .6 + u * .4); rot = .025 * u * (1 if n % 2 else -1)
    elif mode == "pull": z = lerp(1.35, 1.02, eo(u))
    elif mode == "panL": dx = lerp(160, -160, eio(u)); z = 1.22
    elif mode == "panR": dx = lerp(-160, 160, eio(u)); z = 1.22
    elif mode == "shake":
        z = 1.05 + .05 * u; r = random.Random(int(t * FPS)); amp = 14 * (1 - p(t, 0, .6)) + 3
        dx, dy = r.uniform(-amp, amp), r.uniform(-amp, amp)
    z *= 1 + .12 * kick
    c.translate(VW / 2 + dx, VH / 2 + dy); c.rotate(rot); c.scale(z, z); c.translate(-VW / 2, -VH / 2)

# ------------------------------------------------------------------ scenes
def font(c, f, s): c.select_font_face(f, 0, 0); c.set_font_size(s)
outlined = SH.outlined

def cover(c, surf, fx, fy):
    iw, ih = surf.get_width(), surf.get_height(); sc = max(VW / iw, VH / ih)
    px = min(max(fx * iw, VW / 2 / sc), iw - VW / 2 / sc); py = min(max(fy * ih, VH / 2 / sc), ih - VH / 2 / sc)
    c.save(); c.translate(VW / 2, VH / 2); c.scale(sc, sc); c.translate(-px, -py)
    c.set_source_surface(surf, 0, 0); c.get_source().set_filter(cairo.FILTER_GOOD); c.paint(); c.restore()

def shade(c, top=.35, bot=.55):
    g = cairo.LinearGradient(0, 0, 0, VH); g.add_color_stop_rgba(0, 0, 0, 0, top); g.add_color_stop_rgba(.45, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, bot)
    c.set_source(g); c.paint()

def pop(c, t, t0, s, x, y, size, col=(1, 1, 1), ow=16):
    if t < t0: return
    k = 1 + .5 * (1 - eo(p(t, t0, t0 + .18)))
    c.save(); c.translate(x, y); c.scale(k, k); outlined(c, s, 0, 0, size, col, ow=ow); c.restore()

def sc_photo(c, t, d, prm):
    cover(c, R2.photo(prm["src"], prm.get("grade", "default")), prm["fx"], prm["fy"]); shade(c)

def post_photo(c, t, d, prm):
    if prm.get("big"): pop(c, t, .25, prm["big"], VW / 2, 640, 190, YEL, 20); pop(c, t, .45, prm["sub"], VW / 2, 760, 90, (1, 1, 1), 12)
    if prm.get("tag"):
        k = eo(p(t, .2, .45))
        c.save(); c.translate(VW / 2, 620); c.rotate(-.12); c.scale(1 + 2 * (1 - k), 1 + 2 * (1 - k))
        font(c, BLACK, 170); w = c.text_extents(prm["tag"])[4]
        c.rectangle(-w / 2 - 30, -150, w + 60, 190); c.set_source_rgba(*RED, k); c.set_line_width(14); c.stroke()
        c.move_to(-w / 2, 10); c.set_source_rgba(*RED, k); c.show_text(prm["tag"]); c.restore()

def ground(c, top, water=None, t=0):
    sky = cairo.LinearGradient(0, top - 900, 0, top); sky.add_color_stop_rgb(0, .10, .12, .16); sky.add_color_stop_rgb(1, .36, .38, .40)
    c.rectangle(-200, top - 2000, VW + 400, 2000); c.set_source(sky); c.fill()
    for i, (x, w, h) in enumerate([(160, 180, 90), (360, 260, 130), (640, 160, 80), (820, 140, 110)]):
        c.rectangle(x, top - h, w, h); c.set_source_rgb(.2, .2, .21); c.fill()
    soil = cairo.LinearGradient(0, top, 0, top + 2600); soil.add_color_stop_rgb(0, .16, .14, .11); soil.add_color_stop_rgb(1, .05, .05, .045)
    c.rectangle(-200, top, VW + 400, 3000); c.set_source(soil); c.fill()
    c.save(); c.rectangle(-200, top, VW + 400, 3000); c.clip(); c.set_source(R.textures()["hatch"]); c.paint(); c.restore()
    r = random.Random(4)
    for i in range(16):
        y = top + 120 + i * 150; ph = r.random() * 6
        c.move_to(-200, y)
        for x in range(-200, VW + 260, 60): c.line_to(x, y + 18 * math.sin(x / 220 + ph))
        c.set_source_rgba(.6, .6, .6, .25); c.set_line_width(2); c.stroke()
    c.rectangle(-200, top - 6, VW + 400, 10); c.set_source_rgb(.30, .36, .18); c.fill()
    tx, ty, tr = VW / 2, top + 2050, 200
    c.arc(tx, ty, tr + 34, 0, 2 * math.pi); c.set_source_rgb(.32, .32, .31); c.fill()
    c.arc(tx, ty, tr, 0, 2 * math.pi); c.set_source_rgb(.03, .03, .03); c.fill()
    if water is not None:
        c.save(); c.arc(tx, ty, tr, 0, 2 * math.pi); c.clip()
        lvl = ty + tr - water * tr * 1.5
        c.rectangle(tx - tr, lvl, 2 * tr, 600); c.set_source_rgb(.07, .2, .24); c.fill()
        c.move_to(tx - tr, lvl)
        for j in range(41): c.line_to(tx - tr + j * tr / 20, lvl + 6 * math.sin(t * 6 + j * .7))
        c.set_source_rgb(*YEL); c.set_line_width(4); c.stroke(); c.restore()
    SH.glow_circle(c, tx, ty, tr + 34, YEL, 6)
    c.rectangle(tx - 10, top, 20, ty - tr - 34 - top); c.set_source_rgb(.03, .03, .03); c.fill()
    return ty

def sc_dive(c, t, d, prm):
    u = eio(p(t, 0, d * .85)); top = lerp(1300, -1150, u)
    c.set_source_rgb(0, 0, 0); c.paint(); ty = ground(c, top)
    pop(c, t, d * .6, "14 MILES", VW / 2, ty - 330, 150, YEL, 18)

def sc_water(c, t, d, prm):
    c.set_source_rgb(0, 0, 0); c.paint()
    c.save(); c.translate(0, -1150); ground(c, 0 + 1150 - 1150 + 0, water=eo(p(t, 0, d)), t=t); c.restore()
    pop(c, t, .35, "FLOODED", VW / 2, 560, 170, (.55, .85, 1.0), 18)

def ring_proj(yaw, pitch, dist, f, cy0):
    def pr(x, y, z):
        x1 = x * math.cos(yaw) - z * math.sin(yaw); z1 = x * math.sin(yaw) + z * math.cos(yaw)
        y2 = y * math.cos(pitch) - z1 * math.sin(pitch); z2 = y * math.sin(pitch) + z1 * math.cos(pitch) + dist
        return VW / 2 + f * x1 / z2, cy0 + f * y2 / z2, z2
    return pr

def sc_ring(c, t, d, prm):
    c.set_source_rgb(.03, .03, .04); c.paint()
    g = cairo.RadialGradient(VW / 2, VH / 2, 0, VW / 2, VH / 2, 1100); g.add_color_stop_rgba(0, *YEL, .08); g.add_color_stop_rgba(1, *YEL, 0); c.set_source(g); c.paint()
    if prm["mode"] == "flyin":
        u = eo(p(t, 0, d)); yaw = 2.2 - 1.9 * u; pitch = lerp(1.45, .95, u); dist = lerp(7.0, 2.2, u); f = 1000; cy0 = VH / 2
    else:  # chase: low camera skimming the ring
        yaw = -1.1 * t - .3; pitch = .62; dist = 1.9; f = 950; cy0 = VH / 2 - 40
    pr = ring_proj(yaw, pitch, dist, f, cy0)
    for i in range(-12, 13):
        a = .07 * (1 - abs(i) / 13)
        for q in ([pr(i * .25, .02, z * .25) for z in range(-12, 13)], [pr(z * .25, .02, i * .25) for z in range(-12, 13)]):
            pts = [x[:2] for x in q if x[2] > .1]
            if len(pts) > 1: R.poly(c, pts, 1, (1, 1, 1), 1.5, a)
    n = 300
    for rr, w, col, a in ((1.04, 2, (1, 1, 1), .35), (.96, 2, (1, 1, 1), .35), (1.0, 6, YEL, 1)):
        pts = [pr(rr * math.cos(2 * math.pi * j / n), 0, rr * math.sin(2 * math.pi * j / n)) for j in range(n + 1)]
        seg = []
        for x in pts:
            if x[2] > .15: seg.append(x[:2])
            elif len(seg) > 1: R.poly(c, seg, 1, col, w, a); seg = []
        if len(seg) > 1: R.poly(c, seg, 1, col, w, a)
    om = 2.5 if prm["mode"] == "flyin" else 5.0
    for sgn, col in ((1, (1, 1, 1)), (-1, YEL)):
        for j in range(60):
            th = sgn * om * t - sgn * j * .012; x = pr(math.cos(th), 0, math.sin(th))
            if x[2] > .15: R.dot(c, x[0], x[1], max(9 - j * .14, 1), col, 1 - j / 60)
    if prm["mode"] == "flyin": pop(c, t, d * .55, "54 MILES", VW / 2, 420, 150, YEL, 18)

def sc_mapzoom(c, t, d, prm):
    u = eio(p(t, 0, d * .8)); rad = lerp(1500, 330, u)
    k = math.cos(math.radians(32.4)); sc = rad / .1247
    def pr(lo, la): return VW / 2 + (lo + 96.87) * k * sc, VH / 2 - (la - 32.40) * sc
    c.set_source_rgb(.92, .90, .85); c.paint()
    r = random.Random(5)
    for i in range(70):
        y = r.uniform(-200, VH + 200); ph = r.uniform(0, 7); amp = r.uniform(8, 26); c.move_to(-10, y)
        for x in range(0, VW + 20, 16): c.line_to(x, y + amp * math.sin(x / r.uniform(70, 150) + ph))
        c.set_source_rgba(0, 0, 0, .07); c.set_line_width(1); c.stroke()
    for pts in ([(-96.80, 33.5), (-96.82, 32.78), (-96.86, 32.55), (-96.85, 32.39), (-96.95, 32.15), (-97.0, 31.3)],
                [(-97.32, 33.5), (-97.33, 32.75), (-97.1, 32.3), (-97.1, 31.3)], [(-98, 32.77), (-95.5, 32.77)]):
        q = [pr(*x) for x in pts]; c.move_to(*q[0]); [c.line_to(*x) for x in q[1:]]
        c.set_source_rgba(.25, .25, .25, .5); c.set_line_width(6); c.stroke()
    for lo, la, lab in ((-96.85, 32.39, "WAXAHACHIE"), (-96.80, 32.78, "DALLAS"), (-97.33, 32.75, "FORT WORTH")):
        x, y = pr(lo, la)
        if -100 < x < VW + 100 and -100 < y < VH + 100:
            c.arc(x, y, 11, 0, 2 * math.pi); c.set_source_rgb(.1, .1, .1); c.fill(); font(c, XB, 34); c.move_to(x + 18, y - 12); c.show_text(lab)
    SH.glow_circle(c, VW / 2, VH / 2, rad, YEL, 9)
    pop(c, t, d * .5, "BIGGER THAN", VW / 2, 330, 90, (1, 1, 1), 14); pop(c, t, d * .62, "A CITY", VW / 2, 450, 120, YEL, 16)

def sc_frost(c, t, d, prm):
    g = cairo.LinearGradient(0, 0, 0, VH); g.add_color_stop_rgb(0, .02, .06, .12); g.add_color_stop_rgb(1, .05, .16, .26); c.set_source(g); c.paint()
    r = random.Random(2)
    for i in range(260):
        x = r.uniform(0, VW); y = (r.uniform(0, VH) - t * r.uniform(60, 220)) % VH; s = r.uniform(1, 5)
        R.dot(c, x, y, s, (.8, .93, 1), r.uniform(.15, .6))
    val = int(round(lerp(20, -269, eo(p(t, 0, d * .7)))))
    outlined(c, f"{val}°C", VW / 2, 1000, 230, (.75, .92, 1.0), ow=20)
    pop(c, t, d * .55, "LIQUID HELIUM", VW / 2, 1150, 80, (1, 1, 1), 12)
    fr = cairo.RadialGradient(VW / 2, VH / 2, 500, VW / 2, VH / 2, 1200); fr.add_color_stop_rgba(0, 1, 1, 1, 0); fr.add_color_stop_rgba(1, .85, .95, 1, .35 * eo(p(t, 0, d)))
    c.set_source(fr); c.paint()

def sc_laps(c, t, d, prm):
    c.set_source_rgb(.03, .03, .04); c.paint()
    cx, cy, rr = VW / 2, 900, 380
    for j in range(40):
        a = t * 22 - j * .05
        c.new_sub_path(); c.arc(cx, cy, rr, a, a + .05); c.set_source_rgba(*YEL, 1 - j / 40); c.set_line_width(14); c.stroke()
    SH.glow_circle(c, cx, cy, rr, YEL, 3)
    n = int(lerp(0, 3442, eo(p(t, 0, d * .8))))
    outlined(c, f"{n:,}", cx, cy + 70, 200, (1, 1, 1), ow=18)
    pop(c, t, .2, "LAPS EVERY SECOND", cx, cy - rr - 90, 68, YEL, 12)

def sc_cost(c, t, d, prm):
    c.save(); c.translate(0, 120); SH.v_counter(c, t, d); c.restore()

def sc_cancel(c, t, d, prm):
    cover(c, R2.photo("capitol_hi", "default"), prm["fx"], prm["fy"]); shade(c, .3, .6)
    k = eo(p(t, .35, .55))
    if t > .35:
        c.save(); c.translate(VW / 2, 900); c.rotate(-.18); s = 1 + 2.5 * (1 - k); c.scale(s, s)
        font(c, BLACK, 112); w = c.text_extents("CANCELLED")[4]
        c.rectangle(-w / 2 - 30, -118, w + 60, 160); c.set_source_rgba(*RED, k); c.set_line_width(16); c.stroke()
        c.move_to(-w / 2, 12); c.set_source_rgba(*RED, k); c.show_text("CANCELLED"); c.restore()
    pop(c, t, .1, "1993", VW / 2, 470, 150, (1, 1, 1), 16)

def sc_money(c, t, d, prm):
    c.set_source_rgb(.04, .04, .04); c.paint(); c.set_source(R.textures()["hatch"]); c.paint()
    r = random.Random(7)
    for i in range(40):  # falling bills
        x = r.uniform(-50, VW); y = (r.uniform(-400, VH) + t * r.uniform(300, 700)) % (VH + 300) - 150
        c.save(); c.translate(x, y); c.rotate(r.uniform(-1, 1) + t * r.uniform(-2, 2))
        c.rectangle(-60, -28, 120, 56); c.set_source_rgba(.35, .55, .3, .55); c.fill(); c.restore()
    outlined(c, "$2,000,000,000", VW / 2, 900, 100, YEL, ow=14)
    if t > d * .45:
        k = eo(p(t, d * .45, d * .6))
        c.save(); c.translate(VW / 2, 1050); s = 1 + 1.5 * (1 - k); c.scale(s, s); outlined(c, "GONE", 0, 0, 220, RED, ow=20); c.restore()
        c.move_to(80, 940); c.line_to(80 + (VW - 160) * k, 820); c.set_source_rgb(*RED); c.set_line_width(18); c.stroke()

def sc_particles(c, t, d, prm):
    c.set_source_rgb(.06, .06, .06); c.paint(); c.set_source(R.textures()["hatch"]); c.paint()
    grid = R.GRID; sz, gap = 150, 26; x0 = (VW - 4 * sz - 3 * gap) / 2; y0 = 520
    for r_ in range(4):
        for k in range(4):
            c.save(); c.translate(x0 + k * (sz + gap), y0 + r_ * (sz + gap)); c.scale(sz / 70, sz / 70)
            R.tile(c, 0, 0, grid[r_][k], .55, (1, 1, 1)); c.restore()
    k = eo(p(t, .25, .6)); hx, hy = VW / 2, 1420
    g = cairo.RadialGradient(hx, hy, 0, hx, hy, 420); g.add_color_stop_rgba(0, *YEL, .35 * k); g.add_color_stop_rgba(1, *YEL, 0); c.set_source(g); c.paint()
    c.save(); c.translate(hx - 110, hy - 110); c.scale(220 / 70, 220 / 70); R.tile(c, 0, 0, "H", 1, YEL, fill=YEL if k > .5 else None, dash=k <= .5); c.restore()
    pop(c, t, .4, "HIGGS BOSON", VW / 2, 330, 110, YEL, 16)

def sc_clip(c, t, d, prm):
    key = prm["key"]
    if key not in VC: VC[key] = VClip(os.path.join(R2.FOOT, "clips", key + ".mp4"))
    c.set_source_surface(VC[key].frame(int(t * FPS)), 0, 0); c.paint(); shade(c, .25, .45)
    if key == "v_tunnel":
        r = random.Random(int(t * 15))
        for i in range(14):  # proton streaks rushing past the camera
            a = r.uniform(0, 2 * math.pi); r0 = r.uniform(80, 300); r1 = r0 + r.uniform(300, 900)
            c.move_to(VW / 2 + r0 * math.cos(a), 980 + r0 * math.sin(a)); c.line_to(VW / 2 + r1 * math.cos(a), 980 + r1 * math.sin(a))
            c.set_source_rgba(*YEL, .55); c.set_line_width(r.uniform(2, 6)); c.stroke()
        pop(c, t, .3, "99.9999999%", VW / 2, 480, 104, YEL, 14); pop(c, t, .45, "SPEED OF LIGHT", VW / 2, 580, 70, (1, 1, 1), 12)
    if key == "v_collision":
        pop(c, t, .2, "CERN \u00b7 GENEVA", VW / 2, 420, 120, (1, 1, 1), 14)
        fl = prm.get("flash", 99)
        if fl < t < fl + .3: c.set_source_rgba(1, 1, .95, .8 * (1 - (t - fl) / .3)); c.paint()

SCENE = {"photo": sc_photo, "dive": sc_dive, "water": sc_water, "ring": sc_ring, "mapzoom": sc_mapzoom, "frost": sc_frost,
         "laps": sc_laps, "cost": sc_cost, "cancel": sc_cancel, "money": sc_money, "particles": sc_particles, "clip": sc_clip}

def render_scene(sc, t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, VW, VH); c = cairo.Context(surf)
    c.set_source_rgb(0, 0, 0); c.paint()
    c.save(); camera(c, sc["cam"], t, sc["dur"], sc["n"]); SCENE[sc["name"]](c, t, sc["dur"], sc["prm"]); c.restore()
    if sc["name"] == "photo": post_photo(c, t, sc["dur"], sc["prm"])
    surf.flush()
    if sc["name"] in ("ring", "laps", "dive", "water", "mapzoom", "particles", "money"): bloom_v(surf)
    return surf

def bloom_v(surf, amount=.5):
    from scipy.ndimage import gaussian_filter
    from PIL import Image
    a = np.ndarray((VH, VW, 4), np.uint8, buffer=surf.get_data())
    small = a[::8, ::8, :3].astype(np.float32); lum = small.max(axis=2, keepdims=True)
    hi = gaussian_filter(np.clip((lum - 150) / 105, 0, 1) * small, sigma=(3, 3, 0))
    up = np.asarray(Image.fromarray(np.clip(hi, 0, 255).astype(np.uint8)).resize((VW, VH), Image.BILINEAR)).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3].astype(np.float32) + up * amount, 0, 255).astype(np.uint8); surf.mark_dirty()

def blit_blur(c, surf, dx, dy, z, steps, vec):
    """Draw a scene surface with offset/zoom and directional motion blur."""
    for i in range(steps):
        f = (i / max(steps - 1, 1) - .5)
        c.save(); c.translate(VW / 2 + dx + vec[0] * f, VH / 2 + dy + vec[1] * f); c.scale(z, z); c.translate(-VW / 2, -VH / 2)
        c.set_source_surface(surf, 0, 0); c.paint_with_alpha(1.0 / steps if i else 1.0); c.restore()

TD = .16  # half-length of a transition
def compose(c, scs, ws, T):
    j = max(i for i, s in enumerate(scs) if s["start"] <= T or i == 0)
    sc = scs[j]; t = T - sc["start"]
    # are we inside a transition window around a cut?
    nxt = scs[j + 1] if j + 1 < len(scs) else None
    if nxt and nxt["start"] - T < TD: a, b, tb = sc, nxt, T - nxt["start"]
    elif j > 0 and t < TD: a, b, tb = scs[j - 1], sc, t
    else: a = b = None
    if a is None:
        c.set_source_surface(render_scene(sc, t), 0, 0); c.paint()
    else:
        kind = TRANS[b["n"] % len(TRANS)]; u = (tb + TD) / (2 * TD)  # 0..1 across the cut
        sa = render_scene(a, min(T - a["start"], a["dur"] - .01)); sb = render_scene(b, max(tb, 0))
        c.set_source_rgb(0, 0, 0); c.paint()
        if kind.startswith("whip"):
            vx, vy = {"whipL": (-1, 0), "whipR": (1, 0), "whipU": (0, -1), "whipD": (0, 1)}[kind]
            L = VW if vy == 0 else VH; e = eio(u)
            blur = 260 * math.sin(math.pi * u)
            blit_blur(c, sa, vx * L * e, vy * L * e, 1, 7, (vx * blur, vy * blur))
            blit_blur(c, sb, -vx * L * (1 - e), -vy * L * (1 - e), 1, 7, (vx * blur, vy * blur))
        else:  # zoom through
            if u < .5: blit_blur(c, sa, 0, 0, 1 + 1.6 * eio(u * 2), 5, (0, 0))
            else: blit_blur(c, sb, 0, 0, 1.35 - .35 * eo((u - .5) * 2), 5, (0, 0))
            c.set_source_rgba(1, 1, 1, .35 * math.sin(math.pi * u)); c.paint()
    SH.caption(c, ws, T)
    c.set_source_surface(R.textures()["grain"][int(T * FPS) % 6], 0, 0); c.paint()
    c.set_source_surface(R.textures()["grain"][(int(T * FPS) + 3) % 6], 0, 1200); c.paint()

def render(work, foot, geo, out, still=None):
    R2.FOOT = foot; R.load_geo(geo)
    timing = json.load(open(os.path.join(work, "z_timing.json"))); scs = scenes(timing); ws = words(timing)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, VW, VH); c = cairo.Context(surf)
    if still:
        for item in still.split(";"):
            j, tt = item.split(","); j = int(j); T = scs[j]["start"] + scs[j]["dur"] * float(tt)
            compose(c, scs, ws, T); surf.write_to_png(f"{out}_{j:02d}.png")
        return
    total = int(math.ceil(timing["total"] * FPS))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(total):
        compose(c, scs, ws, fi / FPS); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait(); print("wrote", out, total, "frames")

# ------------------------------------------------------------------ sound
def sound(work, out):
    import soundfile as sf
    from scipy.signal import butter, sosfilt, resample_poly
    SR = 48000; timing = json.load(open(os.path.join(work, "z_timing.json"))); scs = scenes(timing)
    N = int((timing["total"] + .3) * SR); rng = np.random.default_rng(11); tt = np.arange(N) / SR
    lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
    bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
    def add(buf, x, t0, g=1.0):
        i = int(t0 * SR)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(buf) - i)
        if n > 0: buf[i:i + n] += g * x[:n]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    bpm = 120; beat = 60 / bpm
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-np.arange(int(.3 * SR)) / SR * 30)) / SR) * np.exp(-np.arange(int(.3 * SR)) / SR * 12)
    hat = bp(rng.standard_normal(int(.035 * SR)), 6000, 14000) * np.exp(-np.arange(int(.035 * SR)) / SR * 140)
    music = np.zeros(N); b = 0
    while b * beat / 2 < timing["total"]:
        t0 = b * beat / 2
        if b % 2 == 0: add(music, kick, t0, 1.0)
        add(music, hat, t0, .3 if b % 2 else .18); b += 1
    bass_notes = [38, 38, 34, 36]; seg = beat * 4
    for i in range(int(timing["total"] / seg) + 1):
        x = np.arange(int(seg * SR)) / SR; f = hz(bass_notes[i % 4])
        y = (np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x)) * np.minimum(1, x * 20) * np.exp(-x * .6)
        add(music, lp(y, 400), i * seg, .6)
    fx = np.zeros(N)
    def whoosh(sec=.32):
        x = np.arange(int(sec * SR)) / SR; return bp(rng.standard_normal(len(x)), 500, 5000) * np.sin(np.pi * x / sec) ** 2
    def boom():
        x = np.arange(int(1.6 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(30 + 70 * np.exp(-x * 7)) / SR) * np.exp(-x * 2.5)
    def ding():
        x = np.arange(int(.25 * SR)) / SR; return np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 20)
    for s in scs:
        if s["n"]: add(fx, whoosh(), s["start"] - TD, .5)
        nm = s["name"]
        if nm in ("cancel",): add(fx, boom(), s["start"] + .35, .8)
        if nm == "money": add(fx, boom(), s["start"] + s["dur"] * .45, .8)
        if nm == "photo" and s["prm"].get("tag"): add(fx, boom(), s["start"] + .2, .5)
        if nm == "laps":
            for q in range(18): add(fx, ding(), s["start"] + q * s["dur"] * .045, .15)
        if nm == "clip" and s["prm"]["key"] == "v_collision": add(fx, boom(), s["start"] + s["prm"].get("flash", .5), .9)
        if nm == "dive": add(fx, whoosh(s["dur"] * .8), s["start"], .5)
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
    m = sys.argv[1]
    if m == "voice": voice(sys.argv[2], sys.argv[3])
    elif m == "prep": prep(sys.argv[2], sys.argv[3], sys.argv[4])
    elif m == "render":
        still = sys.argv[sys.argv.index("--still") + 1] if "--still" in sys.argv else None
        render(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], still)
    elif m == "sound": sound(sys.argv[2], sys.argv[3])
