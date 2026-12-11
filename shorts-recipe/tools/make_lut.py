"""make_lut.py <out.cube> [--temp K] [--tint T] [--sat S] [--contrast C] [--shadows R,G,B] [--highlights R,G,B] [--size 33]
Build a colour-grade 3D LUT (.cube) with colour-science (pip install colour-science), for postprocessing's LUT3DEffect /
LUTCubeLoader or any editor. Steps on display-referred RGB: white-balance shift (warmer > 0, cooler < 0), split toning
(tint the shadows and the highlights), saturation and a gentle S-curve. Red varies fastest (the usual .cube order).
examples:  python make_lut.py moonlight.cube --temp -0.25 --shadows 0.92,0.98,1.1 --sat 0.85
           python make_lut.py candlelight.cube --temp 0.2 --highlights 1.06,1.0,0.9 --contrast 0.12"""
import argparse, numpy as np, colour
ap = argparse.ArgumentParser(); ap.add_argument('out')
ap.add_argument('--temp', type=float, default=0.0); ap.add_argument('--tint', type=float, default=0.0)
ap.add_argument('--sat', type=float, default=1.0); ap.add_argument('--contrast', type=float, default=0.0)
ap.add_argument('--shadows', default='1,1,1'); ap.add_argument('--highlights', default='1,1,1'); ap.add_argument('--size', type=int, default=33)
a = ap.parse_args()
lut = colour.LUT3D(size=a.size, name=a.out.rsplit('/', 1)[-1])
x = lut.table.copy()                                    # (n, n, n, 3), identity
x *= np.array([1 + 0.25 * a.temp, 1 + 0.12 * a.tint, 1 - 0.25 * a.temp])                 # white balance
L = (x * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
sh, hi = np.array([float(v) for v in a.shadows.split(',')]), np.array([float(v) for v in a.highlights.split(',')])
w = np.clip(L, 0, 1); x = x * (sh * (1 - w) + hi * w)                                    # split toning
L = (x * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True); x = L + (x - L) * a.sat         # saturation
x = np.clip(x, 0, 1); x = x + a.contrast * (x - 0.5) * (1 - np.abs(2 * x - 1))            # soft S-curve, ends pinned
lut.table = np.clip(x, 0, 1)
colour.write_LUT(lut, a.out); back = colour.read_LUT(a.out)
print(a.out, 'size', back.size, 'mid grey ->', np.round(back.apply(np.array([0.5, 0.5, 0.5])), 3))
