"""Key frames: one still image per shot (and a second one for shots with a `then` end state).

Backends
  placeholder  flat colour cards with the prompt written on them; instant, for checking timing
  sd-cpu       Stable Diffusion 1.5 (LCM, Dreamshaper) on a CPU, upscaled with Real-ESRGAN; faces change between shots
  cpu-klein    FLUX.2 [klein] 4B on a CPU in bfloat16; film-quality pictures with consistent characters, about
               2 minutes a picture on a CPU with AMX or AVX512-BF16 (much slower without), 16 GB of memory
  hf-klein     FLUX.2 [klein] 4B (Apache-2.0) on a free Hugging Face Space; needs HF_TOKEN, no GPU of your own
  flux2-klein  the same model on your own GPU (about 13 GB)

The klein backends keep characters and places consistent: each character gets a model sheet and each
place an establishing plate, and every shot is drawn with those as reference images. A `then` end state is
made by editing the shot's own frame, so framing and faces stay put while the expression changes.
Frames come out at 576x1024 and are upscaled with Real-ESRGAN to the camera canvas.

A file already present at <build>/images/<shot id>.png is always kept, so any image can be replaced by hand.
"""
from __future__ import annotations

import hashlib
import textwrap
from pathlib import Path

from .storyboard import all_shots, guided_prompt, image_prompt, references, then_prompt

BACKENDS = ("placeholder", "sd-cpu", "cpu-klein", "hf-klein", "kaggle-klein", "flux2-klein")
CANVAS_SCALE = 1.25        # stills are stored larger than the frame so the camera has room to move
MODEL_SIZE = (576, 1024)   # 9:16 at the hosted Space's 1024-pixel limit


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


def wanted(sb: dict) -> list[tuple[str, dict, bool]]:
    """Every image the storyboard needs: (file stem, shot, is end state)."""
    out = []
    for shot in all_shots(sb):
        out.append((shot["id"], shot, False))
        if shot.get("then"):
            out.append((f"{shot['id']}_then", shot, True))
    return out


# ---------------------------------------------------------------- placeholder

def _placeholder(sb, jobs, out_dir, size, log, **_):
    from PIL import Image, ImageDraw, ImageFont

    palette = ["#F4A6A0", "#3F63C8", "#3C9A6A", "#E3B23C", "#F7C9B6", "#22314F"]
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", size[0] // 22)
    except OSError:
        font = ImageFont.load_default()
    for i, (stem, shot, is_then) in enumerate(jobs):
        img = Image.new("RGB", size, palette[i % len(palette)])
        draw = ImageDraw.Draw(img)
        for y in range(0, size[1], size[1] // 12):  # a grid, so camera moves are visible
            draw.line([(0, y), (size[0], y)], fill=palette[(i + 3) % len(palette)], width=3)
        for x in range(0, size[0], size[0] // 8):
            draw.line([(x, 0), (x, size[1])], fill=palette[(i + 3) % len(palette)], width=3)
        body = then_prompt(sb, shot).split(":", 1)[1].split(".")[0] if is_then else shot["image"]
        text = f"{stem}  [{shot['camera']} / {shot['out']}]\n\n" + "\n".join(textwrap.wrap(body, 30))
        box = draw.multiline_textbbox((0, 0), text, font=font, spacing=12)
        pos = ((size[0] - box[2]) // 2, (size[1] - box[3]) // 2)
        draw.rectangle([pos[0] - 30, pos[1] - 30, pos[0] + box[2] + 30, pos[1] + box[3] + 30], fill="#FFFFFF")
        draw.multiline_text(pos, text, font=font, fill="#111111", spacing=12)
        img.save(out_dir / f"{stem}.png")


# ---------------------------------------------------------------- Stable Diffusion on a CPU

def _sd_cpu(sb, jobs, out_dir, size, log, seed=0, steps=6, model="SimianLuo/LCM_Dreamshaper_v7", **_):
    import torch
    from diffusers import DiffusionPipeline

    pipe = DiffusionPipeline.from_pretrained(model, torch_dtype=torch.float32, safety_checker=None)
    pipe.set_progress_bar_config(disable=True)
    for i, (stem, shot, is_then) in enumerate(jobs, 1):
        content = image_prompt({**sb, "style": ""},
                               {**shot, "expression": shot["then"].get("expression") or shot["then"].get("action")} if is_then else shot)
        image = pipe(prompt_embeds=_long_embeds(pipe, content, sb.get("style", "")), width=432, height=768, num_inference_steps=steps,
                     guidance_scale=8.0, generator=torch.Generator().manual_seed(_seed(seed, shot["id"]))).images[0]
        _sharp(image, size, log).save(out_dir / f"{stem}.png")
        log(f"  image {i}/{len(jobs)} {stem}")


def _long_embeds(pipe, content: str, prefix: str = "", most: int = 4):
    """Text embeddings for a prompt longer than CLIP's 77 tokens. The prompt is encoded in 77-token pieces that
    are joined, as common Stable Diffusion front ends do; otherwise everything after the first 75 tokens (the
    characters' looks, the places) is cut off. The style (`prefix`, at most 35 tokens) opens every piece, so the
    scene details in later pieces do not pull the picture away from the style toward realism."""
    import torch

    tok, enc = pipe.tokenizer, pipe.text_encoder
    pre = tok(prefix, add_special_tokens=False).input_ids[:35] if prefix else []
    room = 75 - len(pre)
    ids = tok(content, add_special_tokens=False).input_ids[:room * most] or [tok.eos_token_id]
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    pieces = []
    for i in range(0, len(ids), room):
        piece = [tok.bos_token_id] + pre + ids[i:i + room] + [tok.eos_token_id]
        piece += [pad] * (77 - len(piece))
        with torch.no_grad():
            pieces.append(enc(torch.tensor([piece], device=enc.device))[0])
    return torch.cat(pieces, dim=1)


def _sharp(image, size, log=print):
    """Upscale with Real-ESRGAN (a cartoon model, about 7 s a picture on a CPU), so camera zooms stay crisp;
    plain resizing if its weights cannot be had."""
    global _upscaler_ok
    if _upscaler_ok:
        try:
            from .upscale import upscale_to

            return upscale_to(image, size)
        except Exception as exc:  # no network for the weights, say: carry on with plain resizing
            log(f"  upscaler unavailable ({str(exc)[:120]}); resizing instead")
            _upscaler_ok = False
    return _cover(image, size)


_upscaler_ok = True


# ---------------------------------------------------------------- FLUX.2 [klein]: hosted or local

def _local_klein(model: str, steps: int, log=print):
    """FLUX.2 [klein] in this process. On cards without native bf16 (T4, P100, older) it runs in fp16, and
    falls back to bf16 if fp16 comes out blank (an overflow in the text encoder)."""
    import numpy as np
    import torch
    from diffusers import Flux2KleinPipeline
    from PIL import Image

    from . import models

    native_bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8
    dtypes = [torch.bfloat16] if native_bf16 or not torch.cuda.is_available() else [torch.float16, torch.bfloat16]
    state = {"pipe": None, "dtype": None, "checked": False}

    def load(dtype):
        state["pipe"] = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        pipe = Flux2KleinPipeline.from_pretrained(models.source(model, "model_index.json"), torch_dtype=dtype)
        if torch.cuda.is_available():
            pipe.enable_model_cpu_offload()
        state["pipe"], state["dtype"] = pipe, dtype
        log(f"  image model loaded in {str(dtype).replace('torch.', '')}")

    def draw(prompt, width, height, seed, refs):
        kwargs = dict(prompt=prompt, width=width, height=height, guidance_scale=1.0, num_inference_steps=steps,
                      generator=torch.Generator(device="cpu").manual_seed(seed))
        if refs:
            kwargs["image"] = [Image.open(p).convert("RGB") for p in refs]
        return state["pipe"](**kwargs).images[0]

    def generate(prompt, out, width, height, seed, refs=()):
        if state["pipe"] is None:
            load(dtypes[0])
        img = draw(prompt, width, height, seed, refs)
        while not state["checked"] and np.asarray(img).std() < 4:
            later = dtypes[dtypes.index(state["dtype"]) + 1:]
            if not later:
                raise RuntimeError("the image model produced blank pictures in every precision this card supports")
            log(f"  {state['dtype']} gave a blank picture on this card; trying {later[0]}")
            load(later[0])
            img = draw(prompt, width, height, seed, refs)
        state["checked"] = True
        img.save(out)
        return out

    return generate


def _hosted_klein():
    from . import hosted

    def generate(prompt, out, width, height, seed, refs=()):
        return hosted.image(prompt, out, width, height, seed, list(refs))

    return generate


def _klein_plan(sb, jobs, out_dir, seed=0, place_refs=True):
    """Every picture the reference-guided model draws, in order: model sheets, place plates, shots, end states.
    Each is (prompt, path, width, height, seed, refs, label). Pictures that exist already are left out."""
    raw = out_dir / "raw"
    sheets, plates = out_dir / "characters", out_dir / "places"
    for folder in (raw, sheets, plates):
        folder.mkdir(exist_ok=True)
    style = sb.get("style", "").rstrip(".")
    needed_chars = {name for _, shot, _ in jobs for name in shot.get("cast", [])}
    needed_chars |= {sb["characters"][n]["base"] for n in needed_chars if sb["characters"][n].get("base")}
    needed_places = {shot["place"] for _, shot, _ in jobs if shot.get("place")}
    plan = []
    # model sheets: characters without a base first, so a base sheet exists before the people built on it
    for name in sorted(needed_chars, key=lambda n: bool(sb["characters"][n].get("base"))):
        path, char = sheets / f"{name}.png", sb["characters"][name]
        views = "full body front view, three-quarter view, and a head close-up"
        if char.get("base"):
            prompt = (f"Character model sheet on a plain pale background: the same person as in the reference image, now {char['look'].rstrip('.')}. "
                      f"Show them three times side by side: {views}. Keep the face recognisably the same person. {style}. No text, no labels.")
            plan.append((prompt, path, 1024, 768, _seed(seed, "char:" + name), [sheets / f"{char['base']}.png"], f"character sheet {name}"))
        else:
            prompt = (f"Character model sheet on a plain pale background, the same character three times side by side: {views}. "
                      f"{char['look'].rstrip('.')}. {style}. No text, no labels.")
            plan.append((prompt, path, 1024, 768, _seed(seed, "char:" + name), [], f"character sheet {name}"))
    if place_refs:
        for name in sorted(needed_places):
            prompt = f"Establishing view with no people in it: {sb['places'][name]['look'].rstrip('.')}. {style}. No text."
            plan.append((prompt, plates / f"{name}.png", *MODEL_SIZE, _seed(seed, "place:" + name), [], f"place plate {name}"))
    # shots first, then end states (an end state edits its shot's frame)
    for stem, shot, is_then in sorted(jobs, key=lambda j: j[2]):
        target = raw / f"{stem}.png"
        if is_then:
            refs = [raw / f"{shot['id']}.png"] + [sheets / f"{n}.png" for n in shot.get("cast", [])][:3]
            plan.append((then_prompt(sb, shot), target, *MODEL_SIZE, _seed(seed, stem), refs, stem))
        else:
            refs = [(sheets if kind == "character" else plates) / f"{name}.png" for kind, name in references(sb, shot)
                    if kind == "character" or (place_refs and not shot.get("cast"))]
            plan.append((guided_prompt(sb, shot), target, *MODEL_SIZE, _seed(seed, stem), refs, stem))
    return [step for step in plan if not step[1].exists()]


def _klein(sb, jobs, out_dir, size, log, generate, seed=0, place_refs=True):
    from PIL import Image

    from .upscale import upscale_to

    for prompt, path, width, height, step_seed, refs, label in _klein_plan(sb, jobs, out_dir, seed, place_refs):
        generate(prompt, path, width, height, step_seed, refs)
        if label.startswith(("character", "place")):
            log(f"  {label}")
    for i, (stem, _, _) in enumerate(jobs, 1):
        upscale_to(Image.open(out_dir / "raw" / f"{stem}.png"), size).save(out_dir / f"{stem}.png")
        log(f"  image {i}/{len(jobs)} {stem}")


# ---------------------------------------------------------------- FLUX.2 [klein] on a CPU

def _cpu_klein(sb, jobs, out_dir, size, log, seed=0, steps=4, model="black-forest-labs/FLUX.2-klein-4B", **_):
    """FLUX.2 [klein] 4B on a CPU, in bfloat16. Fast on CPUs with AMX or AVX512-BF16 (Intel Xeon since Sapphire
    Rapids, AMD Zen 4 and later): about 100 s a picture, 150 to 200 s with a character sheet as reference.
    The text encoder and the image model do not fit in 16 GB together, so every prompt is encoded first,
    the encoder is freed, and then the pictures are drawn. Reference sheets are sent at reduced size, and place
    plates only for shots without characters, to keep the attention short."""
    import gc
    import time

    import torch
    from diffusers import Flux2KleinPipeline
    from PIL import Image

    from . import models
    from .upscale import upscale_to

    torch.set_num_threads(max(1, torch.get_num_threads()))
    plan = _klein_plan(sb, jobs, out_dir, seed, place_refs=True)
    source = models.source(model, "model_index.json")
    if plan:
        started = time.time()
        encoder = Flux2KleinPipeline.from_pretrained(source, transformer=None, vae=None, torch_dtype=torch.bfloat16)
        embeds = {}
        with torch.no_grad():
            for prompt, *_ in plan:
                if prompt not in embeds:
                    embeds[prompt] = encoder.encode_prompt(prompt, device="cpu")[0]
        del encoder
        gc.collect()
        log(f"  {len(embeds)} prompts encoded in {time.time() - started:.0f}s")
        pipe = Flux2KleinPipeline.from_pretrained(source, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
        pipe.set_progress_bar_config(disable=True)
        for n, (prompt, path, width, height, step_seed, refs, label) in enumerate(plan, 1):
            t = time.time()
            kwargs = dict(prompt_embeds=embeds[prompt], width=width, height=height, num_inference_steps=steps,
                          guidance_scale=1.0, generator=torch.Generator().manual_seed(step_seed))
            if refs:
                kwargs["image"] = [_ref_image(Image.open(r)) for r in refs]
            with torch.no_grad():
                pipe(**kwargs).images[0].save(path)
            log(f"  {n}/{len(plan)} {label} ({time.time() - t:.0f}s)")
        del pipe
        gc.collect()
    for i, (stem, _, _) in enumerate(jobs, 1):
        upscale_to(Image.open(out_dir / "raw" / f"{stem}.png"), size).save(out_dir / f"{stem}.png")
    log(f"  {len(jobs)} pictures upscaled")


def _ref_image(img, longest: int = 768):
    """A reference picture at reduced size: identity and colours survive, and the attention is much shorter."""
    from PIL import Image

    img = img.convert("RGB")
    scale = longest / max(img.size)
    if scale < 1:
        w, h = (round(img.width * scale / 16) * 16, round(img.height * scale / 16) * 16)
        img = img.resize((w, h), Image.LANCZOS)
    return img


def _hf_klein(sb, jobs, out_dir, size, log, seed=0, **_):
    from . import hosted

    try:
        _klein(sb, jobs, out_dir, size, log, _hosted_klein(), seed=seed)
    except hosted.QuotaError as exc:
        done = len(list(out_dir.glob("*.png")))
        raise RuntimeError(
            f"the free GPU allowance on Hugging Face is used up ({done} pictures finished and kept). A free account has "
            f"5 GPU minutes a day, reset 24 hours after it was first used; a PRO account has 40. Run the same command "
            f"again then and it carries on where it stopped. ({exc})") from exc


def _flux2_klein(sb, jobs, out_dir, size, log, seed=0, steps=4, model="black-forest-labs/FLUX.2-klein-4B", **_):
    _klein(sb, jobs, out_dir, size, log, _local_klein(model, steps, log), seed=seed)


def _kaggle_klein(sb, jobs, out_dir, size, log, seed=0, **_):
    from . import kaggle

    if not sb.get("_source"):
        raise RuntimeError("the Kaggle backend needs a storyboard loaded from a file")
    kaggle.images(Path(sb["_source"]), out_dir.parent, log=log, seed=seed)
    missing = [stem for stem, _, _ in jobs if not (out_dir / f"{stem}.png").exists()]
    if missing:
        raise RuntimeError(f"the Kaggle run finished without {len(missing)} pictures ({', '.join(missing[:5])}); run it again")


_RUN = {"placeholder": _placeholder, "sd-cpu": _sd_cpu, "cpu-klein": _cpu_klein, "hf-klein": _hf_klein, "flux2-klein": _flux2_klein,
        "kaggle-klein": _kaggle_klein}


def ensure_images(sb: dict, build: Path, backend: str, log=print, **options) -> dict[str, Path]:
    """Make the missing key frames. Returns {file stem: image path}; end states are under '<shot id>_then'."""
    if backend not in _RUN:
        raise ValueError(f"unknown image backend {backend!r}; choose from {', '.join(BACKENDS)}")
    out_dir = build / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = wanted(sb)
    missing = [j for j in jobs if not (out_dir / f"{j[0]}.png").exists()]
    if missing:
        log(f"images: making {len(missing)} of {len(jobs)} with {backend}")
        _RUN[backend](sb, missing, out_dir, canvas_size(sb), log, **{k: v for k, v in options.items() if v is not None})
    return {stem: out_dir / f"{stem}.png" for stem, _, _ in jobs}


def contact_sheet(sb: dict, images: dict[str, Path], out: Path, columns: int = 8) -> Path:
    """All key frames on one sheet, for a quick look before rendering."""
    from PIL import Image, ImageDraw

    stems = [stem for stem, _, _ in wanted(sb)]
    shots = {s["id"]: s for s in all_shots(sb)}
    tw, th = 216, 384
    rows = (len(stems) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * tw, rows * (th + 22)), "#111111")
    draw = ImageDraw.Draw(sheet)
    for i, stem in enumerate(stems):
        shot = shots[stem.removesuffix("_then")]
        x, y = (i % columns) * tw, (i // columns) * (th + 22)
        sheet.paste(Image.open(images[stem]).convert("RGB").resize((tw, th)), (x, y + 22))
        draw.text((x + 4, y + 4), f"{stem} {shot['camera']}>{shot['out']}", fill="#FFFFFF")
    sheet.save(out, quality=88)
    return out
