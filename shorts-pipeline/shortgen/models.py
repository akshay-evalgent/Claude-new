"""Where the GPU stages get their model weights: the Hugging Face hub, or a copy saved beforehand.

On Kaggle, GPU notebooks that have internet access can sit in a queue for hours while GPU notebooks without it
start at once. So `shortgen.kaggle` first downloads the weights (and the Python wheels) in CPU notebooks, which
start at once, and the GPU notebooks then run offline and read those notebooks' saved output.

A saved copy lives in a folder named `shortgen-models`, one sub-folder per repository (`owner--name`). The
folders to look in are listed in SHORTGEN_MODELS (separated like PATH); a repository can be split over several
of them, and each lookup finds the one holding the file it needs.

  python -m shortgen.models fetch <bundle> <folder>    download one bundle (see BUNDLES) into <folder>
  python -m shortgen.models wheels <folder>            save the wheels pip installed at start-up into <folder>
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

KLEIN = "black-forest-labs/FLUX.2-klein-4B"
WAN = "Wan-AI/Wan2.2-I2V-A14B-Diffusers"
WAN_GGUF = "jayn7/WAN2.2-I2V_A14B-DISTILL-LIGHTX2V-4STEP-GGUF"
WAN_EXPERTS = ("high_noise_260412/wan2.2_i2v_A14b_high_noise_lightx2v_4step_720p_260412-{q}.gguf",
               "low_noise_260412/wan2.2_i2v_A14b_low_noise_lightx2v_4step_720p_260412-{q}.gguf")
UPSCALER = ("xinntao/Real-ESRGAN", "realesr-animevideov3.pth",
            "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth")
DIRNAME = "shortgen-models"
PIP_REPORTS = "/tmp/shortgen-pip-*.json"
KEEP_GPU_OWN = ("torch", "nvidia-", "triton", "cuda-")


def bundles(quant: str = "Q5_K_M") -> dict[str, list[tuple[str, list[str]]]]:
    """What each download notebook saves: [(repository, [file patterns])]. Each stays under Kaggle's 20 GB of output."""
    return {
        "klein": [(KLEIN, ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "transformer/*", "vae/*"])],
        "wan-high": [(WAN_GGUF, [WAN_EXPERTS[0].format(q=quant)]),
                     (WAN, ["model_index.json", "scheduler/*", "tokenizer/*", "vae/*", "transformer/config.json",
                            "transformer_2/config.json"])],
        "wan-low": [(WAN_GGUF, [WAN_EXPERTS[1].format(q=quant)])],
        "wan-text": [(WAN, ["text_encoder/*", "tokenizer/*"])],
    }


def _roots() -> list[Path]:
    return [Path(p) for p in os.environ.get("SHORTGEN_MODELS", "").split(os.pathsep) if p]


def local(repo: str, rel: str = "") -> Path | None:
    """The saved copy of `repo` that holds `rel` (a file or folder inside it), or None."""
    for root in _roots():
        base = root / repo.replace("/", "--")
        if base.is_dir() and (base / rel).exists():
            return base
    return None


def source(repo: str, rel: str = "") -> str:
    """What to give from_pretrained: the saved copy holding `rel`, or the repository id."""
    base = local(repo, rel)
    return str(base) if base else repo


def file(repo: str, filename: str) -> str:
    """A path to one file of `repo`: the saved copy, or a download from the hub."""
    base = local(repo, filename)
    if base:
        return str(base / filename)
    from huggingface_hub import hf_hub_download

    return hf_hub_download(repo, filename)


def upscaler_weights() -> Path | None:
    base = local(UPSCALER[0], UPSCALER[1])
    return base / UPSCALER[1] if base else None


def fetch(bundle: str, folder: Path, quant: str = "Q5_K_M") -> None:
    from huggingface_hub import snapshot_download

    for repo, patterns in bundles(quant)[bundle]:
        target = folder / repo.replace("/", "--")
        snapshot_download(repo, local_dir=target, allow_patterns=patterns)
        print(f"saved {repo} ({sum(f.stat().st_size for f in target.rglob('*') if f.is_file()) / 1e9:.1f} GB)", flush=True)
    if bundle == "klein":
        target = folder / UPSCALER[0].replace("/", "--")
        target.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(UPSCALER[2], timeout=300) as resp:
            (target / UPSCALER[1]).write_bytes(resp.read())
    # snapshot_download keeps bookkeeping in .cache folders; it is not needed offline
    subprocess.run(["rm", "-rf", *map(str, folder.glob("*/.cache"))])


def wheels(folder: Path) -> None:
    """Save every package pip installed at start-up (from the --report files the Kaggle bootstrap writes) as a
    wheel, so an offline notebook can install the same set with `pip install --no-index --no-deps`."""
    import glob

    chosen = {}
    for report in sorted(glob.glob(PIP_REPORTS)):  # later reports (the diffusers-from-git fallback) win
        for item in json.loads(Path(report).read_text()).get("install", []):
            name = item["metadata"]["name"].lower()
            # never carry the CPU machine's torch or CUDA libraries over to the GPU machine
            if not name.startswith(KEEP_GPU_OWN):
                chosen[name] = item["download_info"]
    folder.mkdir(parents=True, exist_ok=True)
    for name, info in chosen.items():
        url = info["url"]
        if url.endswith(".whl"):
            with urllib.request.urlopen(url, timeout=300) as resp:
                (folder / url.rsplit("/", 1)[1].split("#")[0]).write_bytes(resp.read())
        else:
            vcs = info.get("vcs_info")
            spec = f"git+{url}@{vcs['commit_id']}" if vcs else url
            subprocess.run([sys.executable, "-m", "pip", "wheel", "-q", "--no-deps", "-w", str(folder), spec], check=True)
    print(f"saved {len(list(folder.glob('*.whl')))} wheels: {', '.join(sorted(chosen))}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2], Path(sys.argv[3]), *(sys.argv[4:5]))
    elif sys.argv[1] == "wheels":
        wheels(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
