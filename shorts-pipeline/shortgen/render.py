"""Render: frames for every shot, transitions between shots, captions burned in, sound attached."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

from .motion import ease_in_out

HALF = {"whip": 5, "zoom": 3, "chain": 3, "flash": 2}  # frames on each side of the cut


def _scaled(img: np.ndarray, factor: float) -> np.ndarray:
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), 0, factor)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def whip(a: np.ndarray, b: np.ndarray, u: float, direction: int) -> np.ndarray:
    """Whip-pan: the two pictures slide past as one strip, smeared by the speed of the move."""
    h, w = a.shape[:2]
    offset = int(round(ease_in_out(u) * w))
    strip = np.concatenate([a, b] if direction > 0 else [b, a], axis=1)
    x = offset if direction > 0 else w - offset
    out = strip[:, x:x + w]
    speed = 6 * u * (1 - u)  # derivative of the easing curve
    kernel = 1 + 2 * int(w * 0.11 * speed)
    return cv2.blur(out, (kernel, 1)) if kernel > 1 else out


def zoom_through(a: np.ndarray, b: np.ndarray, u: float) -> np.ndarray:
    """Punch-in: the outgoing picture rushes forward and the incoming one settles back into place."""
    front = _scaled(a, 1 + 0.9 * u * u)
    back = _scaled(b, 1 + 0.35 * (1 - u) ** 2)
    out = cv2.addWeighted(front, 1 - ease_in_out(u), back, ease_in_out(u), 0)
    kernel = 1 + 2 * int(6 * 4 * u * (1 - u))
    return cv2.blur(out, (kernel, kernel)) if kernel > 1 else out


def flash(frame: np.ndarray, u: float) -> np.ndarray:
    """A white flash peaking on the cut (u = 0.5), the hit of an impact or a reveal."""
    w = 0.92 * (1 - abs(2 * u - 1)) ** 0.7
    return cv2.addWeighted(frame, 1 - w, np.full_like(frame, 255), w, 0)


def _join(kind: str, a: np.ndarray, b: np.ndarray, u: float, direction: int, outgoing: bool) -> np.ndarray:
    if kind == "whip":
        return whip(a, b, u, direction)
    if kind == "flash":
        return flash(a if outgoing else b, u)
    return zoom_through(a, b, u)


def frames(timeline: dict, sources: list):
    """Yield every frame of the film in order, as BGR arrays."""
    shots = timeline["shots"]
    for k, shot in enumerate(shots):
        n = shot["frames"]
        src = sources[k]
        nxt = shots[k + 1] if k + 1 < len(shots) else None
        prev = shots[k - 1] if k > 0 else None
        out_kind = None if (nxt is None or shot["out"] == "cut" or src.chained) else shot["out"]
        in_kind = None if (prev is None or prev["out"] == "cut" or sources[k - 1].chained) else prev["out"]
        h_out = min(HALF.get(out_kind, 0), n // 2, nxt["frames"] // 2) if out_kind else 0
        h_in = min(HALF.get(in_kind, 0), n // 2, prev["frames"] // 2) if in_kind else 0
        for i in range(n):
            frame = src.frame(i, n)
            if h_out and i >= n - h_out:
                u = (i - (n - h_out) + 0.5) / (2 * h_out)
                other = sources[k + 1].frame(0, nxt["frames"])
                frame = _join(out_kind, frame, other, u, 1 if k % 2 == 0 else -1, True)
            elif h_in and i < h_in:
                u = (h_in + i + 0.5) / (2 * h_in)
                other = sources[k - 1].frame(prev["frames"] - 1, prev["frames"])
                frame = _join(in_kind, other, frame, u, 1 if (k - 1) % 2 == 0 else -1, False)
            yield frame


def encode(timeline: dict, sources: list, build: Path, ass_name: str, mix_wav: Path, out: Path,
           fonts_dir: Path, crf: int = 18, log=print, post=None) -> Path:
    """Pipe the frames into ffmpeg, which burns the captions, levels the sound and writes the MP4."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is not installed or not on PATH")
    width, height, fps = timeline["width"], timeline["height"], timeline["fps"]
    local_fonts = build / "fonts"
    local_fonts.mkdir(exist_ok=True)
    for font in fonts_dir.glob("*.ttf"):
        if not (local_fonts / font.name).exists():
            shutil.copy(font, local_fonts / font.name)
    out = out.resolve()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
           "-i", str(mix_wav.resolve()), "-vf", f"subtitles={ass_name}:fontsdir=fonts",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, cwd=build)
    try:
        for index, frame in enumerate(frames(timeline, sources)):
            if post is not None:  # a film finish (look.Look), before the captions go on
                frame = post(frame, index)
            proc.stdin.write(np.ascontiguousarray(frame).tobytes())
            if index and index % (fps * 10) == 0:
                log(f"  rendered {index / fps:.0f}s of {timeline['duration']:.0f}s")
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="replace")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed: {err.strip()[-800:]}")
    return out
