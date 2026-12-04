"""Free hosted GPUs: Hugging Face Spaces called through gradio_client.

Each call runs an open model on a Space's shared GPU (ZeroGPU). A free Hugging Face account is enough;
put its access token in the HF_TOKEN environment variable. Free accounts get a daily GPU allowance,
so a long run can stop part way: everything made so far is cached and the next run carries on.
"""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

IMAGE_SPACE = "black-forest-labs/FLUX.2-klein-4B"          # FLUX.2 [klein] 4B, Apache-2.0
VIDEO_SPACE = "multimodalart/wan-2-2-first-last-frame"      # Wan 2.2 first-and-last-frame, Apache-2.0
MAX_SIDE = 1024          # the image Space's size limit
CLIP_SECONDS = (0.5, 5.1)

_clients: dict[str, object] = {}


class QuotaError(RuntimeError):
    """The Space refused the call because the account's GPU allowance is used up."""


def _client(space: str):
    if space not in _clients:
        try:
            from gradio_client import Client
        except ImportError as exc:  # pragma: no cover - depends on the install
            raise RuntimeError("hosted backends need gradio_client: pip install gradio_client") from exc
        token = os.environ.get("HF_TOKEN") or None
        if token is None:
            print("  note: HF_TOKEN is not set; anonymous use of a Space gets very little GPU time")
        _clients[space] = Client(space, token=token, verbose=False)
    return _clients[space]


def _file_from(result) -> str:
    """The path of the first file in a Gradio result, whatever shape the result takes."""
    item = result[0] if isinstance(result, (list, tuple)) else result
    if isinstance(item, dict):
        item = item.get("video") or item.get("path") or (item.get("image") or {}).get("path")
        if isinstance(item, dict):
            item = item.get("path")
    if not item or not Path(str(item)).exists():
        raise RuntimeError(f"the Space returned no file: {str(result)[:200]}")
    return str(item)


def _call(space: str, api: str, tries: int = 3, **kwargs) -> str:
    last = None
    for attempt in range(1, tries + 1):
        try:
            return _file_from(_client(space).predict(api_name=api, **kwargs))
        except Exception as exc:  # gradio_client raises several unrelated types
            text = str(exc)
            if "quota" in text.lower() or "exceeded" in text.lower():
                raise QuotaError(text.strip()[:300]) from exc
            last = exc
            time.sleep(4 * attempt)
    raise RuntimeError(f"{space} failed {tries} times: {type(last).__name__}: {str(last)[:300]}")


def image(prompt: str, out: Path, width: int, height: int, seed: int, refs: list[Path] | tuple = ()) -> Path:
    """One FLUX.2 [klein] 4B image, optionally guided by reference images (characters, places, a frame to edit)."""
    from gradio_client import handle_file

    width, height = (max(256, min(MAX_SIDE, v)) // 16 * 16 for v in (width, height))
    path = _call(IMAGE_SPACE, "/infer", prompt=prompt, input_images=[{"image": handle_file(str(p))} for p in refs],
                 mode_choice="Distilled (4 steps)", seed=seed, randomize_seed=False, width=width, height=height,
                 num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False)
    _save_png(path, out)
    return out


def clip(first: Path, last: Path, prompt: str, out: Path, seconds: float, seed: int, negative: str = "") -> Path:
    """One Wan 2.2 clip that starts on `first` and ends on `last` (16 fps, about 480x848)."""
    from gradio_client import handle_file

    seconds = round(min(max(seconds, CLIP_SECONDS[0]), CLIP_SECONDS[1]), 1)
    kwargs = dict(start_image_pil=handle_file(str(first)), end_image_pil=handle_file(str(last)), prompt=prompt,
                  duration_seconds=seconds, steps=8, guidance_scale=1.0, guidance_scale_2=1.0, seed=seed, randomize_seed=False)
    if negative:
        kwargs["negative_prompt"] = negative
    path = _call(VIDEO_SPACE, "/generate_video", **kwargs)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(path, out)
    return out


def _save_png(src: str, out: Path) -> None:
    from PIL import Image

    out.parent.mkdir(parents=True, exist_ok=True)
    Image.open(src).convert("RGB").save(out)
