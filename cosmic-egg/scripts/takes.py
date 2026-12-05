"""Contact sheet of generated takes: python scripts/takes.py out.jpg shot1 shot2 ...  (every take of each shot, one row per shot)"""
import sys, glob, re
from PIL import Image, ImageDraw
out, ids = sys.argv[1], sys.argv[2:]
W, H = 270, 472
rows = [(i, sorted(glob.glob(f"build/gen/{i}_*.jpg"), key=lambda f: (len(f), f))) for i in ids]
cols = max(len(r[1]) for r in rows) or 1
sheet = Image.new("RGB", (W * cols, H * len(rows)), (30, 30, 30))
for y, (i, fs) in enumerate(rows):
    for x, f in enumerate(fs):
        im = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS)
        ImageDraw.Draw(im).text((5, 4), re.sub(r".*/|\.jpg", "", f), fill=(255, 90, 90))
        sheet.paste(im, (W * x, H * y))
sheet.save(out, quality=86)
