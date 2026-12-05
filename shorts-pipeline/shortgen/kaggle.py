"""Free GPUs on Kaggle: run the GPU stages in a private Kaggle notebook and bring the results back.

Kaggle gives a verified account about 30 GPU hours a week on two 16 GB T4 cards. This module packs the
shortgen package and a stage's inputs into one script, pushes it as a private notebook with the Kaggle
command-line tool, waits for it to finish, and downloads what it made into the build folder.

By default each GPU notebook downloads its models from the Hugging Face hub (about a minute inside Kaggle).
With SHORTGEN_KAGGLE_OFFLINE=1 the models are instead downloaded once by CPU notebooks (shortgen-klein,
shortgen-wan-high, shortgen-wan-low, shortgen-wan-text) and the GPU notebooks run offline, reading their
saved output. Note: a GPU notebook with that output attached was seen to wait in Kaggle's queue for hours.

Setup, once:
  1. A Kaggle account with a verified phone number (needed for GPUs and internet in notebooks).
  2. An API token from kaggle.com > Settings > API, in KAGGLE_API_TOKEN, or kaggle.json in ~/.kaggle
     (or ~/.config/kaggle).
  3. pip install kaggle
"""
from __future__ import annotations

import base64
import io
import functools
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
SLOT_RETRY_SECONDS = 600
STUCK_SECONDS = 900  # a GPU notebook normally starts within a minute; one queued this long is often never picked up
# Kaggle refuses a notebook script much over 1 MB, and the job files travel inside it
MAX_PAYLOAD = 950_000
GPU_SLOTS = 2  # batch GPU notebooks an account may have queued or running at once

BOOT = r'''
import base64, glob, io, os, subprocess, sys, tarfile
JOB = "/kaggle/working/job"
os.makedirs(JOB, exist_ok=True)
tarfile.open(fileobj=io.BytesIO(base64.b64decode(PAYLOAD)), mode="r:gz").extractall(JOB)
# model weights and wheels saved by the download notebooks, mounted read-only somewhere under /kaggle/input
found = {"shortgen-models": [], "shortgen-wheels": []}
for root, dirs, _ in os.walk("/kaggle/input"):
    for name in [d for d in dirs if d in found]:
        found[name].append(os.path.join(root, name))
        dirs.remove(name)
    if root.count(os.sep) > 6:
        dirs[:] = []
os.environ["SHORTGEN_MODELS"] = os.pathsep.join(found["shortgen-models"])
if found["shortgen-wheels"]:
    os.environ["HF_HUB_OFFLINE"] = "1"
    wheels = " ".join(sorted(glob.glob(os.path.join(found["shortgen-wheels"][0], "*.whl"))))
    subprocess.run(f"pip install -q --no-index --no-deps {wheels} 2>&1 | tail -3", shell=True)
else:
    subprocess.run(f"pip install -q -U --report /tmp/shortgen-pip-1.json {PACKAGES} 2>&1 | tail -3", shell=True)
    if subprocess.run([sys.executable, "-c", "import diffusers; diffusers.Flux2KleinPipeline; diffusers.WanImageToVideoPipeline"]).returncode:
        subprocess.run("pip install -q --report /tmp/shortgen-pip-2.json git+https://github.com/huggingface/diffusers.git 2>&1 | tail -3", shell=True)
print("models:", os.environ["SHORTGEN_MODELS"] or "none saved", "| wheels:", found["shortgen-wheels"] or "online", flush=True)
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


def _kaggle(*args: str, check: bool = True, stderr: bool = False) -> str:
    proc = subprocess.run(_cli() + list(args), capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args[:2])} failed: {(proc.stderr or proc.stdout).strip()[:400]}")
    return proc.stdout + (proc.stderr if stderr else "")


@functools.lru_cache(maxsize=None)
def username(tries: int = 5) -> str:
    if os.environ.get("KAGGLE_USERNAME"):
        return os.environ["KAGGLE_USERNAME"]
    for attempt in range(tries):
        said = _kaggle("config", "view", check=False, stderr=True)
        match = re.search(r"username:\s*(\S+)", said)
        if match and match.group(1) != "None":
            return match.group(1)
        if "Too Many Requests" not in said and "rate limited" not in said:
            break
        time.sleep(20 * (attempt + 1))  # rate limited: the account is there, the API is busy
    raise RuntimeError("no Kaggle account found: set KAGGLE_API_TOKEN (kaggle.com > Settings > API) and KAGGLE_USERNAME")


def _package_root() -> Path:
    return Path(__file__).resolve().parent


def _payload(files: dict[str, Path]) -> str:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(_package_root(), arcname="shortgen", filter=lambda t: None if "__pycache__" in t.name else t)
        for name, path in files.items():
            tar.add(path, arcname=name)
    return base64.b64encode(buf.getvalue()).decode()


def _push(job: str, files: dict[str, Path], command: str, gpu: bool, internet: bool, sources: list[str], log) -> str:
    kernel = f"{username()}/shortgen-{job}"
    payload = _payload(files)
    if len(payload) > MAX_PAYLOAD:
        raise RuntimeError(f"the files for {kernel} come to {len(payload) / 1e6:.1f} MB; Kaggle takes about 1 MB per notebook")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        script = BOOT.replace("{PACKAGES}", PACKAGES).replace("COMMAND", repr(command)).replace("PAYLOAD", repr(payload))
        (folder / "run.py").write_text(script)
        meta = {"id": kernel, "title": f"shortgen-{job}", "code_file": "run.py", "language": "python",
                "kernel_type": "script", "is_private": True, "enable_gpu": gpu, "enable_tpu": False,
                "enable_internet": internet, "dataset_sources": [], "competition_sources": [], "model_sources": [],
                "kernel_sources": [f"{username()}/shortgen-{name}" for name in sources]}
        if gpu:
            meta["machine_shape"] = "Gpu"
        (folder / "kernel-metadata.json").write_text(json.dumps(meta))
        log(f"  kaggle: sending {len(payload) / 1e6:.1f} MB to the private {'GPU' if gpu else 'CPU'} notebook {kernel}"
            f"{'' if internet else ' (offline)'}")
        said = _kaggle("kernels", "push", "-p", str(folder), stderr=True)
    if "session count" in said:
        raise SlotsFull(said.strip()[-200:])
    if "error" in said.lower() and "successfully pushed" not in said:
        raise RuntimeError(f"kaggle kernels push failed: {said.strip()[-400:]}")
    return kernel


class SlotsFull(RuntimeError):
    """The account already has as many GPU notebooks queued or running as Kaggle allows."""


def _state(kernel: str, tries: int = 5) -> str:
    """The latest run's state, e.g. QUEUED, RUNNING, COMPLETE; NONE if the notebook does not exist."""
    for attempt in range(tries):
        text = _kaggle("kernels", "status", kernel, check=False, stderr=True)
        found = re.search(r'status "([^"]+)"', text)
        if found:
            return found.group(1).split(".")[-1].upper()
        if "denied" in text or "404" in text:
            return "NONE"
        time.sleep(min(POLL_SECONDS, 20) * (attempt + 1))  # rate limited or a network hiccup
    return "UNKNOWN"


DONE = ("COMPLETE", "ERROR", "CANCELACKNOWLEDGED", "CANCELLED")


def _wait(kernels: list[str], log) -> dict[str, str]:
    started = time.time()
    states = {k: "" for k in kernels}
    while any(s not in DONE for s in states.values()):
        time.sleep(POLL_SECONDS)
        for kernel, old in states.items():
            if old in DONE:
                continue
            new = _state(kernel)
            if new != old:
                log(f"  kaggle: {kernel.split('/')[-1]} {new.lower()} ({(time.time() - started) / 60:.0f} min)")
                states[kernel] = new
    return states


def _logs(kernel: str, tries: int = 5) -> str:
    raw = ""
    for attempt in range(tries):
        raw = _kaggle("kernels", "logs", kernel, check=False, stderr=True)
        try:
            return "".join(item.get("data", "") for item in json.loads(raw))
        except (json.JSONDecodeError, TypeError, AttributeError):
            if "Too Many Requests" not in raw and "rate limit" not in raw:
                return raw
            time.sleep(min(POLL_SECONDS, 20) * (attempt + 1))
    return raw


def run(job: str, files: dict[str, Path], command: str, out_dir: Path, log=print, gpu: bool = True,
        internet: bool = False, sources: list[str] = ()) -> Path:
    """Run `command` in a private notebook, in a folder holding the shortgen package and `files`
    ({path in the job folder: local file}); whatever it writes under `out/` is copied into out_dir.
    `sources` names download notebooks (see prepare) whose saved models the notebook reads."""
    started = time.time()
    kernel = f"{username()}/shortgen-{job}"
    if _state(kernel) in ("QUEUED", "RUNNING"):
        # pushed by an earlier run that was interrupted: keep its place in Kaggle's queue
        log(f"  kaggle: {kernel} was already started; waiting for it")
    else:
        kernel = _push(job, files, command, gpu, internet, list(sources), log)
    state = _wait([kernel], log)[kernel]
    problem = _collect(kernel, state, out_dir)
    if problem:
        raise RuntimeError(problem)
    log(f"  kaggle: done in {(time.time() - started) / 60:.0f} min")
    return out_dir


def _collect(kernel: str, state: str, out_dir: Path) -> str:
    """Copy a finished notebook's out/ into out_dir; return a description of what went wrong, or ""."""
    with tempfile.TemporaryDirectory() as tmp:
        _kaggle("kernels", "output", kernel, "-p", tmp, check=False)
        logs = list(Path(tmp).glob("*.log"))
        tail = _log_tail(logs[0]) if logs else _logs(kernel)
        results = Path(tmp) / "out"
        if results.exists():
            out_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(results, out_dir, dirs_exist_ok=True)
    if state != "COMPLETE" or "SHORTGEN EXIT 0" not in tail:
        return (f"the Kaggle notebook {kernel} did not finish cleanly ({state.lower()}); anything it made "
                f"was kept. The end of its log:\n{tail[-1500:]}")
    return ""


def prepare(names: list[str], log=print, quant: str = "Q5_K_M") -> None:
    """Make sure the download notebooks `names` (keys of models.bundles) have run: CPU notebooks with internet
    that save model weights, and with the first one the wheels, as their output. They start at once and
    are reused by every later run."""
    todo = []
    for name in names:
        kernel = f"{username()}/shortgen-{name}"
        state = _state(kernel)
        if state == "COMPLETE" and "SHORTGEN EXIT 0" in _logs(kernel):
            continue
        if state in ("QUEUED", "RUNNING"):  # started earlier: wait for it
            todo.append(kernel)
            continue
        command = f"python -m shortgen.models fetch {name} /kaggle/working/shortgen-models {quant}"
        if name == names[0]:
            command += " && python -m shortgen.models wheels /kaggle/working/shortgen-wheels"
        todo.append(_push(name, {}, command, gpu=False, internet=True, sources=[], log=log))
    if not todo:
        return
    log(f"  kaggle: downloading the models once, in {len(todo)} CPU notebook(s)")
    failed = [k for k, s in _wait(todo, log).items() if s != "COMPLETE" or "SHORTGEN EXIT 0" not in _logs(k)]
    if failed:
        raise RuntimeError(f"the Kaggle download notebook(s) {', '.join(failed)} failed. The end of the log:\n"
                           f"{_logs(failed[0])[-1500:]}")


def _log_tail(path: Path) -> str:
    """Kaggle logs are a JSON list of {stream_name, time, data}; return the text."""
    raw = path.read_text(errors="replace")
    try:
        return "".join(item.get("data", "") for item in json.loads(raw))
    except (json.JSONDecodeError, TypeError, AttributeError):
        return raw


# ---------------------------------------------------------------- the two stages

def _offline() -> bool:
    return os.environ.get("SHORTGEN_KAGGLE_OFFLINE", "") not in ("", "0")


def _sources(names: list[str], log, quant: str = "Q5_K_M") -> dict:
    """run() arguments for the GPU stages: online, or offline with the download notebooks attached."""
    if not _offline():
        return {"internet": True, "sources": []}
    prepare(names, log=log, quant=quant)
    return {"internet": False, "sources": names}


def images(sb_path: Path, build: Path, log=print, seed: int = 0) -> None:
    """Draw every missing picture with FLUX.2 [klein] on Kaggle, keeping what is already in the build."""
    where = _sources(["klein"], log)
    files = {"storyboard.json": sb_path}
    for sub in ("characters", "places", "raw"):
        for path in sorted((build / "images" / sub).glob("*.png")):
            files[f"out/images/{sub}/{path.name}"] = path
    run("images", files, f"python -m shortgen images storyboard.json --images flux2-klein --seed {seed} --build out",
        build, log=log, **where)


def _webp(path: Path, folder: Path, quality: int = 90) -> Path:
    from PIL import Image

    out = folder / (path.stem + ".webp")
    Image.open(path).convert("RGB").save(out, "WEBP", quality=quality, method=6)
    return out


def batches(jobs: list[dict], files: dict[str, Path], fixed: dict[str, Path], limit: int = MAX_PAYLOAD) -> list[list[dict]]:
    """Split clip jobs into groups whose notebook payload (fixed files + their frames) stays under `limit`."""
    def size(group):
        names = {n for job in group for n in (job["a"], job["b"])}
        return len(_payload({**fixed, **{n: files[n] for n in names}}))

    groups, current = [], []
    for job in jobs:
        if current and size(current + [job]) > limit:
            groups.append(current)
            current = []
        current.append(job)
        if size(current) > limit:
            raise RuntimeError(f"the frames of clip {job['id']} alone are over Kaggle's size limit")
    return groups + ([current] if current else [])


def clips(jobs: list[dict], ends: dict[str, Path], size: tuple[int, int], build: Path, log=print, quant: str = "Q5_K_M") -> None:
    """Make clips with distilled Wan 2.2 on Kaggle. `jobs`: [{id, a, b, prompt, seconds, seed}]; a and b name files in `ends`.

    The frames travel inside the notebook script, which Kaggle caps at about 1 MB, so the clips are split over
    several notebooks, run two at a time. Frames go as WebP, and a frame shared by two clips is sent once."""
    import hashlib

    # offline, the wheels and the upscaler weights come with "klein"
    where = _sources(["klein", "wan-high", "wan-low", "wan-text"], log, quant)
    folder = build / "clips" / "kaggle-frames"
    folder.mkdir(parents=True, exist_ok=True)
    files, renamed, seen = {}, {}, {}
    for name, path in ends.items():
        digest = hashlib.sha1(path.read_bytes()).hexdigest()
        if digest not in seen:
            webp = _webp(path, folder)
            seen[digest] = f"ends/{webp.name}"
            files[seen[digest]] = webp
        renamed[name] = seen[digest]
    jobs = [{**job, "a": renamed[job["a"]], "b": renamed[job["b"]]} for job in jobs]
    # an earlier run may have stopped (say the machine restarted) after its notebooks finished: collect those first
    listing = _kaggle("kernels", "list", "--mine", "-s", "shortgen-clips", "--csv", "--page-size", "100", check=False)
    earlier = [ref for ref in (line.split(",")[0] for line in listing.splitlines()[1:])
               if ref.startswith(f"{username()}/shortgen-clips-")]
    missing = {job["id"] for job in jobs}
    for ref in earlier:
        sent = folder / f"job-{ref.rsplit('-', 1)[-1]}.json"
        if sent.exists() and missing & {c["id"] for c in json.loads(sent.read_text()).get("clips", [])}:
            state = _state(ref)
            if state in DONE:
                log(f"  kaggle: collecting {ref.split('/')[-1]} from an earlier run ({state.lower()})")
                _collect(ref, state, build)
    jobs = [job for job in jobs if not (build / "clips" / f"{job['id']}_hd.mp4").exists()]
    if not jobs:
        return
    job_file = folder / "job.json"
    job_file.write_text("{}")
    groups = batches(jobs, files, {"job.json": job_file})
    log(f"  kaggle: {len(jobs)} clips in {len(groups)} notebooks, {GPU_SLOTS} at a time")
    # a notebook is named after the clips it makes, so a rerun finds the one it left behind
    pending = [(hashlib.sha1(",".join(sorted(job["id"] for job in group)).encode()).hexdigest()[:8], group)
               for group in groups]
    active, problems, started, retry_at = {}, [], time.time(), 0.0
    batch_of, queued_since = {}, {}
    # notebooks left by an earlier run whose clips are batched differently now: let running ones finish (their
    # clips are collected), and drop queued ones, which would hold a GPU slot for clips this run sends again
    wanted = {f"{username()}/shortgen-clips-{key}" for key, _ in pending}
    for ref in earlier:
        if ref in wanted:
            continue
        state = _state(ref)
        if state == "RUNNING":
            log(f"  kaggle: {ref} from an earlier run is still running; collecting it too")
            active[ref] = state
        elif state == "QUEUED":
            log(f"  kaggle: {ref} from an earlier run is queued; removing it")
            _kaggle("kernels", "delete", ref, "-y", check=False)
    while pending or active:
        while pending and len(active) < GPU_SLOTS and time.time() >= retry_at:  # (a push refused for want of a slot ends this loop)
            index, group = pending.pop(0)
            job_file = folder / f"job-{index}.json"
            job_file.write_text(json.dumps({"clips": group, "size": list(size), "quant": quant}, indent=1))
            names = {n for job in group for n in (job["a"], job["b"])}
            kernel = f"{username()}/shortgen-clips-{index}"
            if _state(kernel) in ("QUEUED", "RUNNING"):  # left by an interrupted run: keep its place in the queue
                log(f"  kaggle: {kernel} was already started; waiting for it")
            else:
                try:
                    _push(f"clips-{index}", {"job.json": job_file, **{n: files[n] for n in names}},
                          "python -m shortgen.gpu_wan job.json out/clips", True, where["internet"], where["sources"], log)
                except SlotsFull:
                    # another notebook on the account holds a GPU slot: try again when one frees up
                    if not active:
                        log("  kaggle: both GPU slots are taken by other notebooks on the account; waiting")
                    pending.insert(0, (index, group))
                    retry_at = time.time() + SLOT_RETRY_SECONDS  # every refused push counts against the rate limit
                    break
            active[kernel] = ""
            batch_of[kernel] = (index, group)
        time.sleep(POLL_SECONDS)
        for kernel, old in list(active.items()):
            new = _state(kernel)
            if new != old:
                log(f"  kaggle: {kernel.split('/')[-1]} {new.lower()} ({(time.time() - started) / 60:.0f} min)")
                active[kernel] = new
            if new == "QUEUED" and time.time() - queued_since.setdefault(kernel, time.time()) > STUCK_SECONDS:
                # Kaggle sometimes leaves a notebook queued for hours while a fresh copy starts at once
                log(f"  kaggle: {kernel.split('/')[-1]} still queued after {STUCK_SECONDS // 60} min; sending it again")
                _kaggle("kernels", "delete", kernel, "-y", check=False)
                del active[kernel], queued_since[kernel]
                pending.insert(0, batch_of.pop(kernel))
                continue
            if new != "QUEUED":
                queued_since.pop(kernel, None)
            if new in DONE:
                del active[kernel]
                problem = _collect(kernel, new, build)
                if problem:
                    log("  " + problem.splitlines()[0])
                    problems.append(problem)
    if problems:
        raise RuntimeError(f"{len(problems)} of {len(groups)} Kaggle clip notebooks failed; the first:\n{problems[0]}")
    log(f"  kaggle: clips done in {(time.time() - started) / 60:.0f} min")
