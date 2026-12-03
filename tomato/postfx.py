"""The night-camera look for the "footage" and "you" shots: infrared mono, soft low-res optics, grain,
vignette, faint scanlines and the CCTV overlay (camera name, date, running clock, blinking REC dot,
digital zoom read-out). Every other frame passes through untouched.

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
CCTV = {"footage": ("CAM 1  GARDEN", 3 * 3600 + 12 * 60 + 41), "you": ("CAM 2  GARDEN", 3 * 3600 + 12 * 60 + 58)}


def shot_of(frame):
    for name, t0, t1, v in T.SHOTS:
        if T.f(t0) <= frame < T.f(t1):
            return name, (frame - T.f(t0)) / max(1, T.f(t1) - 1 - T.f(t0))
    return None, 0.0


def grade(im, frame, name, u):
    W, H = im.size
    a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    L = a @ np.array([0.3, 0.59, 0.11], np.float32)
    L = np.clip((L - 0.03) * 1.5, 0, 1) ** 0.8
    # soft optics: through a smaller sensor and back
    small = Image.fromarray((L * 255).astype(np.uint8)).resize((int(W * 0.42), int(H * 0.42)), Image.BILINEAR)
    L = np.asarray(small.resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    L = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
    rng = np.random.default_rng(frame * 7919)
    L = L + rng.normal(0, 0.055, L.shape).astype(np.float32) * (0.6 + 0.4 * (1 - L))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    L = L * (1 - 0.32 * np.clip(r2 - 0.25, 0, None))
    L = L * (1 - 0.06 * ((yy.astype(np.int32) // 2) % 2))
    if rng.random() < 0.12:                          # an occasional horizontal tear
        y0 = int(rng.integers(0, H - 12)); L[y0:y0 + 6] = np.roll(L[y0:y0 + 6], int(rng.integers(-14, 14)), axis=1)
    L = np.clip(L, 0, 1)
    rgb = np.stack([L * 0.93, L * 1.0, L * 0.95], -1)
    out = Image.fromarray((rgb * 255).astype(np.uint8))
    # overlay
    d = ImageDraw.Draw(out)
    fs = max(12, int(W * 0.042))
    font = ImageFont.truetype(FONT, fs)
    label, t0s = CCTV[name]
    secs = t0s + int((frame - T.f(T.SHOT[name][0])) / T.FPS)
    clock = "%02d:%02d:%02d AM" % (secs // 3600, secs // 60 % 60, secs % 60)
    pad = int(W * 0.05)

    def text(xy, s, anchor="la"):
        d.text((xy[0] + 2, xy[1] + 2), s, font=font, fill=(0, 0, 0), anchor=anchor)
        d.text(xy, s, font=font, fill=(235, 240, 235), anchor=anchor)
    text((pad, pad), label)
    text((pad, pad + int(fs * 1.35)), "08-14-2026")
    text((pad, H - pad - int(fs * 1.2)), clock)
    if (frame // 12) % 2 == 0:
        r = int(fs * 0.38)
        cx, cy = W - pad - int(fs * 2.6), pad + fs // 2 + 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(235, 30, 25))
    text((W - pad, pad), "REC", anchor="ra")
    if name == "you":
        z = (16 + 34 * min(1.0, max(0.0, (u - 0.08) / 0.3)) ** 2 * (3 - 2 * min(1.0, max(0.0, (u - 0.08) / 0.3)))) / 16
        text((W - pad, H - pad - int(fs * 1.2)), "ZOOM x%.1f" % z, anchor="ra")
    # corner brackets
    k = int(W * 0.07); t = max(2, W // 300)
    for (x, y, sx, sy) in ((pad // 2, pad // 2, 1, 1), (W - pad // 2, pad // 2, -1, 1), (pad // 2, H - pad // 2, 1, -1), (W - pad // 2, H - pad // 2, -1, -1)):
        d.line((x, y, x + sx * k, y), fill=(235, 240, 235), width=t)
        d.line((x, y, x, y + sy * k), fill=(235, 240, 235), width=t)
    return out


def process(src, dst, frame):
    name, u = shot_of(frame)
    if name in CCTV:
        grade(Image.open(src), frame, name, u).save(dst)
        return True
    if os.path.lexists(dst):
        os.remove(dst)
    os.symlink(os.path.abspath(src), dst)
    return False


if __name__ == "__main__":
    if sys.argv[1] == "--still":
        fr = int(sys.argv[3]); name, u = shot_of(fr)
        grade(Image.open(sys.argv[2]), fr, name, u).save(sys.argv[4])
    else:
        src, dst = sys.argv[1], sys.argv[2]
        os.makedirs(dst, exist_ok=True)
        n = 0
        for fn in sorted(os.listdir(src)):
            m = re.match(r"f(\d{4})\.png$", fn)
            if m and os.path.getsize(os.path.join(src, fn)) > 0:
                n += process(os.path.join(src, fn), os.path.join(dst, fn), int(m.group(1)))
        print("graded", n, "night-camera frames")
