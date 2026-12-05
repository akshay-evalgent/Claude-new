"""Finish the image-to-video takes into shot assets the 3D camera can use.

  python gen/prep_clips.py eye_open=7 crack=7 ...   # <shot>=<seed of the take in build/clips/<shot>/s<seed>>
  python gen/prep_clips.py --unpack                           # after a fresh clone: public/clips/*.mp4 -> frame folders

For every shot it writes, at the film's 30 fps and exactly the shot's length:
  public/clips/<shot>/NNN.jpg    1080x1920 frames: the model's 576x1024 motion, retimed with optical flow, with the fine
                                 texture of the high-resolution keyframe carried along the motion and laid back on top
  public/clips/<shot>/dNNN.jpg   per-frame depth (Depth Anything V2) for parallax and focus
  public/clips/<shot>.mp4, <shot>_depth.mp4   the same, packed for git
  src/clips.json                 {shot: frame count}
Options per shot in src/shots.json: "clip": {"speed": 0.8, "start": 0, "reverse": false}  (speed 1 = as generated, 24 fps real time)
"""
import glob, json, os, subprocess, sys
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlist import load

OW, OH = 1080, 1920
ROOT = "public/clips"


def pack(sid):
    for pat, out, crf in ((f"{ROOT}/{sid}/%03d.jpg", f"{ROOT}/{sid}.mp4", "17"), (f"{ROOT}/{sid}/d%03d.jpg", f"{ROOT}/{sid}_depth.mp4", "20")):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", pat, "-c:v", "libx264", "-preset", "slow", "-crf", crf,
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)


def unpack():
    for mp4 in sorted(glob.glob(f"{ROOT}/*.mp4")):
        sid = os.path.basename(mp4)[:-4]
        depth = sid.endswith("_depth")
        d = f"{ROOT}/{sid[:-6] if depth else sid}"
        os.makedirs(d, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-start_number", "0", "-q:v", "2", f"{d}/{'d' if depth else ''}%03d.jpg"], check=True)
        print("unpacked", mp4)


if "--unpack" in sys.argv:
    unpack(); raise SystemExit

picks = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
data, shots, FPS = load()
shots = {s["id"]: s for s in shots}
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
gray = lambda im: cv2.cvtColor((np.clip(im, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)

import torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
torch.set_num_threads(os.cpu_count())
dproc = AutoImageProcessor.from_pretrained("depth-anything/Depth-Anything-V2-Small-hf")
dmodel = AutoModelForDepthEstimation.from_pretrained("depth-anything/Depth-Anything-V2-Small-hf").eval()


def depth_of(bgr):
    rgb = cv2.cvtColor((np.clip(bgr, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2RGB)
    with torch.no_grad():
        d = dmodel(**dproc(images=rgb, return_tensors="pt")).predicted_depth[0].numpy()
    lo, hi = np.percentile(d, 0.5), np.percentile(d, 99.5)
    return cv2.resize(np.clip((d - lo) / max(1e-6, hi - lo), 0, 1), (288, 512), interpolation=cv2.INTER_AREA)


for sid, seed in picks.items():
    s = shots[sid]
    files = sorted(glob.glob(f"build/clips/{sid}/s{seed}/raw_*.png"))
    raw = [cv2.imread(f).astype(np.float32) / 255 for f in files]
    N = len(raw); LH, LW = raw[0].shape[:2]
    # the model lets blacks lift and contrast drift as a clip runs on (worse across chained segments): pin each
    # frame's black point and white point back to the first frame's
    def levels(im): return np.percentile(im, 1, axis=(0, 1)), np.percentile(im.mean(axis=2), 99)
    b0, w0 = levels(raw[0])
    for i in range(1, N):
        bi, wi = levels(raw[i])
        gain = float(np.clip((w0 - b0.mean()) / max(1e-3, wi - bi.mean()), 0.85, 1.2))
        raw[i] = np.clip((raw[i] - bi) * gain + b0, 0, 1).astype(np.float32)
    g = [gray(r) for r in raw]
    opt = s.get("clip", {})
    start = opt.get("start", 0)
    n_out = s["nframes"] + 1
    speed = opt.get("speed", float(np.clip((N - 1 - start) / 24 / s["dur"], 0.3, 1.0)))
    still = cv2.imread(f"public/stills/{sid}.jpg").astype(np.float32) / 255
    S_hi = cv2.resize(still, (OW, OH), interpolation=cv2.INTER_AREA)
    S_g = gray(cv2.resize(still, (LW, LH), interpolation=cv2.INTER_AREA))
    X, Y = np.meshgrid(np.arange(LW, dtype=np.float32), np.arange(LH, dtype=np.float32))
    XH, YH = np.meshgrid(np.arange(OW, dtype=np.float32), np.arange(OH, dtype=np.float32))
    flows = {}

    def frame_at(p):
        a = int(np.floor(p)); t = p - a
        if t < 0.03 or a + 1 >= N: return raw[min(a, N - 1)]
        if a not in flows: flows[a] = dis.calc(g[a], g[a + 1], None)
        f = flows[a]
        A = cv2.remap(raw[a], X - t * f[..., 0], Y - t * f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        B = cv2.remap(raw[a + 1], X + (1 - t) * f[..., 0], Y + (1 - t) * f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return (1 - t) * A + t * B

    # depth on the generated frames, steadied in time, then sampled at the output positions
    D = np.stack([depth_of(r) for r in raw])
    k = np.array([1, 4, 6, 4, 1], np.float32); k /= k.sum()
    Dp = np.concatenate([D[:1], D[:1], D, D[-1:], D[-1:]])
    D = sum(k[i] * Dp[i:i + N] for i in range(5))

    out = f"{ROOT}/{sid}"
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(out + "/*.jpg"): os.remove(f)
    # motion of every generated frame back to the keyframe, built up from small frame-to-frame steps
    warp = lambda fl, by: cv2.remap(fl, X + by[..., 0], Y + by[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    F = [np.zeros((LH, LW, 2), np.float32)]
    for i in range(1, N):
        st = dis.calc(g[i], g[i - 1], None)
        F.append(st + warp(F[i - 1], st))
    for j in range(n_out):
        p = min(start + j * 24 / FPS * speed, N - 1)
        if opt.get("reverse"): p = N - 1 - p      # play the take backwards (start counts from its end)
        a = int(np.floor(p))
        lo = frame_at(p)
        up = cv2.resize(lo, (OW, OH), interpolation=cv2.INTER_CUBIC)
        # lay the keyframe over the motion: where it still matches the footage it replaces it outright (sharp, and
        # faces keep their identity); where it only roughly matches it lends its fine texture; elsewhere the footage stands
        h = dis.calc(gray(lo), g[a], None)
        fl = h + warp(F[a], h)
        fu = cv2.resize(fl, (OW, OH), interpolation=cv2.INTER_LINEAR) * (OW / LW)
        W = cv2.remap(S_hi, XH + fu[..., 0], YH + fu[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        Wl = cv2.GaussianBlur(W, (0, 0), 2.6); ul = cv2.GaussianBlur(up, (0, 0), 2.6)
        err = cv2.GaussianBlur(np.abs(Wl - ul).mean(axis=2), (0, 0), 3)
        inside = ((XH + fu[..., 0] > 0) & (XH + fu[..., 0] < OW - 1) & (YH + fu[..., 1] > 0) & (YH + fu[..., 1] < OH - 1)).astype(np.float32)
        m = cv2.GaussianBlur(np.clip(1.3 - err / 0.05, 0, 1) * inside, (0, 0), 4)[..., None]
        mf = cv2.GaussianBlur(np.clip(1.3 - err / 0.028, 0, 1) * inside, (0, 0), 4)[..., None]
        res = up + (W - Wl) * m + (Wl - ul) * mf + (up - ul) * (1 - m) * 0.5
        cv2.imwrite(f"{out}/{j:03d}.jpg", (np.clip(res, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
        t = p - a
        d = D[a] if a + 1 >= N else (1 - t) * D[a] + t * D[a + 1]
        d = cv2.GaussianBlur(cv2.resize(d, (576, 1024), interpolation=cv2.INTER_CUBIC), (0, 0), 2.2)
        dz = (np.clip(d, 0, 1) * 255).astype(np.uint8)
        cv2.imwrite(f"{out}/d{j:03d}.jpg", cv2.merge([np.zeros_like(dz), np.zeros_like(dz), dz]), [cv2.IMWRITE_JPEG_QUALITY, 90])   # BGR: depth in red
    pack(sid)
    print(f"{sid}: {n_out} frames, speed {speed:.2f}, texture kept on {float(m.mean()) * 100:.0f}% of the last frame", flush=True)

have = {}
for d in sorted(glob.glob(f"{ROOT}/*/")):
    n = len(glob.glob(d + "/[0-9]*.jpg"))
    if n: have[os.path.basename(d.rstrip("/"))] = n
json.dump(have, open("src/clips.json", "w"))
print(len(have), "shots have clips")
