#!/usr/bin/env python3
"""Movie vs Real renderer: a beat-cut slideshow. Film stills under "X in movies vs", then the real portraits.

    python3 reelreal/reelreal.py edits_reelreal/<name>.json <out.mp4> [--music bed.wav]

Measured from the @RoH_1-4 hits (Cleopatra 8.3M, Mughal queens 2.0M, Disney Arabian princess 1.7M):
  * 1080x1920, black background, each image full width (1080) at its own height, centred near y=960
  * hard cuts on a fixed beat (1.0-1.5 s a shot), no transitions, no zoom; 13-18 s in all
  * one small caption, white with a soft shadow, the same over the whole group:
    "How Cleopatra is presented in the movies vs" -> "Cleopatra, according to forensic artists."
  * group 1 (movie) runs ~60% of the time, group 2 (real) is the payoff and ends the video (loop back to the start)
  * music only, no voice (a trending song added in the app)
Additions here: a small per-image label (actor and film, or the source and date) for credibility.

Spec:
{
  "shot": 1.532,                       # seconds per image (3 beats at 117.5 BPM)
  "handle": "",                        # optional small handle under the image
  "groups": [
    {"caption": "Akbar in movies vs", "items": [
        {"img": "stills/jodhaa_akbar_1.jpg", "label": "Hrithik Roshan, Jodhaa Akbar (2008)"}, ...]},
    {"caption": "Akbar in real Mughal paintings", "items": [
        {"img": "real/akbar_1605.jpg", "label": "Court portrait, c. 1605", "aspect": "natural"}, ...]}
  ]
}
Per item: "aspect" (default 0.8; "natural" keeps the image's own shape, clamped to 0.62-1.25), "crop" [x0,y0,x1,y1]
in source pixels, "face" (which detected face to frame, 0 = largest), "face_h"/"face_y" framing, "shot" override.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tvn"))
from tvn import faces  # noqa: E402

W, H, FPS = 1080, 1920, 30
FONT_CAP = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FONT_LAB = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
MAX_H = 1560


def box_for(img, it):
    if "crop" in it:
        return tuple(float(v) for v in it["crop"])
    iw, ih = img.size
    a = it.get("aspect", 0.8)
    if a == "natural":
        a = min(max(iw / ih, 0.62), 1.25)
        a = max(a, W / MAX_H)
    a = max(a, W / MAX_H)
    if abs(iw / ih - a) < 0.01:
        return (0, 0, iw, ih)
    fs = faces(img) if it.get("face", 0) is not None else []
    if iw / ih > a:                                        # too wide: choose an x window
        cw = ih * a
        if fs:
            x, y, w, h = fs[min(it.get("face", 0), len(fs) - 1)]
            cx = x + w / 2
        else:
            cx = iw * it.get("cx", 0.5)
        x0 = min(max(cx - cw / 2, 0), iw - cw)
        return (x0, 0, x0 + cw, ih)
    ch = iw / a                                            # too tall: choose a y window (faces sit high)
    if fs:
        x, y, w, h = fs[min(it.get("face", 0), len(fs) - 1)]
        cy = y + h / 2 + ch * 0.12
    else:
        cy = ih * it.get("cy", 0.42)
    y0 = min(max(cy - ch / 2, 0), ih - ch)
    return (0, y0, iw, y0 + ch)


def text_layer(text, font, size, width, shadow=7):
    f = ImageFont.truetype(font, size)
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if f.getlength(t) > width and cur:
            lines.append(cur); cur = w_
        else:
            cur = t
    lines.append(cur)
    lh = int(size * 1.22)
    im = Image.new("RGBA", (width + 60, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    for i, ln in enumerate(lines):
        x = (im.width - f.getlength(ln)) / 2
        ds.text((x, 20 + i * lh + 3), ln, font=f, fill=(0, 0, 0, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))
        d.text((x, 20 + i * lh), ln, font=f, fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    out = Image.alpha_composite(sh, sh)                    # double the shadow density
    return Image.alpha_composite(out, im)


def prepare(spec, base):
    shots = []
    for g in spec["groups"]:
        cap = text_layer(g["caption"], FONT_CAP, spec.get("cap_size", 54), 900)
        for it in g["items"]:
            img = ImageOps.exif_transpose(Image.open(os.path.join(base, it["img"]))).convert("RGB")
            bx = box_for(img, it)
            a = (bx[2] - bx[0]) / (bx[3] - bx[1])
            ph = int(round(W / a))
            pic = img.resize((W, ph), Image.LANCZOS, box=bx)
            lab = text_layer(it["label"], FONT_LAB, spec.get("lab_size", 32), 960, 5) if it.get("label") else None
            frame = Image.new("RGB", (W, H), (0, 0, 0))
            y0 = (H - ph) // 2 + spec.get("photo_dy", 0)
            frame.paste(pic, (0, y0))
            # caption: in the black above the image when there is room, else over its top
            cy = y0 - cap.height + 18 if y0 - cap.height > 150 else max(y0 + 40, 170)
            frame.paste(cap, ((W - cap.width) // 2, cy), cap)
            if lab:
                frame.paste(lab, ((W - lab.width) // 2, y0 + ph - lab.height - 24), lab)
            if spec.get("handle"):
                hl = text_layer(spec["handle"], FONT_LAB, 30, 600, 4)
                frame.paste(hl, ((W - hl.width) // 2, min(y0 + ph + 30, H - 230)), hl)
            shots.append((frame, it.get("shot", spec.get("shot", 1.532))))
            print(f"  {it['img']}: box {[round(v) for v in bx]} -> {W}x{ph}", file=sys.stderr)
    return shots


def render(spec, out, music=None, base=None):
    base = base or os.path.dirname(os.path.abspath(spec["_path"]))
    shots = prepare(spec, base)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if music:
        cmd += ["-i", music, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_end, n = 0.0, 0
    for frame, dur in shots:                               # frame-exact cut times, no drift
        t_end += dur
        raw = frame.tobytes()
        while n < round(t_end * FPS):
            p.stdin.write(raw); n += 1
    p.stdin.close(); p.wait()
    return n / FPS, len(shots)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--music"); ap.add_argument("--base")
    a = ap.parse_args()
    spec = json.load(open(a.spec)); spec["_path"] = a.spec
    dur, n = render(spec, a.out, a.music, a.base)
    print(f"{a.out}: {dur:.2f}s, {n} images")


if __name__ == "__main__":
    main()
