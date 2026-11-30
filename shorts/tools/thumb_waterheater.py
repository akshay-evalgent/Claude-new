# Thumbnail for the water heater short (The Why Side style: one dramatic frame + big two-colour hook).
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import sys
src = sys.argv[1] if len(sys.argv) > 1 else "waterheater/frames/f_0420.jpg"
out = sys.argv[2] if len(sys.argv) > 2 else "deliver/waterheater_thumbnail.jpg"
W, H = 1080, 1920
im = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.25)).enhance(1.12)
# darken the top so the text pops
shade = Image.new("L", (W, H), 0); d = ImageDraw.Draw(shade)
for y in range(760): d.line([(0, y), (W, y)], fill=int(200 * (1 - y / 760) ** 1.4))
im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, shade)
d = ImageDraw.Draw(im)
font = lambda s: (lambda f: (f.set_variation_by_axes([800]), f)[1])(ImageFont.truetype("assets/fonts/Montserrat.ttf", s))
def line(txt, y, size, fill):
    f = font(size); w = d.textlength(txt, font=f)
    d.text(((W - w) / 2, y), txt, font=f, fill=fill, stroke_width=12, stroke_fill=(0, 0, 0))
line("NEVER", 150, 230, (255, 255, 255))
line("PLUG IT", 400, 200, (255, 70, 60))
# arrow to the relief pipe on the right of the tank
import math
x0, y0, x1, y1 = 1045, 1040, 912, 1290
ang = math.atan2(y1 - y0, x1 - x0); L = 70
bx, by = x1 - L * math.cos(ang), y1 - L * math.sin(ang)
for wdt, col in ((40, (0, 0, 0)), (24, (255, 70, 60))):
    d.line([(x0, y0), (bx, by)], fill=col, width=wdt)
    k = 1 if wdt == 24 else 1.35
    d.polygon([(x1 + (k - 1) * 30 * math.cos(ang), y1 + (k - 1) * 30 * math.sin(ang)),
               (bx + k * 42 * math.cos(ang + math.pi / 2), by + k * 42 * math.sin(ang + math.pi / 2)),
               (bx - k * 42 * math.cos(ang + math.pi / 2), by - k * 42 * math.sin(ang + math.pi / 2))], fill=col)
im.save(out, quality=92)
print(out)
