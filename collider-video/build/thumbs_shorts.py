"""9:16 cover thumbnails (1080x1920) for the five Shorts.

usage: python thumbs_shorts.py ASSET_DIR OUT_DIR
Key text sits between y=300 and y=1000 so the Shorts title, buttons and captions never cover it.
"""
import cairo, math, os, random, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import render2 as R2
import thumbs as TH

VW, VH = 1080, 1920
YEL = (1.0, 0.76, 0.05); RED = (0.93, 0.12, 0.12); ICE = (.62, .88, 1.0); WHITE = (1, 1, 1)
BLACK = "Inter Display Black"

def load(path, grade=None, w=VW, h=VH, fx=.5, fy=.5):
    im = Image.open(path).convert("RGB"); iw, ih = im.size
    sc = max(w / iw, h / ih); nw, nh = int(iw * sc + 1), int(ih * sc + 1)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0 = int((nw - w) * fx); y0 = int((nh - h) * fy); im = im.crop((x0, y0, x0 + w, y0 + h))
    a = np.asarray(im)
    if grade: a = R2.grade_arr(a, grade)
    return R2.to_surface(a)

def text(c, s, y, size, col, x=VW / 2, ow=22):
    TH.font(c, BLACK, size); w = c.text_extents(s)[4]
    if w > VW - 70: size = size * (VW - 70) / w; TH.font(c, BLACK, size); w = c.text_extents(s)[4]
    TH.stroke_text(c, s, x - w / 2, y, size, col, ow=ow)

def top_shade(c, a=.65):
    g = cairo.LinearGradient(0, 0, 0, 1100); g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.paint()

def radiation(c, cx, cy, r, col=YEL, glow=True):
    if glow:
        g = cairo.RadialGradient(cx, cy, r * .3, cx, cy, r * 2.2); g.add_color_stop_rgba(0, *col, .55); g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g); c.paint()
    c.arc(cx, cy, r, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
    c.set_source_rgb(.05, .05, .05)
    for k in range(3):
        a0 = -math.pi / 2 + k * 2 * math.pi / 3 - math.pi / 6
        c.move_to(cx, cy); c.arc(cx, cy, r * .82, a0, a0 + math.pi / 3); c.close_path(); c.fill()
    c.arc(cx, cy, r * .26, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
    c.arc(cx, cy, r * .17, 0, 2 * math.pi); c.set_source_rgb(.05, .05, .05); c.fill()

def missile(c, x, y, s=1.0):
    g = cairo.RadialGradient(x, y - 50 * s, 0, x, y - 50 * s, 120 * s); g.add_color_stop_rgba(0, 1, .2, .1, .55); g.add_color_stop_rgba(1, 1, .2, .1, 0)
    c.set_source(g); c.paint()
    c.move_to(x - 16 * s, y); c.line_to(x - 16 * s, y - 110 * s); c.line_to(x, y - 150 * s); c.line_to(x + 16 * s, y - 110 * s); c.line_to(x + 16 * s, y)
    c.close_path(); c.set_source_rgb(.95, .15, .12); c.fill_preserve(); c.set_source_rgb(1, 1, 1); c.set_line_width(3); c.stroke()

# ------------------------------------------------------------------ designs
def iceworm(c, a):
    c.set_source_surface(load(os.path.join(a, "tb/bg_ice.png"), "cold"), 0, 0); c.paint(); top_shade(c)
    # ice cut-away with glowing missile tunnels
    top = 1180; r = random.Random(2)
    c.move_to(0, top)
    for x in range(0, VW + 30, 30): c.line_to(x, top + r.uniform(-14, 14))
    c.line_to(VW, VH); c.line_to(0, VH); c.close_path()
    g = cairo.LinearGradient(0, top, 0, VH); g.add_color_stop_rgb(0, .78, .9, .98); g.add_color_stop_rgb(1, .25, .45, .62)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*ICE); c.set_line_width(4); c.stroke()
    for row in range(2):
        y = 1330 + row * 260; c.rectangle(60, y - 160, VW - 120, 175); c.set_source_rgba(.05, .07, .1, .92); c.fill()
        for k in range(7): missile(c, 140 + k * 135, y, .95)
    text(c, "SECRET PLAN:", 320, 90, YEL, ow=14)
    text(c, "600 NUKES", 520, 200, RED)
    text(c, "UNDER THE ICE", 700, 130, WHITE)
    TH.arrow(c, 860, 760, 820, 1150, RED, 34)

def habakkuk(c, a):
    c.set_source_surface(load(os.path.join(a, "tb/bg_ice2.png"), "cold"), 0, 0); c.paint(); top_shade(c, .7)
    ice = load(os.path.join(a, "tb/bg_ice.png"), None)
    # big aircraft-carrier silhouette carved from ice
    def hull():
        c.move_to(20, 1010); c.line_to(1060, 1010); c.line_to(1000, 1250); c.line_to(90, 1250); c.close_path()
        c.rectangle(700, 860, 170, 150); c.rectangle(740, 800, 60, 60)
    g = cairo.RadialGradient(540, 1120, 100, 540, 1120, 760); g.add_color_stop_rgba(0, *ICE, .55); g.add_color_stop_rgba(1, *ICE, 0)
    c.set_source(g); c.paint()
    c.save(); hull(); c.clip(); c.set_source_surface(ice, 0, -260); c.paint()
    c.set_source_rgba(.85, .96, 1, .55); c.paint()
    for i in range(14):  # ice cracks
        r = random.Random(i); x = r.uniform(40, 1040); c.move_to(x, 1010)
        for k in range(4): x += r.uniform(-40, 40); c.line_to(x, 1010 + (k + 1) * 60)
        c.set_source_rgba(.4, .65, .85, .7); c.set_line_width(3); c.stroke()
    c.restore()
    hull(); c.set_source_rgb(1, 1, 1); c.set_line_width(7); c.stroke()
    c.move_to(40, 1010); c.line_to(690, 1010); c.set_source_rgb(.2, .3, .4); c.set_line_width(4); c.set_dash([30, 20]); c.stroke(); c.set_dash([])
    for k in range(4):  # planes on deck
        x = 120 + k * 140; y = 985
        c.move_to(x, y); c.line_to(x + 90, y); c.move_to(x + 45, y - 30); c.line_to(x + 45, y + 30)
        c.set_source_rgb(.12, .14, .2); c.set_line_width(14); c.stroke()
    TH.label_box(c, "2,000 FT LONG", 540, 1300, 64, "yellow", anchor="c")
    text(c, "WARSHIP", 470, 210, WHITE)
    text(c, "MADE OF ICE", 680, 160, ICE)

def bomber(c, a):
    c.set_source_surface(load(os.path.join(a, "stills/nb_contrails.jpg"), "default", fx=.55, fy=.5), 0, 0); c.paint(); top_shade(c, .7)
    cx, cy = 540, 1210
    c.arc(cx, cy, 190, 0, 2 * math.pi); c.set_source_rgb(*RED); c.set_line_width(16); c.stroke()
    radiation(c, cx, cy, 110)
    text(c, "NUCLEAR", 460, 220, YEL)
    text(c, "PLANE", 690, 230, WHITE)
    text(c, "LIVE REACTOR ON BOARD", 860, 74, WHITE, ow=12)

def starfish(c, a):
    c.set_source_rgb(0, 0, .02); c.paint()
    r = random.Random(4)
    for i in range(400):
        x, y = r.uniform(0, VW), r.uniform(0, VH); c.arc(x, y, r.uniform(.6, 2.4), 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, r.uniform(.2, .9)); c.fill()
    cx, cy, rr = 540, 2950, 1700
    g = cairo.RadialGradient(cx, cy, rr - 60, cx, cy, rr + 160); g.add_color_stop_rgba(0, .3, .6, 1, 1); g.add_color_stop_rgba(1, .3, .6, 1, 0)
    c.set_source(g); c.paint(); c.arc(cx, cy, rr, 0, 2 * math.pi); c.set_source_rgb(.03, .12, .28); c.fill()
    fx, fy = 540, 1130
    g = cairo.RadialGradient(fx, fy, 0, fx, fy, 900); g.add_color_stop_rgba(0, 1, 1, .95, 1); g.add_color_stop_rgba(.12, 1, .9, .6, .95)
    g.add_color_stop_rgba(.4, 1, .45, .15, .55); g.add_color_stop_rgba(1, .9, .1, .1, 0); c.set_source(g); c.paint()
    for i in range(3):
        c.arc(fx, fy, 240 + i * 120, 0, 2 * math.pi); c.set_source_rgba(1, .8, .4, .35 - i * .1); c.set_line_width(6); c.stroke()
    # real photo inset
    ph = load(os.path.join(a, "stills/sp_plane.jpg"), None, 300, 300)
    c.save(); c.translate(830, 1520); c.rotate(.06)
    c.rectangle(-162, -162, 324, 364); c.set_source_rgb(.95, .94, .9); c.fill()
    c.set_source_surface(ph, -150, -150); c.paint()
    TH.font(c, "Inter Display ExtraBold", 30); c.set_source_rgb(.1, .1, .1); c.move_to(-130, 190); c.show_text("REAL PHOTO, 1962"); c.restore()
    text(c, "THEY NUKED", 440, 170, WHITE)
    text(c, "SPACE", 680, 270, YEL)

def peigneur(c, a):
    c.set_source_surface(load(os.path.join(a, "tb/bg_whirl.png"), "default"), 0, 0); c.paint(); top_shade(c, .7)
    cx, cy = 560, 1250
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, 380); g.add_color_stop_rgba(0, 0, 0, 0, .8); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.paint()
    for i in range(6):  # swirl lines into the hole
        c.save(); c.translate(cx, cy); c.rotate(i * math.pi / 3)
        c.move_to(360, 0); c.curve_to(300, 200, 80, 160, 0, 0); c.set_source_rgba(1, 1, 1, .5); c.set_line_width(8); c.stroke(); c.restore()
    # drilling rig tipping into the vortex
    c.save(); c.translate(cx + 40, cy - 60); c.rotate(.42)
    c.rectangle(-170, 0, 340, 60); c.set_source_rgb(.95, .78, .1); c.fill_preserve(); c.set_source_rgb(0, 0, 0); c.set_line_width(5); c.stroke()
    c.set_line_width(16); c.set_source_rgb(1, 1, 1)
    c.move_to(-120, 0); c.line_to(-25, -420); c.line_to(25, -420); c.line_to(120, 0); c.stroke()
    c.set_line_width(9)
    for k in range(1, 6):
        y = -k * 70; w = 120 - k * 18
        c.move_to(-w, y); c.line_to(w, y); c.stroke()
        c.move_to(-w, y); c.line_to(w - 18, y - 70); c.stroke()
    c.restore()
    text(c, "LAKE", 450, 240, WHITE)
    text(c, "VANISHED", 680, 200, YEL)
    TH.arrow(c, 860, 760, 680, 1100, RED, 34)

def main():
    a, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    for name, fn in (("iceworm", iceworm), ("habakkuk", habakkuk), ("bomber", bomber), ("starfish", starfish), ("peigneur", peigneur)):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, VW, VH); c = cairo.Context(surf); fn(c, a); surf.flush()
        arr = np.ndarray((VH, VW, 4), np.uint8, buffer=surf.get_data())
        Image.fromarray(arr[..., [2, 1, 0]]).save(os.path.join(out, f"thumb_{name}.jpg"), quality=93); print("wrote", name)

if __name__ == "__main__":
    main()
