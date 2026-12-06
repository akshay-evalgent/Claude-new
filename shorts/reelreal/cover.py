#!/usr/bin/env python3
"""Split cover for a Movie vs Real Short: a film still on top, the real portrait below.

    python3 reelreal/cover.py edits_reelreal/<name>.json out.jpg --base <dir> --top 0 --bottom 0 [--title "AKBAR"]
--top / --bottom pick items as "group:index" or a plain index (group 1 / group 2);
--tags "IN MOVIES|IN REAL LIFE" sets the two panel tags; --single uses only the top item, full height, with --title
and an optional --sub line near the bottom. the crop options of each item are reused,
with an optional per-item "cover": {...} that overrides them for the cover (for example {"crop": null, "face_h": 0.3}).
"""
import argparse, json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reelreal import box_for, trim_black  # noqa: E402

W, H, HALF = 1080, 1920, 960
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "Montserrat-ExtraBold.ttf")


def panel(base, it, h):
    img = ImageOps.exif_transpose(Image.open(os.path.join(base, it["img"]))).convert("RGB")
    cov = it.get("cover", {})                                    # per-item "cover" overrides (e.g. "crop": null)
    if it.get("trim", True) and "crop" not in cov:               # a cover crop is in untrimmed source pixels
        img = trim_black(img)
    it = {**it, "aspect": W / h, **cov}
    if it.get("crop") is None:
        it.pop("crop", None)
    bx = box_for(img, it)
    bw, bh = bx[2] - bx[0], bx[3] - bx[1]
    if abs(bw / bh - W / h) > 0.01:                      # an explicit crop: widen/narrow it to the panel shape
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        if bw / bh > W / h: bw = bh * W / h
        else: bh = bw * h / W
        iw, ih = img.size
        bw, bh = min(bw, iw), min(bh, ih)
        x0 = min(max(cx - bw / 2, 0), iw - bw); y0 = min(max(cy - bh / 2, 0), ih - bh)
        bx = (x0, y0, x0 + bw, y0 + bh)
    bx = (max(bx[0], 0), max(bx[1], 0), min(bx[2], img.width), min(bx[3], img.height))
    return img.resize((W, h), Image.LANCZOS, box=bx)


def tag(text, size, fill):
    f = ImageFont.truetype(FONT, size)
    l, t, r, b = f.getbbox(text, stroke_width=10)
    im = Image.new("RGBA", (r - l + 60, b - t + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((30 - l, 36 - t), text, font=f, fill=(0, 0, 0, 200), stroke_width=10, stroke_fill=(0, 0, 0, 200))
    ImageDraw.Draw(im).text((30 - l, 30 - t), text, font=f, fill=fill, stroke_width=10, stroke_fill=(0, 0, 0))
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), im)


def pick(s, v, default_group):
    g, i = (v.split(":") if ":" in str(v) else (default_group, v))
    return s["groups"][int(g)]["items"][int(i)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--base", required=True)
    ap.add_argument("--top", default="0"); ap.add_argument("--bottom", default="0"); ap.add_argument("--title")
    ap.add_argument("--tags", default="IN MOVIES|IN REAL LIFE"); ap.add_argument("--single", action="store_true")
    ap.add_argument("--sub")
    a = ap.parse_args()
    s = json.load(open(a.spec))
    cv = Image.new("RGB", (W, H))
    if a.single:
        cv.paste(panel(a.base, pick(s, a.top, 0), H), (0, 0))
    else:
        cv.paste(panel(a.base, pick(s, a.top, 0), HALF - 4), (0, 0))
        cv.paste(panel(a.base, pick(s, a.bottom, 1), HALF - 4), (0, HALF + 4))
        ImageDraw.Draw(cv).rectangle((0, HALF - 4, W, HALF + 4), fill=(255, 255, 255))
        t1, t2 = a.tags.split("|")
        for txt, y, col in ((t1, HALF - 40, (255, 255, 255)), (t2, HALF + 40, (255, 214, 0))):
            t = tag(txt, 96 if len(txt) < 14 else 76, col)
            cv.paste(t, ((W - t.width) // 2, y - t.height if y < HALF else y), t)
    if a.title:
        size = 110
        while ImageFont.truetype(FONT, size).getlength(a.title) > W - 120:
            size -= 6
        t = tag(a.title, size, (255, 255, 255))
        cv.paste(t, ((W - t.width) // 2, 150), t)
    if a.sub:
        t = tag(a.sub, 84, (255, 214, 0))
        cv.paste(t, ((W - t.width) // 2, H - 420), t)
    cv.save(a.out, quality=92)
    print(a.out)


if __name__ == "__main__":
    main()
