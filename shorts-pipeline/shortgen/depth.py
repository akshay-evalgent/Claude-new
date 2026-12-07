"""Depth: camera moves through a depth map of each still (2.5D), all on a CPU.

A depth map is estimated for every key frame with Depth Anything V2 Small (Apache-2.0, 25M parameters, about a
second a picture on a CPU). The camera then moves as if the picture had depth:
  - parallax: when the camera travels, near things slide further than far things; when it dollies in, near things
    grow faster than far ones. Each output pixel looks up where it comes from in the still, corrected by the depth
    found there (a few fixed-point steps of a backward warp, as in parallax shaders).
  - depth of field: sharp at the subject's depth (the shot's `focus` point, or the middle), softer in front and behind.
  - atmosphere: far things fade a little into the scene's own haze colour.
The moves themselves are the same as the flat camera's (motion.camera_rect), fast ones and motion blur included.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from .motion import FAST, CameraSource

MODEL = "depth-anything/Depth-Anything-V2-Small-hf"
_model = {}


def _estimate(rgb: np.ndarray) -> np.ndarray:
    import torch
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation

    from . import models

    if not _model:
        source = models.source(MODEL, "config.json")
        _model["processor"] = AutoImageProcessor.from_pretrained(source)
        _model["net"] = AutoModelForDepthEstimation.from_pretrained(source).eval()
    inputs = _model["processor"](images=rgb, return_tensors="pt")
    with torch.no_grad():
        pred = _model["net"](**inputs).predicted_depth[0].float().numpy()
    return pred


def depth_map(image: Path, size: tuple[int, int] | None = None) -> np.ndarray:
    """Depth of a still, 0 far to 1 near, at `size` (width, height) or the picture's own size.
    Cached beside the picture as <name>.depth.png (16-bit)."""
    cache = image.with_suffix(".depth.png")
    if cache.exists() and cache.stat().st_mtime >= image.stat().st_mtime:
        d = cv2.imread(str(cache), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535.0
    else:
        bgr = cv2.imread(str(image), cv2.IMREAD_COLOR)
        pred = _estimate(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))  # relative inverse depth: larger is nearer
        lo, hi = np.percentile(pred, 1), np.percentile(pred, 99)
        d = np.clip((pred - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)
        d = cv2.resize(d, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_CUBIC)
        # soften the steps a little, so edges stretch instead of tearing when the camera moves
        d = cv2.GaussianBlur(cv2.medianBlur((d * 255).astype(np.uint8), 5).astype(np.float32) / 255.0, (0, 0), 2.0)
        cv2.imwrite(str(cache), (np.clip(d, 0, 1) * 65535).astype(np.uint16))
    if size and (d.shape[1], d.shape[0]) != tuple(size):
        d = cv2.resize(d, tuple(size), interpolation=cv2.INTER_LINEAR)
    return d


class DepthCameraSource(CameraSource):
    """A still with a camera that moves through its depth. Same arguments as CameraSource, plus the depth map."""

    max_taps = 6  # each blur tap is a full warp here

    def __init__(self, image: Path, shot: dict, out_size: tuple[int, int], fps: int, then_image: Path | None = None,
                 then_at: float = 0.45, parallax: float = 0.45, dof: float | None = None, haze: float = 0.14):
        super().__init__(image, shot, out_size, fps, then_image, then_at)
        self.depth = depth_map(Path(image), (self.img.shape[1], self.img.shape[0]))
        h, w = self.depth.shape
        fx, fy = shot.get("focus") or (0.5, 0.45)
        x0, y0 = int(fx * w), int(fy * h)
        patch = self.depth[max(0, y0 - h // 12): y0 + h // 12, max(0, x0 - w // 8): x0 + w // 8]
        self.focus_depth = float(np.median(patch)) if patch.size else 0.5
        self.parallax = parallax
        # close shots of people get a shallow focus; wide shots of places keep more in focus
        self.dof = dof if dof is not None else (1.0 if shot.get("cast") or shot.get("focus") else 0.45)
        self.haze = haze
        far = self.depth < np.percentile(self.depth, 15)
        self.haze_colour = (cv2.mean(self.img, mask=far.astype(np.uint8))[:3] if far.any() else cv2.mean(self.img)[:3])
        ow, oh = out_size
        self.u, self.v = np.meshgrid(np.arange(ow, dtype=np.float32) - ow / 2, np.arange(oh, dtype=np.float32) - oh / 2)
        # the framing parallax is measured from: where a fast move lands, or the middle of a calm one
        self.ref = self.rect(1.0 if shot["camera"] in FAST else 0.5)

    def _maps(self, p: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        z, cx, cy, roll = self.rect(p)
        z, cx, cy = float(z), float(cx), float(cy)
        c, s = float(np.cos(np.radians(roll)) * z), float(np.sin(np.radians(roll)) * z)
        bx = (cx + c * self.u - s * self.v).astype(np.float32)
        by = (cy + s * self.u + c * self.v).astype(np.float32)
        zr, rx, ry = float(self.ref[0]), float(self.ref[1]), float(self.ref[2])
        dx, dy, m = cx - rx, cy - ry, z / zr
        x, y = bx, by
        for _ in range(3):  # fixed point: the depth at the source decides how far that source moved
            d = cv2.remap(self.depth, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            k = (d - self.focus_depth) * self.parallax
            scale = np.power(m, k, dtype=np.float32)  # dolly: near things (k > 0) grow faster when m < 1
            x = (cx + (bx - cx) * scale + dx * k).astype(np.float32)
            y = (cy + (by - cy) * scale + dy * k).astype(np.float32)
        d = cv2.remap(self.depth, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return x, y, d

    def _render(self, img: np.ndarray, p: float) -> np.ndarray:
        x, y, d = self._maps(p)
        out = cv2.remap(img, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return finish(out, d, self.focus_depth, self.dof, self.haze, self.haze_colour)


def finish(frame: np.ndarray, depth: np.ndarray, focus_depth: float, dof: float, haze: float, haze_colour) -> np.ndarray:
    """Depth of field and atmospheric haze for one frame, given its depth map."""
    f = frame.astype(np.float32)
    if dof > 0:
        w = frame.shape[1]
        soft = cv2.GaussianBlur(f, (0, 0), w * 0.0028)
        softer = cv2.GaussianBlur(soft, (0, 0), w * 0.006)
        amount = np.clip(np.abs(depth - focus_depth) * 2.6 * dof, 0, 2)[..., None]
        a1, a2 = np.minimum(amount, 1), np.maximum(amount - 1, 0)
        f = f * (1 - a1) + soft * a1
        f = f * (1 - a2) + softer * a2
    if haze > 0:
        mist = (haze * (1 - depth) ** 2)[..., None]
        f = f * (1 - mist) + np.float32(haze_colour) * mist
    return np.clip(f, 0, 255).astype(np.uint8)
