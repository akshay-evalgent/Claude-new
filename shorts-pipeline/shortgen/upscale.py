"""Upscaling with Real-ESRGAN's anime video model (realesr-animevideov3, BSD-3-Clause).

A small network: on four CPU cores about 7 s for a 576x1024 still and 3 s for a 480x848 video frame;
on a GPU a small fraction of a second. It keeps ink lines crisp where plain resizing turns them soft.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

import numpy as np

WEIGHTS_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth"
_model = None


def _weights() -> Path:
    from . import models
    from .fonts import cache_dir

    saved = models.upscaler_weights()
    if saved:
        return saved
    path = cache_dir().parent / "realesr-animevideov3.pth"
    if not path.exists():
        with urllib.request.urlopen(WEIGHTS_URL, timeout=120) as resp:
            data = resp.read()
        if len(data) < 1_000_000:
            raise RuntimeError("the upscaler weights did not download completely")
        path.write_bytes(data)
    return path


def _load():
    global _model
    if _model is None:
        import torch
        from torch import nn
        from torch.nn import functional as F

        class SRVGGNetCompact(nn.Module):
            def __init__(self, feat: int = 64, convs: int = 16, scale: int = 4):
                super().__init__()
                self.scale = scale
                layers = [nn.Conv2d(3, feat, 3, 1, 1), nn.PReLU(num_parameters=feat)]
                for _ in range(convs):
                    layers += [nn.Conv2d(feat, feat, 3, 1, 1), nn.PReLU(num_parameters=feat)]
                layers.append(nn.Conv2d(feat, 3 * scale * scale, 3, 1, 1))
                self.body = nn.ModuleList(layers)
                self.upsampler = nn.PixelShuffle(scale)

            def forward(self, x):
                out = x
                for layer in self.body:
                    out = layer(out)
                return self.upsampler(out) + F.interpolate(x, scale_factor=self.scale, mode="nearest")

        model = SRVGGNetCompact()
        state = torch.load(_weights(), map_location="cpu", weights_only=True)
        model.load_state_dict(state.get("params", state))
        _model = model.eval().to("cuda" if torch.cuda.is_available() else "cpu")
    return _model


def upscale_rgb(rgb: np.ndarray) -> np.ndarray:
    """uint8 RGB HxWx3 -> uint8 RGB 4Hx4Wx3."""
    import torch

    model = _load()
    device = next(model.parameters()).device
    x = torch.from_numpy(rgb.astype(np.float32) / 255.0).permute(2, 0, 1)[None].to(device)
    with torch.inference_mode():
        y = model(x).clamp_(0, 1)
    return (y[0].permute(1, 2, 0).cpu().numpy() * 255 + 0.5).astype(np.uint8)


def upscale_to(img, size: tuple[int, int]):
    """PIL image -> PIL image that fills `size` (centre-cropped), upscaled by the model when it is smaller."""
    from PIL import Image

    img = img.convert("RGB")
    if img.width < size[0] or img.height < size[1]:
        img = Image.fromarray(upscale_rgb(np.asarray(img)))
    scale = max(size[0] / img.width, size[1] / img.height)
    img = img.resize((max(size[0], round(img.width * scale)), max(size[1], round(img.height * scale))), Image.LANCZOS)
    left, top = (img.width - size[0]) // 2, (img.height - size[1]) // 2
    return img.crop((left, top, left + size[0], top + size[1]))


def upscale_clip(src: Path, dst: Path, size: tuple[int, int], fps_hint: int = 16, log=print) -> Path:
    """Upscale every frame of a clip to `size` and save it losslessly enough to edit (x264 crf 12)."""
    import subprocess

    import cv2

    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or fps_hint
    w, h = size
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps}",
                             "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", str(dst)],
                            stdin=subprocess.PIPE)
    count = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        big = upscale_rgb(frame[:, :, ::-1])[:, :, ::-1]
        scale = max(w / big.shape[1], h / big.shape[0])
        big = cv2.resize(big, (max(w, round(big.shape[1] * scale)), max(h, round(big.shape[0] * scale))), interpolation=cv2.INTER_AREA)
        x, y = (big.shape[1] - w) // 2, (big.shape[0] - h) // 2
        proc.stdin.write(np.ascontiguousarray(big[y:y + h, x:x + w]).tobytes())
        count += 1
    cap.release()
    proc.stdin.close()
    if proc.wait() != 0 or count == 0:
        raise RuntimeError(f"could not upscale {src}")
    return dst
