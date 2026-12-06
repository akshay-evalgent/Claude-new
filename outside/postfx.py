"""The drone-feed look for the "see" and "street" shots: a slightly crunchy, cool, wide-lens video feed
with grain, vignette, edge fringing and a short signal glitch when the link comes up, plus the pilot's
on-screen display (REC dot and running clock, battery, signal bars, altitude/distance/speed read-outs,
a centre reticle and corner brackets). Every other frame passes through untouched.

usage: python3 -I postfx.py SRC_DIR DST_DIR          grade a rendered sequence (fNNNN.png) into DST_DIR
       python3 -I postfx.py --still IN.png FRAME OUT.png
"""
import os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline as T

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FEED = ("see", "street")
# rough drone altitude (m) and distance from home (m) through each feed shot, for the read-outs
ALT = {"see": [(0.0, 3.4), (1.0, 1.8)], "street": [(0.0, 1.8), (0.3, 4.4), (0.65, 7.0), (1.0, 9.4)]}
DIST = {"see": [(0.0, 7.4), (1.0, 4.2)], "street": [(0.0, 4.2), (1.0, 6.1)]}


def shot_of(frame):
    for name, t0, t1, v in T.SHOTS:
        if T.f(t0) <= frame < T.f(t1):
            return name, (frame - T.f(t0)) / max(1, T.f(t1) - 1 - T.f(t0))
    return None, 0.0


def interp(tab, u):
    if u <= tab[0][0]:
        return tab[0][1]
    for (u0, a), (u1, b) in zip(tab, tab[1:]):
        if u <= u1:
            k = (u - u0) / max(1e-6, u1 - u0); k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return tab[-1][1]


def grade(im, frame, name, u):
    W, H = im.size
    a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    rng = np.random.default_rng(frame * 7919)
    # a cool, slightly flat video grade
    L = a @ np.array([0.3, 0.59, 0.11], np.float32)
    a = L[..., None] + (a - L[..., None]) * 0.82
    a = np.clip((a - 0.02) * 1.08, 0, 1) ** 0.96
    a = a * np.array([0.97, 1.0, 1.04], np.float32)
    # small-sensor softness, then a touch of sharpening (the crunchy look of a compressed feed)
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    img = img.resize((int(W * 0.6), int(H * 0.6)), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
    a = np.asarray(img, dtype=np.float32) / 255.0
    # edge fringing: red and blue pulled apart towards the frame edges
    sh = max(1, W // 360)
    a[..., 0] = 0.5 * a[..., 0] + 0.5 * np.roll(a[..., 0], sh, axis=1)
    a[..., 2] = 0.5 * a[..., 2] + 0.5 * np.roll(a[..., 2], -sh, axis=1)
    # grain, vignette
    a = a + rng.normal(0, 0.028, a.shape[:2]).astype(np.float32)[..., None]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    a = a * (1 - 0.22 * np.clip(r2 - 0.3, 0, None))[..., None]
    # the link comes up: a few frames of blocky, torn signal at the start of the feed
    k0 = frame - T.f(T.SHOT["see"][0])
    if name == "see" and k0 < 5:
        blk = max(4, W // 40)
        small = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W // blk, H // blk), Image.NEAREST)
        a = np.asarray(small.resize((W, H), Image.NEAREST), np.float32) / 255.0
        for _ in range(6):
            y0 = int(rng.integers(0, H - 30)); hgt = int(rng.integers(6, 30))
            a[y0:y0 + hgt] = np.roll(a[y0:y0 + hgt], int(rng.integers(-W // 6, W // 6)), axis=1)
        a = a * (0.35 + 0.15 * k0)
    elif rng.random() < 0.06:                       # an occasional thin tear
        y0 = int(rng.integers(0, H - 8)); a[y0:y0 + 4] = np.roll(a[y0:y0 + 4], int(rng.integers(-10, 10)), axis=1)
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

    # ---------------------------------------------------------------- on-screen display
    d = ImageDraw.Draw(out)
    fs = max(12, int(W * 0.036))
    font = ImageFont.truetype(FONT, fs)
    small_f = ImageFont.truetype(FONT, max(10, int(fs * 0.78)))
    pad = int(W * 0.055)
    white = (236, 240, 236)

    def text(xy, s, anchor="la", f=font, fill=white):
        d.text((xy[0] + 2, xy[1] + 2), s, font=f, fill=(0, 0, 0), anchor=anchor)
        d.text(xy, s, font=f, fill=fill, anchor=anchor)

    secs = 2 * 60 + 9 + int((frame - T.f(T.SHOT["see"][0])) / T.FPS)
    if (frame // 12) % 2 == 0:
        r = int(fs * 0.34)
        cx, cy = pad + r, pad + fs // 2 + 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(235, 30, 25))
    text((pad + int(fs * 0.95), pad), "REC %02d:%02d" % (secs // 60, secs % 60))
    # battery
    bw, bh = int(fs * 1.7), int(fs * 0.8)
    bx, by = W - pad - bw, pad + int(fs * 0.12)
    d.rectangle((bx, by, bx + bw, by + bh), outline=white, width=max(2, W // 400))
    d.rectangle((bx + bw, by + bh // 4, bx + bw + max(3, W // 220), by + 3 * bh // 4), fill=white)
    lvl = 0.23
    d.rectangle((bx + 4, by + 4, bx + 4 + int((bw - 8) * lvl), by + bh - 4), fill=(240, 170, 40))
    text((bx - int(fs * 0.4), pad), "23%", anchor="ra", fill=(240, 190, 70))
    # signal bars
    sx = pad; sy = pad + int(fs * 2.4)
    for i in range(4):
        hh = int(fs * (0.3 + 0.22 * i))
        col = white if i < 3 else (120, 120, 120)
        d.rectangle((sx + i * int(fs * 0.4), sy - hh, sx + i * int(fs * 0.4) + int(fs * 0.26), sy), fill=col)
    text((sx + int(fs * 1.8), sy - int(fs * 0.9)), "HD", f=small_f)
    # mode
    text((W - pad, pad + int(fs * 1.6)), "1080p", anchor="ra", f=small_f)
    # read-outs
    alt = interp(ALT[name], u); dist = interp(DIST[name], u)
    spd = abs(interp(ALT[name], min(1.0, u + 0.02)) - alt) * 50 * T.FPS / max(1, T.f(T.SHOT[name][1]) - T.f(T.SHOT[name][0]))
    yb = H - pad - int(fs * 1.25)
    text((pad, yb), "H %.1fm" % alt)
    text((W // 2, yb), "D %.1fm" % dist, anchor="ma")
    text((W - pad, yb), "%.1fm/s" % spd, anchor="ra")
    # reticle
    cx, cy = W // 2, H // 2
    k = int(W * 0.035); g = int(W * 0.012); t = max(2, W // 360)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.line((cx + dx * g, cy + dy * g, cx + dx * (g + k), cy + dy * (g + k)), fill=white, width=t)
    # corner brackets
    k = int(W * 0.07)
    for (x, y, sx_, sy_) in ((pad // 2, pad // 2, 1, 1), (W - pad // 2, pad // 2, -1, 1), (pad // 2, H - pad // 2, 1, -1), (W - pad // 2, H - pad // 2, -1, -1)):
        d.line((x, y, x + sx_ * k, y), fill=white, width=t)
        d.line((x, y, x, y + sy_ * k), fill=white, width=t)
    # a low battery warning that starts blinking towards the end of the feed
    if name == "street" and u > 0.55 and (frame // 8) % 2 == 0:
        text((W // 2, pad + int(fs * 3.4)), "LOW BATTERY", anchor="ma", fill=(240, 80, 60))
    return out


def process(src, dst, frame):
    name, u = shot_of(frame)
    if name in FEED:
        grade(Image.open(src), frame, name, u).save(dst)
        return True
    if os.path.lexists(dst):
        os.remove(dst)
    os.symlink(os.path.abspath(src), dst)
    return False


if __name__ == "__main__":
    if sys.argv[1] == "--still":
        fr = int(sys.argv[3]); name, u = shot_of(fr)
        grade(Image.open(sys.argv[2]), fr, name if name in FEED else "see", u).save(sys.argv[4])
    else:
        src, dst = sys.argv[1], sys.argv[2]
        os.makedirs(dst, exist_ok=True)
        n = 0
        for fn in sorted(os.listdir(src)):
            m = re.match(r"f(\d{4})\.png$", fn)
            if m and os.path.getsize(os.path.join(src, fn)) > 0:
                n += process(os.path.join(src, fn), os.path.join(dst, fn), int(m.group(1)))
        print("graded", n, "drone-feed frames")
