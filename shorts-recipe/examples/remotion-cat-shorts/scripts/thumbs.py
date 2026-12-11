"""thumbs.py <video.mp4> <upload_dir> name=frame ... : save frames of the captioned video as thumbnails (the first is the
main pick, thumbnail-vertical.jpg), plus thumbnail-16x9.jpg: the main pick pillarboxed on a blurred copy (1280x720)."""
import subprocess, sys
from PIL import Image, ImageFilter
vid, out, picks = sys.argv[1], sys.argv[2], sys.argv[3:]
for k, p in enumerate(picks):
    name, fr = p.split('=')
    dst = f'{out}/thumbnail-vertical.jpg' if k == 0 else f'{out}/thumbnail-alt-{name}.jpg'
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', vid, '-vf', f'select=eq(n\\,{int(fr)})', '-frames:v', '1', '-q:v', '2', dst], check=True)
    print(dst)
main = Image.open(f'{out}/thumbnail-vertical.jpg').convert('RGB')
bg = main.resize((1280, int(1280 * 1920 / 1080))).crop((0, (2276 - 720) // 2, 1280, (2276 - 720) // 2 + 720)).filter(ImageFilter.GaussianBlur(28))
bg = Image.eval(bg, lambda v: int(v * 0.6))
fg = main.resize((405, 720), Image.LANCZOS)
bg.paste(fg, ((1280 - 405) // 2, 0)); bg.save(f'{out}/thumbnail-16x9.jpg', quality=90); print(f'{out}/thumbnail-16x9.jpg')
