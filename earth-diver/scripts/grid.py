"""Contact sheet of staged keyframes with a UV grid (0,0 bottom-left) for placing eyes, lights and glows.
   python scripts/grid.py out.jpg id1 id2 ...   (add :aux to see the depth/water/sky map)"""
import sys
from PIL import Image, ImageDraw
out, ids = sys.argv[1], sys.argv[2:]
W, H = 432, 768
sheet = Image.new("RGB", (W * len(ids), H))
for k, i in enumerate(ids):
    aux = i.endswith(":aux"); i = i.replace(":aux", "")
    im = Image.open(f"public/stills/{i}{'_aux.png' if aux else '.jpg'}").convert("RGB").resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for g in range(1, 10):
        d.line([(W * g / 10, 0), (W * g / 10, H)], fill=(255, 255, 0) if g == 5 else (255, 255, 255), width=1)
        d.line([(0, H * g / 10), (W, H * g / 10)], fill=(255, 255, 0) if g == 5 else (255, 255, 255), width=1)
        d.text((2, H - H * g / 10 - 10), f".{g}", fill=(255, 255, 0))
        d.text((W * g / 10 + 2, H - 11), f".{g}", fill=(255, 255, 0))
    d.text((6, 4), i, fill=(255, 80, 80))
    sheet.paste(im, (W * k, 0))
sheet.save(out, quality=88)
