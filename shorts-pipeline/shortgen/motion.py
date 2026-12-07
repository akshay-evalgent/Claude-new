"""Motion: turns each shot's key frame into moving frames.

Backends
  camera   moves a virtual camera over the still (push, pull, pan, tilt); runs on a CPU. A shot with a
           `then` end state snaps to its second frame part way through, on the same camera path
  depth    the same moves through a depth map of the still (2.5D): the foreground slides against the
           background, with depth of field and atmospheric haze; runs on a CPU (see depth.py)
  hf-wan   Wan 2.2 first-and-last-frame model (Apache-2.0) on a free Hugging Face Space: the model
           animates the characters from the shot's opening framing to its closing one (or to the `then`
           end state); clips are upscaled with Real-ESRGAN on the CPU
  kaggle-wan  the same Wan 2.2 model, distilled to 4 steps and quantised to fit Kaggle's free 2x T4, in a private
           Kaggle notebook (see kaggle.py and gpu_wan.py)
  wan      the Wan 2.1 first-and-last-frame model on your own GPU (24 GB class)

With either Wan backend, `out: chain` ends a clip on the next shot's opening frame, so two scenes join in
one continuous move. A shot the video model cannot make (quota used up, an error) falls back to `camera`.
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

BACKENDS = ("camera", "depth", "hf-wan", "kaggle-wan", "wan")
CAMERA_PHRASE = {
    "static": "the camera holds still", "push_in": "the camera pushes in smoothly", "pull_out": "the camera pulls back smoothly",
    "pan_left": "the camera pans left", "pan_right": "the camera pans right",
    "tilt_up": "the camera tilts up", "tilt_down": "the camera tilts down",
    "snap_in": "the camera snaps in fast", "snap_out": "the camera snaps back fast",
    "crash_zoom": "a sudden crash zoom", "punch_in": "the camera punches in", "rush_left": "the camera rushes left",
    "rush_right": "the camera rushes right", "shake": "handheld camera, shaking", "dutch_in": "the camera pushes in and tilts",
    "impact": "the camera jolts on impact",
}
# Fast moves for high-energy Shorts: the camera lands its move in the first fifth of the shot, then drifts,
# so every cut arrives with a jolt of motion. Fast frames get motion blur (see CameraSource.frame).
FAST = ("snap_in", "snap_out", "crash_zoom", "punch_in", "rush_left", "rush_right", "impact")
SNAP = 0.2  # share of the shot the fast part of a move takes


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 2.4


def ease_in_out(p: float) -> float:
    return p * p * (3 - 2 * p)


def ease_out_expo(p: float) -> float:
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def _snap(p: float, at: float = SNAP) -> float:
    """0..1 over the first `at` of the shot, fast then settling: the shape of a snap zoom."""
    return ease_out_expo(min(1.0, p / at))


def _shake(t: float, amount: float, seed: float = 0.0) -> tuple[float, float, float]:
    """Handheld wobble at time t (seconds): x and y as a share of the frame, and roll in degrees."""
    x = math.sin(t * 13.1 + seed) * 0.6 + math.sin(t * 29.3 + seed * 2) * 0.4
    y = math.sin(t * 11.7 + seed * 3) * 0.6 + math.sin(t * 23.9 + seed) * 0.4
    r = math.sin(t * 7.3 + seed * 5)
    return x * amount, y * amount, r * amount * 60


def camera_rect(camera: str, p: float, out_size: tuple[int, int], canvas: tuple[int, int],
                seconds: float, focus=None) -> tuple[float, float, float, float]:
    """Where the camera looks at progress p (0..1): returns (zoom, centre x, centre y, roll in degrees), the
    centre in canvas pixels. zoom 1.0 shows the frame at its native size; larger values show more of the canvas."""
    w, h = out_size
    cw, ch = canvas
    z_max = min(cw / w, ch / h)
    z_near = 1.0 + (z_max - 1.0) * 0.22
    amount = min(1.0, 0.5 + seconds / 4.0)  # short shots travel less, so they do not lurch
    fx, fy = focus if focus else (0.5, 0.5)
    if camera in FAST or camera in ("shake", "dutch_in"):
        return _fast_rect(camera, p, (w, h), (cw, ch), seconds, (fx, fy), z_max)
    if camera == "push_in":
        z = z_max + (z_near - z_max) * amount * ease_out(p)
    elif camera == "pull_out":
        z = z_near + (z_max - z_near) * (1 - amount + amount * ease_out(p))
    elif camera == "static":
        z = z_max - (z_max - 1.0) * 0.25 - (z_max - 1.0) * 0.12 * p
    else:
        z = 1.0 + (z_max - 1.0) * 0.1
    half_w, half_h = w * z / 2, h * z / 2
    cx, cy = cw * fx, ch * fy
    t = (ease_in_out(p) - 0.5) * amount
    if camera in ("pan_left", "pan_right"):
        cx = cw / 2 + (cw - 2 * half_w) * t * (1 if camera == "pan_right" else -1)
    elif camera in ("tilt_up", "tilt_down"):
        cy = ch / 2 + (ch - 2 * half_h) * t * (1 if camera == "tilt_down" else -1)
    cx = min(max(cx, half_w), cw - half_w)
    cy = min(max(cy, half_h), ch - half_h)
    return z, cx, cy, 0.0


def _fast_rect(camera, p, out_size, canvas, seconds, focus, z_max):
    w, h = out_size
    cw, ch = canvas
    t = p * seconds
    # zoom, as a share of the whole canvas: wide, a close framing, and a punch past it (all relative, so a
    # canvas of any size moves the same way)
    wide, close, tight, d = z_max * 0.96, z_max * 0.6, z_max * 0.46, z_max
    roll = sx = sy = travel = 0.0
    lean = 0.0  # 0 frames the canvas centre, 1 the focus point
    if camera == "snap_in":
        z = wide + (close - wide) * _snap(p) - 0.04 * d * p
        lean = _snap(p)
    elif camera == "snap_out":
        z = close + (wide - close) * _snap(p) + 0.02 * d * p
        lean = 1 - _snap(p)
    elif camera == "crash_zoom":
        z = wide + (tight - wide) * _snap(p, 0.14) - 0.03 * d * p
        lean = _snap(p, 0.14)
        sx, sy, roll = _shake(t, 0.02 * math.exp(-max(0.0, p - 0.14) * seconds * 4) * (p >= 0.1))
    elif camera == "punch_in":  # two jump-cut zooms, no travel between them
        z = (0.98 if p < 0.45 else 0.64) * d - 0.03 * d * p
        lean = 0.0 if p < 0.45 else 1.0
    elif camera in ("rush_left", "rush_right"):
        z = 0.7 * d - 0.03 * d * p
        lean = 0.5
        # starts at one edge of the canvas and rushes across to the middle
        travel = (1 - _snap(p, 0.3)) * (1 if camera == "rush_left" else -1) * (cw - w * z) / 2
    elif camera == "shake":
        z = (0.92 - 0.1 * p) * d
        lean = p
        sx, sy, roll = _shake(t, 0.008, seed=1.3)
    elif camera == "dutch_in":
        z = (0.95 - 0.16 * ease_in_out(p)) * d
        lean = ease_in_out(p)
        roll = -7 * ease_in_out(p)
    else:  # impact: a hit at the start that shakes out
        z = (0.8 - 0.03 * p) * d
        lean = 0.6
        sx, sy, roll = _shake(t, 0.045 * math.exp(-t * 4), seed=2.1)
    fx, fy = focus
    cx = cw * (0.5 + (fx - 0.5) * lean) + travel
    cy = ch * (0.5 + (fy - 0.5) * lean)
    half_w, half_h = w * z / 2, h * z / 2
    cx = min(max(cx, half_w), cw - half_w) if half_w * 2 <= cw else cw / 2
    cy = min(max(cy, half_h), ch - half_h) if half_h * 2 <= ch else ch / 2
    # the shake goes on after the frame is kept on the canvas, so it is never clamped away; it is small
    # enough that the reflected border rarely shows, and then only for a frame or two
    return z, cx + sx * w * z, cy + sy * h * z, roll


def crop(canvas_img: np.ndarray, rect, out_size: tuple[int, int]) -> np.ndarray:
    z, cx, cy = rect[:3]
    roll = math.radians(rect[3]) if len(rect) > 3 else 0.0
    w, h = out_size
    c, s = math.cos(roll) * z, math.sin(roll) * z
    # output pixel (u, v) reads the canvas at centre + rotate(roll) * zoom * ((u, v) - frame centre)
    m = np.float32([[c, -s, cx - c * w / 2 + s * h / 2], [s, c, cy - s * w / 2 - c * h / 2]])
    return cv2.warpAffine(canvas_img, m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def _speed(a, b, out_size) -> float:
    """How far the picture moves between two camera positions, as a share of the frame."""
    w, h = out_size
    return abs(a[0] - b[0]) / max(a[0], 1e-6) + abs(a[1] - b[1]) / (w * a[0]) + abs(a[2] - b[2]) / (h * a[0]) \
        + abs((a[3] if len(a) > 3 else 0) - (b[3] if len(b) > 3 else 0)) / 40


def _read(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"could not read the key frame {path}")
    return img


class CameraSource:
    """A still with a moving camera; with an end-state image, the picture changes part way through."""
    chained = False

    def __init__(self, image: Path, shot: dict, out_size: tuple[int, int], fps: int,
                 then_image: Path | None = None, then_at: float = 0.45):
        self.img = _read(image)
        self.then_img = _read(then_image) if then_image else None
        if self.then_img is not None and self.then_img.shape != self.img.shape:
            self.then_img = cv2.resize(self.then_img, (self.img.shape[1], self.img.shape[0]), interpolation=cv2.INTER_AREA)
        self.then_at = then_at
        self.shot, self.out_size = shot, out_size
        self.seconds = shot["frames"] / fps

    def rect(self, p: float):
        return camera_rect(self.shot["camera"], p, self.out_size, (self.img.shape[1], self.img.shape[0]),
                           self.seconds, self.shot.get("focus"))

    max_taps = 12

    def _render(self, img: np.ndarray, p: float) -> np.ndarray:
        return crop(img, self.rect(p), self.out_size)

    def frame(self, i: int, n: int) -> np.ndarray:
        p = i / max(1, n - 1)
        img = self.then_img if self.then_img is not None and p >= self.then_at else self.img
        rect = self.rect(p)
        if i == 0 or self.shot["camera"] == "punch_in":  # a jump has no blur
            return self._render(img, p)
        # motion blur: average the frame over the second half of the step since the last one (a 180-degree shutter)
        step = 1 / max(1, n - 1)
        speed = _speed(rect, self.rect(p - step), self.out_size)
        taps = min(self.max_taps, int(speed / 0.01))
        if taps < 2:
            return self._render(img, p)
        acc = np.zeros((self.out_size[1], self.out_size[0], 3), np.float32)
        for k in range(taps):
            acc += self._render(img, p - step * 0.5 * k / (taps - 1))
        return (acc / taps).astype(np.uint8)

    def framing(self, p: float, end_state: bool = False) -> np.ndarray:
        """The picture at progress p, from the end-state image when asked and there is one."""
        img = self.then_img if end_state and self.then_img is not None else self.img
        return crop(img, self.rect(p), self.out_size)


class ClipSource:
    """A generated video clip, stretched or squeezed to the shot's length."""

    def __init__(self, clip: Path, out_size: tuple[int, int], chained: bool):
        cap = cv2.VideoCapture(str(clip))
        self.frames = []
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            scale = max(out_size[0] / frame.shape[1], out_size[1] / frame.shape[0])
            frame = cv2.resize(frame, (math.ceil(frame.shape[1] * scale), math.ceil(frame.shape[0] * scale)), interpolation=cv2.INTER_LANCZOS4)
            x, y = (frame.shape[1] - out_size[0]) // 2, (frame.shape[0] - out_size[1]) // 2
            self.frames.append(frame[y:y + out_size[1], x:x + out_size[0]])
        cap.release()
        if not self.frames:
            raise RuntimeError(f"the clip {clip} has no frames")
        self.chained = chained

    def frame(self, i: int, n: int) -> np.ndarray:
        return self.frames[round(i * (len(self.frames) - 1) / max(1, n - 1))]


def clip_prompt(sb: dict, shot: dict) -> str:
    """What the video model should animate: the action, the acting and how it changes, and the camera."""
    from .storyboard import _expression_text

    parts = ["2D cartoon animation", (shot.get("motion") or shot["image"]).rstrip(".")]
    if _expression_text(shot):
        parts.append("Expression: " + _expression_text(shot))
    if shot.get("then"):
        change = "; ".join(t.rstrip(".") for t in (shot["then"].get("expression"), shot["then"].get("action")) if t)
        parts.append(f"Then, in one snappy cartoon beat: {change}")
    parts.append(CAMERA_PHRASE[shot["camera"]])
    parts.append("Lively, exaggerated character acting. Keep the drawing style, ink outlines, faces and colours unchanged")
    return ". ".join(parts) + "."


def _endpoints(sb, timeline, images, index):
    """The opening and closing pictures of a shot's clip, as BGR arrays at the output size."""
    entry = timeline["shots"][index]
    out_size = (timeline["width"], timeline["height"])
    shot = _shot_index(sb)[entry["id"]]
    source = CameraSource(images[entry["id"]], entry, out_size, timeline["fps"], images.get(f"{entry['id']}_then"))
    first = source.framing(0.0)
    chained = entry["out"] == "chain" and index + 1 < len(timeline["shots"])
    if chained:
        nxt = timeline["shots"][index + 1]
        last = CameraSource(images[nxt["id"]], nxt, out_size, timeline["fps"]).framing(0.0)
    else:
        last = source.framing(1.0, end_state=bool(shot.get("then")))
    return first, last, chained


def _shot_index(sb):
    from .storyboard import all_shots

    return {s["id"]: s for s in all_shots(sb)}


ANIMATE = ("all", "characters", "then")


def wants_clip(shot: dict, animate: str) -> bool:
    """Which shots get a video-model clip: all, those with characters, or only those whose acting changes (`then`)."""
    if animate == "characters":
        return bool(shot.get("cast"))
    if animate == "then":
        return bool(shot.get("then"))
    return True


def hosted_clips(sb: dict, timeline: dict, images: dict[str, Path], build: Path, log=print, seed: int = 0,
                 animate: str = "all") -> dict[str, Path | None]:
    """Clips from the free Wan 2.2 Space, upscaled to the output size. Returns {shot id: clip, or None to use the camera}.
    A free Hugging Face account has 5 GPU minutes a day (about 6 to 8 clips); finished clips are kept, so running
    the same command the next day carries on where it stopped."""
    from . import hosted
    from .upscale import upscale_clip

    out_dir = build / "clips"
    (out_dir / "ends").mkdir(parents=True, exist_ok=True)
    shots = _shot_index(sb)
    out_size = (timeline["width"], timeline["height"])
    result: dict[str, Path | None] = {}
    stopped = None
    chosen = [e for e in timeline["shots"] if wants_clip(shots[e["id"]], animate)]
    todo = [e for e in chosen if not (out_dir / f"{e['id']}_hd.mp4").exists()]
    if todo:
        log(f"motion: {len(todo)} of {len(chosen)} clips to make on {hosted.VIDEO_SPACE}")
    for index, entry in enumerate(timeline["shots"]):
        sid = entry["id"]
        if not wants_clip(shots[sid], animate):
            result[sid] = None
            continue
        hd, raw = out_dir / f"{sid}_hd.mp4", out_dir / f"{sid}.mp4"
        if hd.exists():
            result[sid] = hd
            continue
        if not raw.exists():
            if stopped:
                result[sid] = None
                continue
            first, last, _ = _endpoints(sb, timeline, images, index)
            ends = []
            for name, img in (("a", first), ("b", last)):
                path = out_dir / "ends" / f"{sid}_{name}.png"
                cv2.imwrite(str(path), cv2.resize(img, (576, 1024), interpolation=cv2.INTER_AREA))
                ends.append(path)
            seconds = entry["frames"] / timeline["fps"]
            try:
                hosted.clip(ends[0], ends[1], clip_prompt(sb, shots[sid]), raw, seconds, seed + index,
                            negative=sb.get("negative", ""))
            except hosted.QuotaError as exc:
                stopped = str(exc)
                log("  the free GPU allowance on Hugging Face is used up for today; the remaining shots use camera moves. "
                    "Finished clips are kept: run the same command once the allowance resets (24 hours after it was "
                    "first used) to animate the rest.")
                result[sid] = None
                continue
            except RuntimeError as exc:
                log(f"  clip {sid} failed, using the camera instead: {str(exc)[:160]}")
                result[sid] = None
                continue
            if seconds > hosted.CLIP_SECONDS[1]:
                log(f"  {sid} is {seconds:.1f}s; the model makes {hosted.CLIP_SECONDS[1]}s at most, so the clip is slowed to fit")
        upscale_clip(raw, hd, out_size)
        result[sid] = hd
        log(f"  clip {index + 1}/{len(timeline['shots'])} {sid}")
    return result


def kaggle_clips(sb: dict, timeline: dict, images: dict[str, Path], build: Path, log=print, seed: int = 0,
                 animate: str = "all") -> dict[str, Path | None]:
    """Clips from the 4-step distilled Wan 2.2 on Kaggle's free T4s (see gpu_wan.py), upscaled there.
    Returns {shot id: clip, or None to use the camera}."""
    from . import kaggle

    out_dir = build / "clips"
    (out_dir / "ends").mkdir(parents=True, exist_ok=True)
    shots = _shot_index(sb)
    jobs, ends = [], {}
    for index, entry in enumerate(timeline["shots"]):
        sid = entry["id"]
        if not wants_clip(shots[sid], animate) or (out_dir / f"{sid}_hd.mp4").exists():
            continue
        first, last, _ = _endpoints(sb, timeline, images, index)
        for name, img in (("a", first), ("b", last)):
            path = out_dir / "ends" / f"{sid}_{name}.jpg"
            cv2.imwrite(str(path), cv2.resize(img, (480, 852), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 95])
            ends[f"ends/{path.name}"] = path
        jobs.append({"id": sid, "a": f"ends/{sid}_a.jpg", "b": f"ends/{sid}_b.jpg", "prompt": clip_prompt(sb, shots[sid]),
                     "seconds": entry["frames"] / timeline["fps"], "seed": seed + index})
    if jobs:
        log(f"motion: {len(jobs)} clips to make on Kaggle")
        try:
            kaggle.clips(jobs, ends, (timeline["width"], timeline["height"]), build, log=log)
        except RuntimeError as exc:
            log(f"  {exc}\n  shots without a clip use camera moves; run the same command again to retry them")
    result = {}
    for entry in timeline["shots"]:
        hd = out_dir / f"{entry['id']}_hd.mp4"
        result[entry["id"]] = hd if hd.exists() and wants_clip(shots[entry["id"]], animate) else None
    return result


# ---------------------------------------------------------------- Wan on a GPU

def _wan_size(pipe, image_w: int, image_h: int, max_area: int) -> tuple[int, int]:
    mod = pipe.vae_scale_factor_spatial * pipe.transformer.config.patch_size[1]
    aspect = image_h / image_w
    height = round(math.sqrt(max_area * aspect)) // mod * mod
    width = round(math.sqrt(max_area / aspect)) // mod * mod
    return width, height


def wan_clips(sb: dict, timeline: dict, images: dict[str, Path], build: Path, log=print, seed: int = 0,
              model: str = "Wan-AI/Wan2.1-FLF2V-14B-720P-diffusers", max_area: int = 480 * 832, steps: int = 30) -> dict[str, Path]:
    """Generate one clip per shot from its start and end framing. Returns {shot id: clip path}."""
    from .storyboard import all_shots

    out_dir = build / "clips"
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = {s["id"]: s for s in all_shots(sb)}
    todo = [s for s in timeline["shots"] if not (out_dir / f"{s['id']}.mp4").exists()]
    if todo:
        import torch
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
        from diffusers.utils import export_to_video
        from PIL import Image
        from transformers import CLIPVisionModel

        log(f"motion: generating {len(todo)} clips with {model}")
        image_encoder = CLIPVisionModel.from_pretrained(model, subfolder="image_encoder", torch_dtype=torch.float32)
        vae = AutoencoderKLWan.from_pretrained(model, subfolder="vae", torch_dtype=torch.float32)
        pipe = WanImageToVideoPipeline.from_pretrained(model, vae=vae, image_encoder=image_encoder, torch_dtype=torch.bfloat16)
        pipe.enable_model_cpu_offload()
        out_size = (timeline["width"], timeline["height"])
        width, height = _wan_size(pipe, *out_size, max_area)
        order = [s["id"] for s in timeline["shots"]]

        def pil(bgr):
            return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).resize((width, height), Image.LANCZOS)

        for count, entry in enumerate(todo, 1):
            shot = shots[entry["id"]]
            position = order.index(entry["id"])
            first, last, _ = _endpoints(sb, timeline, images, position)
            first, last = pil(first), pil(last)
            seconds = entry["frames"] / timeline["fps"]
            frames16 = math.ceil(seconds * 16)
            num_frames = min(81, max(17, 4 * math.ceil((frames16 - 1) / 4) + 1))
            if frames16 > 81:
                log(f"  {entry['id']} is {seconds:.1f}s; the model makes 5s at most, so the clip is slowed to fit")
            prompt = clip_prompt(sb, shot)
            frames = pipe(image=first, last_image=last, prompt=prompt,
                          negative_prompt=sb.get("negative") or "blurry, distorted, warped faces, extra fingers, text, watermark, frozen frame",
                          height=height, width=width, num_frames=num_frames, num_inference_steps=steps, guidance_scale=5.5,
                          generator=torch.Generator(device="cpu").manual_seed(seed + position)).frames[0]
            export_to_video(frames, str(out_dir / f"{entry['id']}.mp4"), fps=16)
            log(f"  clip {count}/{len(todo)} {entry['id']} ({num_frames} frames)")
    return {s["id"]: out_dir / f"{s['id']}.mp4" for s in timeline["shots"]}
