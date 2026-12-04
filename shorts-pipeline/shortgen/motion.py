"""Motion: turns each shot's key frame into moving frames.

Backends
  camera  moves a virtual camera over the still (push, pull, pan, tilt); runs on a CPU
  wan     Wan first-and-last-frame video model (Apache-2.0) on a GPU: the model animates the
          characters between the camera's start and end framing; with `out: chain` the clip
          ends on the next shot's opening frame, so two scenes join in one continuous move
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

BACKENDS = ("camera", "wan")
CAMERA_PHRASE = {
    "static": "the camera holds still", "push_in": "the camera pushes in smoothly", "pull_out": "the camera pulls back smoothly",
    "pan_left": "the camera pans left", "pan_right": "the camera pans right",
    "tilt_up": "the camera tilts up", "tilt_down": "the camera tilts down",
}


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 2.4


def ease_in_out(p: float) -> float:
    return p * p * (3 - 2 * p)


def camera_rect(camera: str, p: float, out_size: tuple[int, int], canvas: tuple[int, int],
                seconds: float, focus=None) -> tuple[float, float, float]:
    """Where the camera looks at progress p (0..1): returns (zoom, centre x, centre y) in canvas pixels.
    zoom 1.0 shows the frame at its native size; larger values show more of the canvas."""
    w, h = out_size
    cw, ch = canvas
    z_max = min(cw / w, ch / h)
    z_near = 1.0 + (z_max - 1.0) * 0.22
    amount = min(1.0, 0.5 + seconds / 4.0)  # short shots travel less, so they do not lurch
    fx, fy = focus if focus else (0.5, 0.5)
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
    return z, cx, cy


def crop(canvas_img: np.ndarray, rect: tuple[float, float, float], out_size: tuple[int, int]) -> np.ndarray:
    z, cx, cy = rect
    w, h = out_size
    m = np.float32([[z, 0, cx - w * z / 2], [0, z, cy - h * z / 2]])
    return cv2.warpAffine(canvas_img, m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


class CameraSource:
    """A still with a moving camera."""
    chained = False

    def __init__(self, image: Path, shot: dict, out_size: tuple[int, int], fps: int):
        img = cv2.imread(str(image), cv2.IMREAD_COLOR)
        if img is None:
            raise RuntimeError(f"could not read the key frame {image}")
        self.img, self.shot, self.out_size = img, shot, out_size
        self.seconds = shot["frames"] / fps

    def rect(self, p: float):
        return camera_rect(self.shot["camera"], p, self.out_size, (self.img.shape[1], self.img.shape[0]),
                           self.seconds, self.shot.get("focus"))

    def frame(self, i: int, n: int) -> np.ndarray:
        return crop(self.img, self.rect(i / max(1, n - 1)), self.out_size)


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

        def framing(entry: dict, p: float):
            source = CameraSource(images[entry["id"]], entry, out_size, timeline["fps"])
            rgb = cv2.cvtColor(source.frame(round(p * (entry["frames"] - 1)), entry["frames"]), cv2.COLOR_BGR2RGB)
            return Image.fromarray(rgb).resize((width, height), Image.LANCZOS)

        for count, entry in enumerate(todo, 1):
            shot = shots[entry["id"]]
            position = order.index(entry["id"])
            chained = entry["out"] == "chain" and position + 1 < len(order)
            first = framing(entry, 0.0)
            last = framing(timeline["shots"][position + 1], 0.0) if chained else framing(entry, 1.0)
            seconds = entry["frames"] / timeline["fps"]
            frames16 = math.ceil(seconds * 16)
            num_frames = min(81, max(17, 4 * math.ceil((frames16 - 1) / 4) + 1))
            if frames16 > 81:
                log(f"  {entry['id']} is {seconds:.1f}s; the model makes 5s at most, so the clip is slowed to fit")
            prompt = f"{(shot.get('motion') or shot['image']).rstrip('.')}. {CAMERA_PHRASE[shot['camera']]}. {sb['style']}"
            frames = pipe(image=first, last_image=last, prompt=prompt,
                          negative_prompt=sb.get("negative") or "blurry, distorted, warped faces, extra fingers, text, watermark, frozen frame",
                          height=height, width=width, num_frames=num_frames, num_inference_steps=steps, guidance_scale=5.5,
                          generator=torch.Generator(device="cpu").manual_seed(seed + position)).frames[0]
            export_to_video(frames, str(out_dir / f"{entry['id']}.mp4"), fps=16)
            log(f"  clip {count}/{len(todo)} {entry['id']} ({num_frames} frames)")
    return {s["id"]: out_dir / f"{s['id']}.mp4" for s in timeline["shots"]}
