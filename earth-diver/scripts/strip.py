"""Film strips of generated clips for review: python scripts/strip.py out.jpg shot[:seed] ...  (last tile = shadows lifted x4)"""
import sys, glob
import numpy as np
from PIL import Image
out, ids = sys.argv[1], sys.argv[2:]
W, H, K = 216, 384, 6
sheet = Image.new("RGB", (W * (K + 1), H * len(ids)))
for r, i in enumerate(ids):
    sid, seed = (i.split(":") + ["7"])[:2]
    fs = sorted(glob.glob(f"build/clips/{sid}/s{seed}/raw_*.png"))
    for c in range(K):
        im = Image.open(fs[round(c * (len(fs) - 1) / (K - 1))]).resize((W, H), Image.LANCZOS)
        sheet.paste(im, (c * W, r * H))
    sheet.paste(Image.fromarray(np.clip(np.asarray(im).astype(float) * 4, 0, 255).astype("uint8")), (K * W, r * H))
sheet.save(out, quality=88)
