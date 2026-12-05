"""Free GPUs on Kaggle: run the GPU stages in a private Kaggle notebook and bring the results back.

Kaggle gives a verified account about 30 GPU hours a week on two 16 GB T4 cards. This module packs the
shortgen package and a stage's inputs into one script, pushes it as a private notebook with the Kaggle
command-line tool, waits for it to finish, and downloads what it made into the build folder.

Setup, once:
  1. A Kaggle account with a verified phone number (needed for GPUs and internet in notebooks).
  2. An API token from kaggle.com > Settings > API, in KAGGLE_API_TOKEN, or kaggle.json in ~/.kaggle
     (or ~/.config/kaggle).
  3. pip install kaggle
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

PACKAGES = "diffusers transformers accelerate gguf ftfy imageio-ffmpeg"
POLL_SECONDS = 60

BOOT = r'''
import base64, io, os, subprocess, sys, tarfile
JOB = "/kaggle/working/job"
os.makedirs(JOB, exist_ok=True)
tarfile.open(fileobj=io.BytesIO(base64.b64decode(PAYLOAD)), mode="r:gz").extractall(JOB)
subprocess.run(f"pip install -q -U {PACKAGES} 2>&1 | tail -3", shell=True)
if subprocess.run([sys.executable, "-c", "import diffusers; diffusers.Flux2KleinPipeline; diffusers.WanImageToVideoPipeline"]).returncode:
    subprocess.run("pip install -q git+https://github.com/huggingface/diffusers.git 2>&1 | tail -3", shell=True)
code = subprocess.run(COMMAND, shell=True, cwd=JOB).returncode
# keep only the results, so the download is small
subprocess.run("cp -r out /kaggle/working/ 2>/dev/null", shell=True, cwd=JOB)
subprocess.run(f"rm -rf {JOB}", shell=True)
print("SHORTGEN EXIT", code, flush=True)
sys.exit(code)
'''


def _cli() -> list[str]:
    beside = Path(sys.executable).with_name("kaggle")
    if beside.exists():
        return [str(beside)]
    if shutil.which("kaggle"):
        return ["kaggle"]
    raise RuntimeError("the Kaggle backends need the Kaggle command-line tool: pip install kaggle")


def _kaggle(*args: str, check: bool = True) -> str:
    proc = subprocess.run(_cli() + list(args), capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args[:2])} failed: {(proc.stderr or proc.stdout).strip()[:400]}")
    return proc.stdout


def username() -> str:
    if os.environ.get("KAGGLE_USERNAME"):
        return os.environ["KAGGLE_USERNAME"]
    match = re.search(r"username:\s*(\S+)", _kaggle("config", "view", check=False))
    if not match or match.group(1) == "None":
        raise RuntimeError("no Kaggle account found: set KAGGLE_API_TOKEN (kaggle.com > Settings > API) and KAGGLE_USERNAME")
    return match.group(1)


def _package_root() -> Path:
    return Path(__file__).resolve().parent


def run(job: str, files: dict[str, Path], command: str, out_dir: Path, log=print) -> Path:
    """Run `command` on a Kaggle GPU in a folder holding the shortgen package and `files`
    ({path in the job folder: local file}); whatever it writes under `out/` is copied into out_dir."""
    kernel = f"{username()}/shortgen-{job}"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(_package_root(), arcname="shortgen", filter=lambda t: None if "__pycache__" in t.name else t)
        for name, path in files.items():
            tar.add(path, arcname=name)
    payload = base64.b64encode(buf.getvalue()).decode()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        script = BOOT.replace("{PACKAGES}", PACKAGES).replace("COMMAND", repr(command)).replace("PAYLOAD", repr(payload))
        (folder / "run.py").write_text(script)
        (folder / "kernel-metadata.json").write_text(json.dumps({
            "id": kernel, "title": f"shortgen-{job}", "code_file": "run.py", "language": "python",
            "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_tpu": False,
            "enable_internet": True, "dataset_sources": [], "kernel_sources": [], "competition_sources": [],
            "model_sources": [], "machine_shape": "Gpu"}))
        log(f"  kaggle: sending {len(payload) / 1e6:.1f} MB to the private notebook {kernel}")
        _kaggle("kernels", "push", "-p", str(folder))
    started = time.time()
    state = ""
    while True:
        time.sleep(POLL_SECONDS)
        status = _kaggle("kernels", "status", kernel, check=False)
        new = (re.search(r'status "([^"]+)"', status) or re.search(r"(\w+)\s*$", status.strip()) or [None, status])[1]
        new = str(new).split(".")[-1].upper()
        if new != state:
            log(f"  kaggle: {new.lower()} ({(time.time() - started) / 60:.0f} min)")
            state = new
        if new in ("COMPLETE", "ERROR", "CANCELACKNOWLEDGED", "CANCELLED"):
            break
    with tempfile.TemporaryDirectory() as tmp:
        _kaggle("kernels", "output", kernel, "-p", tmp, check=False)
        logs = list(Path(tmp).glob("*.log"))
        tail = _log_tail(logs[0]) if logs else ""
        results = Path(tmp) / "out"
        if results.exists():
            out_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(results, out_dir, dirs_exist_ok=True)
        if state != "COMPLETE" or "SHORTGEN EXIT 0" not in tail:
            raise RuntimeError(f"the Kaggle notebook {kernel} did not finish cleanly ({state.lower()}); anything it made "
                               f"was kept. The end of its log:\n{tail[-1500:]}")
    log(f"  kaggle: done in {(time.time() - started) / 60:.0f} min")
    return out_dir


def _log_tail(path: Path) -> str:
    """Kaggle logs are a JSON list of {stream_name, time, data}; return the text."""
    raw = path.read_text(errors="replace")
    try:
        return "".join(item.get("data", "") for item in json.loads(raw))
    except (json.JSONDecodeError, TypeError, AttributeError):
        return raw


# ---------------------------------------------------------------- the two stages

def images(sb_path: Path, build: Path, log=print, seed: int = 0) -> None:
    """Draw every missing picture with FLUX.2 [klein] on Kaggle, keeping what is already in the build."""
    files = {"storyboard.json": sb_path}
    for sub in ("characters", "places", "raw"):
        for path in sorted((build / "images" / sub).glob("*.png")):
            files[f"out/images/{sub}/{path.name}"] = path
    run("images", files, f"python -m shortgen images storyboard.json --images flux2-klein --seed {seed} --build out",
        build, log=log)


def clips(jobs: list[dict], ends: dict[str, Path], size: tuple[int, int], build: Path, log=print, quant: str = "Q5_K_M") -> None:
    """Make clips with distilled Wan 2.2 on Kaggle. `jobs`: [{id, a, b, prompt, seconds, seed}]; a and b name files in `ends`."""
    job_file = build / "clips" / "kaggle-job.json"
    job_file.write_text(json.dumps({"clips": jobs, "size": list(size), "quant": quant}, indent=1))
    files = {"job.json": job_file, **{name: path for name, path in ends.items()}}
    run("clips", files, "python -m shortgen.gpu_wan job.json out/clips", build, log=log)
