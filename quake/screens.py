"""The 2D artwork drawn with PIL: the TV's news graphics (the tiny quake, then the cracked screen with the
even tinier aftershock), the base-isolation blueprint, the stop sign. All generic: no real channel."""
import math, os, random

from PIL import Image, ImageDraw, ImageFont

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
COND = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
OUT = os.path.join(os.environ["QS_SCRATCH"], "screens")


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient(W, H, top, bottom):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for i in range(H):
        u = i / max(1, H - 1)
        d.line((0, i, W, i), fill=tuple(int(a + (b - a) * u) for a, b in zip(top, bottom)))
    return im


def _seismo(d, x0, y0, x1, y1, amp, seed, col=(255, 214, 80), width=6):
    r = random.Random(seed)
    pts = []
    n = 220
    for i in range(n + 1):
        u = i / n
        env = math.exp(-((u - 0.52) / 0.12) ** 2) * amp + 0.04
        pts.append((x0 + (x1 - x0) * u, (y0 + y1) / 2 + (y1 - y0) / 2 * env * r.uniform(-1, 1)))
    d.line(pts, fill=col, width=width, joint="curve")


def tv_news(path, mag, head, sub, cracked=False, W=1600, H=920):
    im = gradient(W, H, (30, 32, 38), (52, 56, 66))
    d = ImageDraw.Draw(im, "RGBA")
    # the seismograph panel on the right
    x0, y0, x1, y1 = 1050, 130, 1540, 520
    d.rectangle((x0, y0, x1, y1), fill=(12, 14, 18, 200), outline=(90, 96, 110), width=3)
    for k in range(1, 6):
        y = y0 + (y1 - y0) * k / 6
        d.line((x0, y, x1, y), fill=(255, 255, 255, 22), width=2)
    _seismo(d, x0 + 16, y0 + 30, x1 - 16, y1 - 30, 0.55 if not cracked else 0.3, 3 if not cracked else 8)
    d.text(((x0 + x1) // 2, y1 + 40), "SEISMOGRAPH", font=font(BOLD, 34), fill=(200, 206, 218), anchor="mm")
    # BREAKING tag, the headline, the magnitude
    d.rectangle((60, 130, 430, 206), fill=(214, 26, 30))
    d.text((245, 168), "BREAKING" if not cracked else "UPDATE", font=font(BOLD, 48), fill=(255, 255, 255), anchor="mm")
    d.text((60, 240), head[0], font=font(BOLD, 104), fill=(255, 255, 255))
    d.text((60, 360), head[1], font=font(BOLD, 104), fill=(255, 255, 255))
    d.rectangle((60, 506, 640, 600), fill=(255, 214, 80))
    d.text((80, 553), f"MAGNITUDE {mag}", font=font(BOLD, 58), fill=(26, 28, 34), anchor="lm")
    # lower third and ticker
    d.rectangle((0, H - 170, W, H - 80), fill=(240, 242, 246))
    d.rectangle((0, H - 170, 160, H - 80), fill=(214, 26, 30))
    d.text((80, H - 125), "LIVE", font=font(BOLD, 52), fill=(255, 255, 255), anchor="mm")
    d.text((190, H - 125), sub, font=font(BOLD, 50), fill=(20, 24, 34), anchor="lm")
    d.rectangle((0, H - 80, W, H), fill=(18, 20, 26))
    d.text((40, H - 40), "SECURE HEAVY FURNITURE  •  CHECK FOR GAS LEAKS  •  NO DAMAGE REPORTED",
           font=font(BOLD, 34), fill=(255, 214, 80), anchor="lm")
    if cracked:
        _crack(im, (int(W * 0.36), int(H * 0.42)))
    im.save(path)
    return path


def _crack(im, c):
    """A smashed-screen web radiating from c: dark-edged white lines, a few dead-pixel bands."""
    d = ImageDraw.Draw(im, "RGBA")
    r = random.Random(5)
    W, H = im.size
    for k in range(4):
        x = r.randint(0, W)
        d.rectangle((x, 0, x + r.randint(3, 10), H), fill=(r.choice((255, 40)), r.choice((40, 255)), 255, 150))
    for k in range(17):
        a = 2 * math.pi * k / 17 + r.uniform(-0.15, 0.15)
        p = c
        L = r.uniform(300, 1300)
        pts = [p]
        steps = 7
        for s_ in range(steps):
            a += r.uniform(-0.35, 0.35)
            seg = L / steps
            p = (p[0] + math.cos(a) * seg, p[1] + math.sin(a) * seg)
            pts.append(p)
        d.line(pts, fill=(0, 0, 0, 200), width=9)
        d.line(pts, fill=(235, 240, 250, 235), width=3)
    for ring in (60, 130, 230):
        pts = []
        for k in range(19):
            a = 2 * math.pi * k / 18
            rr = ring * r.uniform(0.8, 1.2)
            pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr * 0.85))
        d.line(pts, fill=(0, 0, 0, 160), width=6)
        d.line(pts, fill=(235, 240, 250, 210), width=2)
    d.ellipse((c[0] - 26, c[1] - 22, c[0] + 26, c[1] + 22), fill=(10, 10, 12, 255))


def blueprint(path, W=1400, H=1000):
    """BASE ISOLATION: the house on springs, shock absorbers and ball bearings, in white on blueprint blue."""
    im = Image.new("RGB", (W, H), (22, 70, 140))
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, W, 40):
        d.line((x, 0, x, H), fill=(255, 255, 255, 26 if x % 200 else 50), width=1)
    for y in range(0, H, 40):
        d.line((0, y, W, y), fill=(255, 255, 255, 26 if y % 200 else 50), width=1)
    wc = (235, 242, 255)
    d.rectangle((24, 24, W - 24, H - 24), outline=wc, width=4)
    d.text((W // 2, 92), "BASE ISOLATION", font=font(BOLD, 74), fill=wc, anchor="mm")
    # the house elevation
    hx0, hx1, hy1 = 420, 980, 640
    d.rectangle((hx0, 330, hx1, hy1), outline=wc, width=5)
    d.polygon([(hx0 - 20, 330), (hx1 + 20, 330), ((hx0 + hx1) // 2, 190)], outline=wc, width=5)
    d.rectangle((hx0 + 50, 400, hx0 + 210, 560), outline=wc, width=4)
    d.rectangle((hx1 - 150, 450, hx1 - 70, hy1), outline=wc, width=4)
    d.line((hx0 - 10, hy1 + 8, hx1 + 10, hy1 + 8), fill=wc, width=6)
    # springs, shocks, balls, the ground
    for i, x in enumerate((hx0 + 40, (hx0 + hx1) // 2, hx1 - 40)):
        pts = []
        for k in range(41):
            u = k / 40
            pts.append((x + 26 * math.sin(u * 2 * math.pi * 5), hy1 + 16 + u * 110))
        d.line(pts, fill=wc, width=4)
        d.rectangle((x + 46, hy1 + 18, x + 62, hy1 + 80), outline=wc, width=3)
        d.line((x + 54, hy1 + 80, x + 54, hy1 + 126), fill=wc, width=3)
        d.ellipse((x - 30, hy1 + 128, x + 30, hy1 + 188), outline=wc, width=4)
    d.line((120, hy1 + 192, W - 120, hy1 + 192), fill=wc, width=6)
    for x in range(130, W - 120, 30):
        d.line((x, hy1 + 194, x - 20, hy1 + 214), fill=wc, width=2)
    # callouts
    f = font(BOLD, 36)
    for (tx, ty, px, py, s) in ((140, 700, hx0 + 20, hy1 + 70, "SPRINGS"), (1000, 690, hx1 + 10, hy1 + 50, "SHOCKS"),
                                 (1010, 900, hx1 - 10, hy1 + 160, "BALL BEARINGS")):
        d.text((tx, ty), s, font=f, fill=wc)
        d.line((tx + (0 if tx < W // 2 else -6), ty + 22, px, py), fill=wc, width=2)
    d.text((W - 60, H - 60), "SHEET 1 / 1", font=font(REG, 28), fill=wc, anchor="rm")
    d.text((60, H - 60), "SCALE 1:50", font=font(REG, 28), fill=wc, anchor="lm")
    im.save(path)
    return path


def stop_image():
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "stop.png")
    if os.path.exists(path):
        return path
    S_ = 512
    im = Image.new("RGB", (S_, S_), (170, 14, 12))
    d = ImageDraw.Draw(im)
    pts = [(S_ / 2 + S_ * 0.47 * math.cos(math.radians(22.5 + 45 * k)), S_ / 2 - S_ * 0.47 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    d.polygon(pts, outline=(245, 245, 245), width=14)
    d.text((S_ / 2, S_ / 2 + 6), "STOP", font=font(BOLD, 150), fill=(245, 245, 245), anchor="mm")
    im.save(path)
    return path


def all_images():
    os.makedirs(OUT, exist_ok=True)
    P = {}
    P["tv"] = tv_news(os.path.join(OUT, "tv_quake.png"), "2.1", ("MINOR", "EARTHQUAKE"), "No damage reported")
    P["tv_crack"] = tv_news(os.path.join(OUT, "tv_after.png"), "1.4", ("AFTERSHOCK", "EVEN SMALLER"), "Nothing to worry about", cracked=True)
    P["blueprint"] = blueprint(os.path.join(OUT, "blueprint.png"))
    P["stop"] = stop_image()
    return P


if __name__ == "__main__":
    print(all_images())
