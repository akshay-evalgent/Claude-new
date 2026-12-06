"""Generate photoreal keyframes locally with an open-source model (RealVisXL V5 Lightning, an SDXL fine-tune,
OpenRAIL++ licence). CPU only: about a minute per 768x1344 frame on a 4-core machine with bfloat16 (AMX).

  python gen/make_stills.py                 # every still shot, takes 1..3
  python gen/make_stills.py --only paw_mud --takes 4 --seed0 100
  python gen/make_stills.py --only aged,die --ref public/stills/sleep_face.jpg --ref-scale 0.55
      # keep a face: IP-Adapter Plus Face (h94/IP-Adapter, Apache-2.0) conditions every take on the reference image
Takes land in build/gen/<shot>_<seed>.jpg; copy the one you like to public/stills/<shot>.jpg.
"""
import argparse, json, os, time
import torch
from diffusers import StableDiffusionXLPipeline, EulerDiscreteScheduler

ap = argparse.ArgumentParser()
ap.add_argument("--only", default="")
ap.add_argument("--takes", type=int, default=3)
ap.add_argument("--seed0", type=int, default=1)
ap.add_argument("--steps", type=int, default=6)
ap.add_argument("--cfg", type=float, default=1.6)
ap.add_argument("--prompt", default="", help="override the image prompt for --only")
ap.add_argument("--skip", default="", help="shots to leave out")
ap.add_argument("--ref", default="", help="reference image whose face every take keeps")
ap.add_argument("--ref-scale", type=float, default=0.55)
a = ap.parse_args()

data = json.load(open("src/shots.json"))
shots = [s for s in data["shots"] if s.get("image") and (not a.only or s["id"] in a.only.split(",")) and s["id"] not in a.skip.split(",")]
os.makedirs("build/gen", exist_ok=True)
torch.set_num_threads(os.cpu_count())
pipe = StableDiffusionXLPipeline.from_pretrained(data["model"], variant="fp16", torch_dtype=torch.bfloat16, use_safetensors=True)
pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
pipe.unet.to(memory_format=torch.channels_last); pipe.vae.to(memory_format=torch.channels_last)
pipe.set_progress_bar_config(disable=True)
extra = {}
if a.ref:
    from PIL import Image
    pipe.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",
                         image_encoder_folder="models/image_encoder", torch_dtype=torch.bfloat16)
    pipe.set_ip_adapter_scale(a.ref_scale)
    extra["ip_adapter_image"] = Image.open(a.ref).convert("RGB")
for take in range(a.takes):                       # take 1 of everything first, so there is always a full set
    for s in shots:
        seed = a.seed0 + take
        out = f"build/gen/{s['id']}_{seed}{'r' if a.ref else ''}.jpg"
        if os.path.exists(out): continue
        t0 = time.time()
        prompt = (a.prompt or s["image"]) + ", " + s["style"]
        img = pipe(prompt, negative_prompt=data["negative"] + s.get("neg", ""), num_inference_steps=a.steps, guidance_scale=a.cfg,
                   width=768, height=1344, **extra, generator=torch.Generator().manual_seed(seed * 7919 + len(s["id"]))).images[0]
        img.save(out, quality=93)
        print(f"{out}  {time.time() - t0:.0f}s", flush=True)
