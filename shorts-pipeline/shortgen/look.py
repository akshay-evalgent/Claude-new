"""Look: a film finish applied to every frame before captions are burned in, on a CPU.

  bloom       bright lights glow into their surroundings
  light rays  bright sources throw soft rays (a radial blur of the highlights toward the light, at quarter size)
  grade       a gentle filmic S-curve, cool shadows and warm highlights, a touch more saturation
  vignette    corners darken slightly, drawing the eye to the middle
  grain       fine moving luminance grain, so flat areas do not look digital
About 40 ms a frame at 1080x1920.
"""
from __future__ import annotations

import cv2
import numpy as np


class Look:
    def __init__(self, width: int, height: int, bloom: float = 0.22, rays: float = 0.35, grain: float = 3.2,
                 vignette: float = 0.22, seed: int = 0):
        self.w, self.h = width, height
        self.bloom, self.rays = bloom, rays
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        r = np.sqrt(((xx - width / 2) / (width / 2)) ** 2 + ((yy - height / 2) / (height / 2)) ** 2) / np.sqrt(2)
        self.vignette = (1 - vignette * np.clip(r, 0, 1) ** 2.2)[..., None].astype(np.float32)
        rng = np.random.default_rng(seed)
        self.grain = [cv2.GaussianBlur(rng.normal(0, grain, (height, width)).astype(np.float32), (0, 0), 0.7)[..., None]
                      for _ in range(6)]
        # tone curve: filmic S, applied per channel through a lookup table, with a cool lift and warm roll-off
        x = np.linspace(0, 1, 256, dtype=np.float32)
        s = x + 0.12 * np.sin(2 * np.pi * (x - 0.5)) * x * (1 - x) * 4 * 0.5
        lut = np.stack([s + 0.018 * (1 - x) ** 3, s, s - 0.012 * (1 - x) ** 3], axis=1)  # BGR: blue lifted in shadows
        lut[:, 2] += 0.02 * x ** 2  # red warmed in highlights
        self.lut = (np.clip(lut, 0, 1) * 255).astype(np.uint8)
        self.light = None  # smoothed position of the brightest source, for the rays

    def __call__(self, frame: np.ndarray, index: int) -> np.ndarray:
        f = frame.astype(np.float32)
        small = cv2.resize(frame, (self.w // 4, self.h // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
        lum = small @ np.float32([0.114, 0.587, 0.299])
        bright = np.clip((lum - 185) / 70, 0, 1)[..., None] * small
        if self.bloom:
            glow = cv2.GaussianBlur(bright, (0, 0), self.w / 4 * 0.03)
            f += cv2.resize(glow, (self.w, self.h), interpolation=cv2.INTER_LINEAR) * self.bloom
        if self.rays and bright.max() > 8:
            weight = bright.sum(axis=2)
            total = weight.sum()
            ys, xs = np.mgrid[0:weight.shape[0], 0:weight.shape[1]]
            pos = np.array([(xs * weight).sum() / total, (ys * weight).sum() / total], np.float32)
            self.light = pos if self.light is None or np.abs(self.light - pos).max() > weight.shape[1] * 0.3 else self.light * 0.85 + pos * 0.15
            f += cv2.resize(_radial_blur(bright, self.light), (self.w, self.h), interpolation=cv2.INTER_LINEAR) * self.rays
        f = np.clip(f, 0, 255).astype(np.uint8)
        graded = np.empty_like(f)
        for c in range(3):
            graded[..., c] = cv2.LUT(f[..., c], self.lut[:, c])
        hsv = cv2.cvtColor(graded, cv2.COLOR_BGR2HSV)
        hsv[..., 1] = cv2.multiply(hsv[..., 1], 1.08)
        g = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR).astype(np.float32) * self.vignette + self.grain[index % len(self.grain)]
        return np.clip(g, 0, 255).astype(np.uint8)


def _radial_blur(img: np.ndarray, centre: np.ndarray, samples: int = 10, reach: float = 0.35) -> np.ndarray:
    """Smear the highlights toward `centre`: the streaks of light rays."""
    h, w = img.shape[:2]
    acc = np.zeros_like(img)
    for k in range(samples):
        scale = 1 + reach * k / samples
        m = np.float32([[scale, 0, centre[0] * (1 - scale)], [0, scale, centre[1] * (1 - scale)]])
        acc += cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * (1 - k / samples)
    return acc / samples
