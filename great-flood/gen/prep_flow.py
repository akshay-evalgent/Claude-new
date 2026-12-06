"""Bring the cleaned Google Flow images up to the stage's resolution without repainting them.

  build/clean/NN_<shot>.png  (768x1376, from gen/unmark.py)
    -> Swin2SR lightweight x2 (Apache-2.0), tiled with feathered overlaps
    -> 1152 wide, centre-cropped to 1152x2048
    -> public/stills/<shot>.jpg
Then run  python gen/prep_stills.py --aux-only  for depth and the water/sky masks.
  python gen/prep_flow.py [shot ...]
"""
import glob, os, sys, time
import numpy as np, torch
from PIL import Image
from transformers import Swin2SRForImageSuperResolution

W, H, T, O = 1152, 2048, 256, 24
torch.set_num_threads(os.cpu_count())
m = Swin2SRForImageSuperResolution.from_pretrained("caidas/swin2SR-lightweight-x2-64").eval()
os.makedirs("public/stills", exist_ok=True)
only = sys.argv[1:]

def sr(img):
    a = np.asarray(img, dtype=np.float32) / 255
    h, w = a.shape[:2]
    out = np.zeros((h * 2, w * 2, 3), np.float32); wt = np.zeros((h * 2, w * 2, 1), np.float32)
    ramp = np.minimum(np.arange(2 * T) + 1, 2 * O) / (2 * O); ramp = np.minimum(ramp, ramp[::-1])
    win = np.outer(ramp, ramp)[..., None].astype(np.float32)
    ys = list(range(0, h - T, T - O)) + [h - T]; xs = list(range(0, w - T, T - O)) + [w - T]
    for y in ys:
        for x in xs:
            t = torch.from_numpy(a[y:y + T, x:x + T]).permute(2, 0, 1)[None]
            with torch.no_grad(): r = m(pixel_values=t).reconstruction[0, :, :2 * T, :2 * T].permute(1, 2, 0).clamp(0, 1).numpy()
            out[2 * y:2 * y + 2 * T, 2 * x:2 * x + 2 * T] += r * win; wt[2 * y:2 * y + 2 * T, 2 * x:2 * x + 2 * T] += win
    return Image.fromarray((out / wt * 255).round().astype(np.uint8))

for f in sorted(glob.glob("build/clean/*.png")):
    sid = os.path.basename(f)[3:-4]
    if only and sid not in only: continue
    t0 = time.time()
    big = sr(Image.open(f).convert("RGB"))
    h = round(big.height * W / big.width)
    big = big.resize((W, h), Image.LANCZOS)
    top = (h - H) // 2
    big.crop((0, top, W, top + H)).save(f"public/stills/{sid}.jpg", quality=93)
    print(f"{sid:12s} {time.time() - t0:.0f}s", flush=True)
