"""Turn chosen takes into shot assets for the 3D camera:

  public/stills/<shot>.jpg       1152x2048 frame (SDXL img2img detail pass over the 768x1344 take)
  public/stills/<shot>_aux.png   R = depth (Depth Anything V2, near = white), G = water mask (CLIPSeg), B = sky mask
  src/stills.json                which shots have assets

  python gen/prep_stills.py egg_void=2 push=3 ...     # <shot>=<seed of the take in build/gen>
  python gen/prep_stills.py --aux-only                        # rebuild depth/masks for frames already in public/stills
"""
import json, os, sys
import numpy as np
import torch
from PIL import Image, ImageFilter

W, H = 1152, 2048
args = [a for a in sys.argv[1:] if not a.startswith("--")]
aux_only = "--aux-only" in sys.argv
picks = dict(a.split("=") for a in args)
data = json.load(open("src/shots.json"))
shots = {s["id"]: s for s in data["shots"] if s.get("image")}
os.makedirs("public/stills", exist_ok=True)
torch.set_num_threads(os.cpu_count())

if picks and not aux_only:
    from diffusers import StableDiffusionXLImg2ImgPipeline, EulerDiscreteScheduler
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained(data["model"], variant="fp16", torch_dtype=torch.bfloat16, use_safetensors=True)
    pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
    pipe.unet.to(memory_format=torch.channels_last); pipe.vae.to(memory_format=torch.channels_last)
    pipe.vae.enable_tiling()
    pipe.set_progress_bar_config(disable=True)
    for sid, seed in picks.items():
        s = shots[sid]
        src = Image.open(f"build/gen/{sid}_{seed}.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
        img = pipe(s["image"] + ", " + s["style"], image=src, negative_prompt=data["negative"] + s.get("neg", ""), strength=0.32,
                   num_inference_steps=8, guidance_scale=1.4, generator=torch.Generator().manual_seed(int("".join(ch for ch in seed if ch.isdigit()) or 0))).images[0]
        img.save(f"public/stills/{sid}.jpg", quality=92)
        print("detail pass", sid, flush=True)
    del pipe

from transformers import pipeline, CLIPSegProcessor, CLIPSegForImageSegmentation
depth = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")
proc = CLIPSegProcessor.from_pretrained("CIDAS/clipseg-rd64-refined")
seg = CLIPSegForImageSegmentation.from_pretrained("CIDAS/clipseg-rd64-refined")
todo = list(picks) if picks else [f[:-4] for f in sorted(os.listdir("public/stills")) if f.endswith(".jpg")]
AW, AH = 576, 1024
for sid in todo:
    img = Image.open(f"public/stills/{sid}.jpg").convert("RGB")
    d = np.asarray(depth(img)["depth"].resize((AW, AH), Image.BICUBIC), dtype=np.float32)
    d = (d - d.min()) / max(1e-6, d.max() - d.min())
    dimg = Image.fromarray((d * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))
    with torch.no_grad():
        out = seg(**proc(text=["water", "sky"], images=[img, img], padding=True, return_tensors="pt")).logits
    m = torch.sigmoid(out).numpy()
    chans = [dimg]
    for k in range(2):
        mk = Image.fromarray((np.clip((m[k] - 0.25) / 0.4, 0, 1) * 255).astype(np.uint8)).resize((AW, AH), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
        chans.append(mk)
    Image.merge("RGB", chans).save(f"public/stills/{sid}_aux.png")
    print("aux", sid, flush=True)
have = sorted(f[:-4] for f in os.listdir("public/stills") if f.endswith(".jpg") and os.path.exists(f"public/stills/{f[:-4]}_aux.png"))
json.dump(have, open("src/stills.json", "w"))
print(len(have), "shots have assets")
