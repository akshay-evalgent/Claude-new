"""Bring a photoreal keyframe to life with an open-weights image-to-video model (LTX-Video 2B distilled), on CPU.

  python gen/make_clips.py                       # every shot that has a "motion" prompt in src/shots.json
  python gen/make_clips.py --only muskrat_goes --seed 8
Reads the staged keyframe public/stills/<shot>.jpg, writes build/clips/<shot>/s<seed>/raw_%03d.png
(the model's frames, 24 fps) for gen/prep_clips.py to finish. About 3-5 minutes a clip on 4 cores.
"""

import argparse, json, os, sys, time, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlist import load
import torch
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--only", default="")
ap.add_argument("--frames", type=int, default=25)        # 8k+1, per segment
ap.add_argument("--chain", type=int, default=0)          # segments per shot; 0 = by shot length
ap.add_argument("--w", type=int, default=576)
ap.add_argument("--h", type=int, default=1024)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--src", default="public/stills/{id}.jpg")
ap.add_argument("--force", action="store_true")
ap.add_argument("--timesteps", default="1000,993,987,981,975,909,725,421,0.03")
ap.add_argument("--tag", default="")
a = ap.parse_args()

data, allshots, _ = load()
shots = [s for s in allshots if s.get("motion") and (not a.only or s["id"] in a.only.split(","))]
shots = [s for s in shots if a.force or not glob.glob(f"build/clips/{s['id']}/s{a.seed}{a.tag}/raw_*.png")]
if not shots: raise SystemExit("nothing to do")

from huggingface_hub import snapshot_download, hf_hub_download
from transformers import T5EncoderModel, T5Tokenizer
from diffusers import LTXConditionPipeline, LTXVideoTransformer3DModel, AutoencoderKLLTXVideo, FlowMatchEulerDiscreteScheduler
from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition

REPO = "Lightricks/LTX-Video"
CKPT = "ltxv-2b-0.9.8-distilled.safetensors"
root = snapshot_download(REPO, allow_patterns=["model_index.json", "text_encoder/*", "tokenizer/*", "scheduler/*", CKPT])
ckpt = os.path.join(root, CKPT)
dt = torch.bfloat16
torch.set_num_threads(os.cpu_count())
NEG = "worst quality, inconsistent motion, blurry, jittery, distorted, morphing, extra limbs, text, watermark"

# 1. text: the T5 encoder is the biggest thing here, so use it and let it go before the video model loads
t0 = time.time()
os.makedirs("build/clips", exist_ok=True)
import hashlib
key = lambda s: "build/clips/emb_" + hashlib.md5((s["motion"] + NEG).encode()).hexdigest()[:12] + ".pt"
emb = {s["id"]: torch.load(key(s)) for s in shots if os.path.exists(key(s))}
if len(emb) < len(shots):
    tok = T5Tokenizer.from_pretrained(root, subfolder="tokenizer")
    te = T5EncoderModel.from_pretrained(root, subfolder="text_encoder", torch_dtype=dt, low_cpu_mem_usage=True)
    tmp = LTXConditionPipeline(scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(root, subfolder="scheduler"),
                               vae=None, text_encoder=te, tokenizer=tok, transformer=None)
    with torch.no_grad():
        for s in shots:
            if s["id"] in emb: continue
            emb[s["id"]] = tmp.encode_prompt(s["motion"], NEG, do_classifier_free_guidance=False, device="cpu")
            torch.save(emb[s["id"]], key(s))
    del tmp, te
    import gc; gc.collect()
print(f"text {time.time() - t0:.0f}s", flush=True)

# 2. video
tr = LTXVideoTransformer3DModel.from_single_file(ckpt, torch_dtype=dt)
vae = AutoencoderKLLTXVideo.from_single_file(ckpt, torch_dtype=torch.float32)   # decoded in bfloat16, shadows break into blocks
pipe = LTXConditionPipeline(scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(root, subfolder="scheduler", use_dynamic_shifting=False, shift=1.0),
                            vae=vae, text_encoder=None, tokenizer=None, transformer=tr)
from diffusers.pipelines.ltx.pipeline_ltx import LTXPipeline
print(f"models {time.time() - t0:.0f}s", flush=True)

def segment(img, e, nf, seed, t1):
    pe, pm, ne, nm = e
    def cb(p, i, t, kw):
        print(f"  step {i} {time.time() - t1:.0f}s", flush=True); return kw
    lat = pipe(conditions=[LTXVideoCondition(image=img, frame_index=0)], prompt_embeds=pe, prompt_attention_mask=pm,
               negative_prompt_embeds=ne, negative_prompt_attention_mask=nm,
               width=a.w, height=a.h, num_frames=nf, timesteps=[float(x) for x in a.timesteps.split(',')],
               guidance_scale=1.0, image_cond_noise_scale=0.0,
               generator=torch.Generator().manual_seed(seed), output_type="latent", callback_on_step_end=cb).frames
    with torch.no_grad():
        z = LTXPipeline._denormalize_latents(lat.float(), vae.latents_mean, vae.latents_std, vae.config.scaling_factor)
        z = 0.975 * z + 0.025 * torch.randn(z.shape, generator=torch.Generator().manual_seed(1))
        v = vae.decode(z, torch.tensor([0.05]), return_dict=False)[0]
    v = ((v[0].permute(1, 2, 3, 0).clamp(-1, 1) + 1) * 127.5).round().byte().numpy()
    return [Image.fromarray(f) for f in v]


for s in shots:
    t1 = time.time()
    img = Image.open(a.src.format(id=s["id"])).convert("RGB").resize((a.w, a.h), Image.LANCZOS)
    # Past about a second this model starts breaking dark, flat areas into blocks, so a shot is made of
    # one-second segments, each starting from the last frame of the one before.
    out = []
    for c in range(a.chain or (1 if s["dur"] <= 2.45 else 2)):
        seg = segment(img if not out else out[-1], emb[s["id"]], a.frames, a.seed + len(s["id"]) + 100 * c, t1)
        out += seg if not out else seg[1:]
    d = f"build/clips/{s['id']}/s{a.seed}{a.tag}"
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + "/raw_*.png"): os.remove(f)
    for i, f in enumerate(out): f.save(f"{d}/raw_{i:03d}.png")
    print(f"{d}  {len(out)} frames  {time.time() - t1:.0f}s", flush=True)
