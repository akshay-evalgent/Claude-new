"""Clips from the 4-step distilled Wan 2.2 image-to-video model, on two 16 GB GPUs (Kaggle's free 2x T4).

Runs on the GPU machine, not on yours: `shortgen.kaggle` sends this package there with a job file and runs
`python -m shortgen.gpu_wan job.json out_dir`.

How it fits on two T4s, which have no bf16 or fp8 support:
  - The model is a pair of 14B experts (high noise, then low noise), distilled by LightX2V to 4 steps
    (Apache-2.0). Each comes as a 5-bit GGUF (about 11 GB) and runs in fp16, one expert per GPU.
  - The UMT5 text encoder runs first, in fp32 across both GPUs, and is freed before the experts load.
    (T5-family encoders overflow in fp16.)
  - Each clip goes from the shot's opening picture to its closing one (Wan 2.2 does first-and-last frame).
  - Clips are made at 480x832 and 16 fps, then upscaled to the output size with Real-ESRGAN.
"""
from __future__ import annotations

import gc
import json
import os
import sys
import time
from pathlib import Path

from . import models

# the experts leave little room on each T4; without this, a long clip after a few others can fail for want of
# one contiguous block even when enough memory is free
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

BASE, GGUF_REPO, GGUF_FILES = models.WAN, models.WAN_GGUF, models.WAN_EXPERTS
WIDTH, HEIGHT, FPS = 480, 832, 16
MAX_FRAMES = 81


def num_frames(seconds: float) -> int:
    """Frames at 16 fps, rounded up to the 4k+1 lengths the model makes, between 17 and 81."""
    import math

    n = math.ceil(seconds * FPS)
    return min(MAX_FRAMES, max(17, 4 * math.ceil((n - 1) / 4) + 1))


def _encode(prompts: list[str]):
    import torch
    from transformers import AutoTokenizer, UMT5EncoderModel

    tok = AutoTokenizer.from_pretrained(models.source(BASE, "tokenizer"), subfolder="tokenizer")
    encoder = UMT5EncoderModel.from_pretrained(models.source(BASE, "text_encoder"), subfolder="text_encoder", torch_dtype=torch.float32, device_map="balanced")
    out = []
    with torch.no_grad():
        for prompt in prompts:
            ids = tok([prompt], padding="max_length", max_length=512, truncation=True, return_attention_mask=True, return_tensors="pt")
            emb = encoder(ids.input_ids.to(encoder.device), ids.attention_mask.to(encoder.device)).last_hidden_state.float().cpu()
            emb[:, int(ids.attention_mask.sum()):] = 0
            out.append(emb)
    del encoder
    gc.collect()
    torch.cuda.empty_cache()
    return tok, out


def _pipeline(tok, quant: str):
    import torch
    from accelerate.hooks import AlignDevicesHook, add_hook_to_module
    from diffusers import AutoencoderKLWan, GGUFQuantizationConfig, WanImageToVideoPipeline, WanTransformer3DModel

    experts = []
    for index, name in enumerate(GGUF_FILES):
        path = models.file(GGUF_REPO, name.format(q=quant))
        model = WanTransformer3DModel.from_single_file(
            path, quantization_config=GGUFQuantizationConfig(compute_dtype=torch.float16),
            config=models.source(BASE, "transformer/config.json"), subfolder="transformer", torch_dtype=torch.float16)
        experts.append(model.to(f"cuda:{index}"))
    # the low-noise expert lives on the second GPU; move its inputs there and its output back
    add_hook_to_module(experts[1], AlignDevicesHook(execution_device="cuda:1", io_same_device=True))
    vae = AutoencoderKLWan.from_pretrained(models.source(BASE, "vae"), subfolder="vae", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(models.source(BASE, "model_index.json"), transformer=experts[0], transformer_2=experts[1], vae=vae,
                                                   text_encoder=None, tokenizer=tok, torch_dtype=torch.float16)
    pipe.vae.to("cuda:0")
    pipe.vae.enable_tiling()
    return pipe


def _fit(path: Path):
    from PIL import Image

    img = Image.open(path).convert("RGB")
    scale = max(WIDTH / img.width, HEIGHT / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    x, y = (img.width - WIDTH) // 2, (img.height - HEIGHT) // 2
    return img.crop((x, y, x + WIDTH, y + HEIGHT))


def run(job_file: Path, out_dir: Path) -> None:
    import torch
    from diffusers.utils import export_to_video

    from .upscale import upscale_clip

    job = json.loads(job_file.read_text())
    root = job_file.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = [c for c in job["clips"] if not (out_dir / f"{c['id']}_hd.mp4").exists()]
    if not clips:
        return
    started = time.time()
    tok, embeds = _encode([c["prompt"] for c in clips])
    print(f"text encoded in {time.time() - started:.0f}s", flush=True)
    pipe = _pipeline(tok, job.get("quant", "Q5_K_M"))
    print(f"models loaded after {time.time() - started:.0f}s", flush=True)
    failed = []
    for count, (clip, emb) in enumerate(zip(clips, embeds), 1):
        t, n, frames = time.time(), num_frames(clip["seconds"]), None
        while frames is None:
            try:
                frames = pipe(image=_fit(root / clip["a"]), last_image=_fit(root / clip["b"]),
                              prompt_embeds=emb.to("cuda:0", torch.float16), height=HEIGHT, width=WIDTH, num_frames=n,
                              num_inference_steps=4, guidance_scale=1.0, guidance_scale_2=1.0,
                              generator=torch.Generator("cpu").manual_seed(int(clip["seed"]))).frames[0]
            except torch.OutOfMemoryError:
                _free()
                if n <= 17:
                    break
                # a shorter clip is stretched to the shot's length when the video is put together
                print(f"clip {clip['id']}: out of GPU memory at {n} frames; trying {n - 16}", flush=True)
                n -= 16
        if frames is None:
            print(f"clip {count}/{len(clips)} {clip['id']}: out of GPU memory even at 17 frames; skipped", flush=True)
            failed.append(clip["id"])
            continue
        raw = out_dir / f"{clip['id']}.mp4"
        export_to_video(frames, str(raw), fps=FPS)
        del frames
        _free()
        upscale_clip(raw, out_dir / f"{clip['id']}_hd.mp4", tuple(job["size"]))
        _free()  # the upscaler's activations at full size are large; give them back before the next clip
        print(f"clip {count}/{len(clips)} {clip['id']}: {n} frames in {time.time() - t:.0f}s", flush=True)
    if failed:
        sys.exit(f"{len(failed)} clips failed: {', '.join(failed)}")


def _free() -> None:
    import torch

    gc.collect()
    torch.cuda.empty_cache()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
