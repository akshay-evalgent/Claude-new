# Thumbnail for the Blender ship short: rival at the throttle + "Nowhere?" in the Timeless Momentz caption style.
import sys, random
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
src, out = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
im = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.08).convert("RGBA")
# rain streaks
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); r = random.Random(3)
for i in range(170):
    x, y, ln = r.uniform(-200, W), r.uniform(0, H), r.uniform(50, 120)
    d.line([(x, y), (x + ln * 0.18, y + ln)], fill=(215, 225, 240, int(r.uniform(60, 120))), width=2)
im.alpha_composite(lay)
d = ImageDraw.Draw(im); f = ImageFont.truetype("assets/fonts/Poppins-ExtraBold.ttf", 175)
txt = "Nowhere?"; w = d.textlength(txt, font=f)
d.text(((W - w) / 2, 1290), txt, font=f, fill=(255, 255, 255), stroke_width=14, stroke_fill=(0, 0, 0))
im.convert("RGB").save(out, quality=92); print(out)
