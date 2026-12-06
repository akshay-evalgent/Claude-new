"""Take the visible Gemini marks off the Google Flow images in source/ and write them to build/clean/.

The sparkle is a white star laid over the corner with partial opacity. Its opacity map is read off the black
background of the tablet image, then the blend is undone exactly: orig = (seen - a*255) / (1 - a).
The grey "AI" pill on some images is painted out from its surroundings instead.
  python gen/unmark.py
"""
import glob, os
import numpy as np, cv2

os.makedirs("build/clean", exist_ok=True)
Y0, Y1, X0, X1 = 1200, 1300, 590, 700                     # window around the sparkle (768x1376 images)

# opacity of the star, read off four images with flat sky or sea behind it: estimate what lies under the star
# by filling it in from around, then a = (seen - under) / (255 - under); the median of the four drops their texture
def estimate(name):
    im = cv2.imread(f"source/{name}.png"); g = im.astype(np.float32).mean(2)
    m = np.zeros(g.shape, np.uint8); cv2.rectangle(m, (612, 1222), (670, 1276), 255, -1)
    under = cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA).astype(np.float32).mean(2)
    return ((g - under) / np.maximum(255 - under, 30))[Y0:Y1, X0:X1]
A = np.median(np.stack([estimate(n) for n in ["17_calm", "23_olive", "02_hook_sea", "15_waves"]]), 0)
core = cv2.morphologyEx((A > 0.12).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
n, lab = cv2.connectedComponents(core); core = lab == lab[1248 - Y0, 640 - X0]
supp = cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
alpha = np.where(supp, np.clip(A, 0, 0.34), 0).astype(np.float32)
alpha = np.where(core, np.clip(cv2.GaussianBlur(alpha, (0, 0), 0.8), 0.2, 0.34), alpha)
TPL = alpha - alpha.mean()

def has_star(win):
    """Is the sparkle here? Correlate the window's fine detail with the star's shape."""
    g = win.mean(2); hp = g - cv2.GaussianBlur(g, (0, 0), 6)
    t = TPL - cv2.GaussianBlur(TPL, (0, 0), 6)
    return float((hp * t).sum() / (np.linalg.norm(hp) * np.linalg.norm(t) + 1e-6)) > 0.12   # stars score 0.2-0.85, none below 0.05

def find_pill(im):
    """The grey 'AI' pill: a flat light-grey rounded box near the corner. Returns its mask or None."""
    h, w = im.shape[:2]
    reg = im[h - 110:h - 20, w - 140:w - 20]
    hsv = cv2.cvtColor(reg.astype(np.uint8), cv2.COLOR_BGR2HSV)
    grey = ((hsv[..., 1] < 40) & (hsv[..., 2] > 90)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(grey, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    best = None
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if 40 < bw < 90 and 22 < bh < 50 and area > 0.6 * bw * bh:
            best = (x, y, bw, bh)
    if best is None: return None
    x, y, bw, bh = best
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (w - 140 + x - 4, h - 110 + y - 4), (w - 140 + x + bw + 4, h - 110 + y + bh + 4), 255, -1)
    return m

TRIM = {"10_cube.png": 0.92}
for f in sorted(glob.glob("source/*.png")):
    im = cv2.imread(f).astype(np.float32)
    done = []
    win = im[Y0:Y1, X0:X1]
    if has_star(win):
        a = alpha[..., None]
        fixed = np.clip((win - a * 255) / np.maximum(1 - a, 0.4), 0, 255)
        # keep the fine texture the unblend recovers, but take the broad tone from the surroundings, so a slightly
        # wrong opacity cannot leave a lighter or darker star; then fill the star's thin outline outright
        hole = cv2.dilate(supp.astype(np.uint8), np.ones((5, 5), np.uint8)) * 255
        around = cv2.inpaint(np.clip(win, 0, 255).astype(np.uint8), hole, 6, cv2.INPAINT_TELEA).astype(np.float32)
        lo = lambda x: cv2.GaussianBlur(x, (0, 0), 3)
        w = cv2.GaussianBlur(hole.astype(np.float32) / 255, (0, 0), 2)[..., None]
        fixed = fixed + (lo(around) - lo(fixed)) * w
        edge = (cv2.dilate(supp.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                & ~cv2.erode(core.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)).astype(np.uint8) * 255
        fixed = cv2.inpaint(np.clip(fixed, 0, 255).astype(np.uint8), edge, 2, cv2.INPAINT_TELEA).astype(np.float32)
        im[Y0:Y1, X0:X1] = fixed
        done.append("sparkle")
    pill = find_pill(im)
    if pill is not None:
        ys, xs = np.where(pill > 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        # texture from just to its left, tone from a fill of its surroundings, feathered in
        dx = (x1 - x0) + 6
        src = im[y0:y1, x0 - dx:x1 - dx] if x0 - dx >= 0 else im[y0 - (y1 - y0) - 6:y0 - 6, x0:x1]
        big = cv2.dilate(pill, np.ones((9, 9), np.uint8))
        tone = cv2.GaussianBlur(cv2.inpaint(np.clip(im, 0, 255).astype(np.uint8), big, 9, cv2.INPAINT_TELEA).astype(np.float32), (0, 0), 6)[y0:y1, x0:x1]
        fill = tone + (src - cv2.GaussianBlur(src, (0, 0), 6))
        soft = np.clip(cv2.GaussianBlur(big.astype(np.float32) / 255, (0, 0), 4)[y0:y1, x0:x1, None] * 1.4, 0, 1)
        im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - soft) + fill * soft
        done.append("AI pill")
    if os.path.basename(f) in TRIM:      # the pill sits on a busy herd, where a patch shows: frame it out instead
        h, w = im.shape[:2]; k = TRIM[os.path.basename(f)]
        im = cv2.resize(im[:int(h * k), :int(w * k)], (w, h), interpolation=cv2.INTER_CUBIC)
        done.append(f"trimmed to {k:.0%}")
    cv2.imwrite(f"build/clean/{os.path.basename(f)}", np.clip(im, 0, 255).astype(np.uint8))
    print(f"{os.path.basename(f):22s} {', '.join(done) or 'nothing found'}")
