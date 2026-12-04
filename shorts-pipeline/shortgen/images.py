"""Key frames: one still image per shot.

Backends
  placeholder  flat colour cards with the prompt written on them; instant, for checking timing
  sd-cpu       Stable Diffusion 1.5 (LCM, Dreamshaper) on a CPU; slow and rough, needs no GPU
  flux2-klein  FLUX.2 [klein] 4B (Apache-2.0) on a GPU with about 13 GB of memory; uses a reference
               sheet per character so faces and clothes stay the same from shot to shot

A file already present at <build>/images/<shot id>.png is always kept, so any image can be replaced
by hand or made in another tool.
"""
from __future__ import annotations

import hashlib
import textwrap
from pathlib import Path

from .storyboard import all_shots, image_prompt

BACKENDS = ("placeholder", "sd-cpu", "flux2-klein")
CANVAS_SCALE = 1.25  # stills are stored larger than the frame so the camera has room to move


def canvas_size(sb: dict) -> tuple[int, int]:
    return round(sb["format"]["width"] * CANVAS_SCALE), round(sb["format"]["height"] * CANVAS_SCALE)


def _cover(img, size):
    """Resize and centre-crop to fill `size` exactly."""
    from PIL import Image

    w, h = size
    scale = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * scale)), max(h, round(img.height * scale))), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def _seed(base: int, key: str) -> int:
    return (base + int(hashlib.sha1(key.encode()).hexdigest()[:6], 16)) % (2 ** 31)


# ---------------------------------------------------------------- placeholder

def _placeholder(sb, shots, out_dir, size, log, **_):
    from PIL import Image, ImageDraw, ImageFont

    palette = ["#F4A6A0", "#3F63C8", "#3C9A6A", "#E3B23C", "#F7C9B6", "#22314F"]
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", size[0] // 22)
    except OSError:
        font = ImageFont.load_default()
    for i, shot in enumerate(shots):
        img = Image.new("RGB", size, palette[i % len(palette)])
        draw = ImageDraw.Draw(img)
        for y in range(0, size[1], size[1] // 12):  # a grid, so camera moves are visible
            draw.line([(0, y), (size[0], y)], fill=palette[(i + 3) % len(palette)], width=3)
        for x in range(0, size[0], size[0] // 8):
            draw.line([(x, 0), (x, size[1])], fill=palette[(i + 3) % len(palette)], width=3)
        text = f"{shot['id']}  [{shot['camera']} / {shot['out']}]\n\n" + "\n".join(textwrap.wrap(shot["image"], 30))
        box = draw.multiline_textbbox((0, 0), text, font=font, spacing=12)
        pos = ((size[0] - box[2]) // 2, (size[1] - box[3]) // 2)
        draw.rectangle([pos[0] - 30, pos[1] - 30, pos[0] + box[2] + 30, pos[1] + box[3] + 30], fill="#FFFFFF")
        draw.multiline_text(pos, text, font=font, fill="#111111", spacing=12)
        img.save(out_dir / f"{shot['id']}.png")


# ---------------------------------------------------------------- Stable Diffusion on a CPU

def _sd_cpu(sb, shots, out_dir, size, log, seed=0, steps=6, model="SimianLuo/LCM_Dreamshaper_v7", **_):
    import torch
    from diffusers import DiffusionPipeline

    pipe = DiffusionPipeline.from_pretrained(model, torch_dtype=torch.float32, safety_checker=None)
    pipe.set_progress_bar_config(disable=True)
    for i, shot in enumerate(shots, 1):
        prompt = image_prompt(sb, shot, style_first=True)
        image = pipe(prompt=prompt, width=432, height=768, num_inference_steps=steps, guidance_scale=8.0,
                     generator=torch.Generator().manual_seed(_seed(seed, shot["id"]))).images[0]
        _cover(image, size).save(out_dir / f"{shot['id']}.png")
        log(f"  image {i}/{len(shots)} {shot['id']}")


# ---------------------------------------------------------------- FLUX.2 [klein] on a GPU

def _flux2_klein(sb, shots, out_dir, size, log, seed=0, steps=4, model="black-forest-labs/FLUX.2-klein-4B", **_):
    import torch
    from diffusers import Flux2KleinPipeline
    from PIL import Image

    pipe = Flux2KleinPipeline.from_pretrained(model, torch_dtype=torch.bfloat16)
    pipe.enable_model_cpu_offload()

    def generate(prompt, key, width, height, refs=None):
        kwargs = dict(prompt=prompt, width=width, height=height, guidance_scale=1.0, num_inference_steps=steps,
                      generator=torch.Generator(device="cpu").manual_seed(_seed(seed, key)))
        if refs:
            kwargs["image"] = refs
        return pipe(**kwargs).images[0]

    # one reference sheet per character, reused for every shot that character is in
    ref_dir = out_dir / "characters"
    ref_dir.mkdir(exist_ok=True)
    refs = {}
    for name, char in sb["characters"].items():
        path = ref_dir / f"{name}.png"
        if not path.exists():
            prompt = (f"Character reference sheet on a plain light background, full body, front view and three-quarter view: "
                      f"{char['look'].rstrip('.')}. {sb['style']}")
            generate(prompt, f"char:{name}", 1024, 1024).save(path)
            log(f"  character sheet {name}")
        refs[name] = Image.open(path).convert("RGB")

    for i, shot in enumerate(shots, 1):
        cast = [refs[name] for name in shot.get("cast", [])]
        prompt = image_prompt(sb, shot)
        if cast:
            prompt = "Keep each character exactly as drawn in the reference images (same face, hair and clothes). " + prompt
        image = generate(prompt, shot["id"], 768, 1360, cast or None)
        _cover(image, size).save(out_dir / f"{shot['id']}.png")
        log(f"  image {i}/{len(shots)} {shot['id']}")


_RUN = {"placeholder": _placeholder, "sd-cpu": _sd_cpu, "flux2-klein": _flux2_klein}


def ensure_images(sb: dict, build: Path, backend: str, log=print, **options) -> dict[str, Path]:
    """Make the missing key frames. Returns {shot id: image path}."""
    if backend not in _RUN:
        raise ValueError(f"unknown image backend {backend!r}; choose from {', '.join(BACKENDS)}")
    out_dir = build / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = all_shots(sb)
    missing = [s for s in shots if not (out_dir / f"{s['id']}.png").exists()]
    if missing:
        log(f"images: making {len(missing)} of {len(shots)} with {backend}")
        _RUN[backend](sb, missing, out_dir, canvas_size(sb), log, **{k: v for k, v in options.items() if v is not None})
    return {s["id"]: out_dir / f"{s['id']}.png" for s in shots}


def contact_sheet(sb: dict, images: dict[str, Path], out: Path, columns: int = 8) -> Path:
    """All key frames on one sheet, for a quick look before rendering."""
    from PIL import Image, ImageDraw

    shots = all_shots(sb)
    tw, th = 216, 384
    rows = (len(shots) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * tw, rows * (th + 22)), "#111111")
    draw = ImageDraw.Draw(sheet)
    for i, shot in enumerate(shots):
        x, y = (i % columns) * tw, (i // columns) * (th + 22)
        sheet.paste(Image.open(images[shot["id"]]).convert("RGB").resize((tw, th)), (x, y + 22))
        draw.text((x + 4, y + 4), f"{shot['id']} {shot['camera']}>{shot['out']}", fill="#FFFFFF")
    sheet.save(out, quality=88)
    return out
