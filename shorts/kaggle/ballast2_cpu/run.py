# CPU-only Kaggle fallback: Cycles at 720p renders frames [A, B) of ballast2 -> frames.tar (no GPU quota needed).
# push.sh writes one copy per frame range with A/B filled in.
A, B = 0, 0
RES, SAMPLES = 720, 16
import subprocess, os, glob, time, tarfile
def sh(c):
    print("$", c, flush=True); r = subprocess.run(c, shell=True, capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-3000:], flush=True); return r
W = "/kaggle/working"; T = "/tmp/work"; os.makedirs(T, exist_ok=True); os.chdir(T)
sh("nproc; free -g | head -2")
sh("wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz")
sh("apt-get install -y -qq libxi6 libxkbcommon0 libxkbcommon-x11-0 libsm6 libxrender1 libxxf86vm1 libxfixes3 libgl1 libegl1 >/dev/null 2>&1; echo apt done")
B_ = f"{T}/blender-4.2.3-linux-x64/blender"
src = glob.glob("/kaggle/input/**/src.tgz", recursive=True)
os.makedirs(f"{T}/shorts", exist_ok=True); tarfile.open(src[0]).extractall(f"{T}/shorts")
os.chdir(f"{T}/shorts")
sh("python3 toonkit/fetch_assets.py assets/ph 2>&1 | tail -2")
t0 = time.time()
p = subprocess.Popen(f"{B_} -b -P ballast2/scene.py -- --engine cycles --res {RES} --samples {SAMPLES} --frames {A} {B} --out {T}/frames > {T}/r.log 2>&1", shell=True)
while p.poll() is None:
    time.sleep(60); print("frames", len(glob.glob(f"{T}/frames/f_*.jpg")), "/", B - A, f"{time.time()-t0:.0f}s", flush=True)
sh(f"grep -E 'rror|Traceback' {T}/r.log | tail -5; tail -c 300 {T}/r.log")
with tarfile.open(f"{W}/frames.tar", "w") as tf:
    for f in sorted(glob.glob(f"{T}/frames/f_*.jpg")): tf.add(f, arcname=os.path.basename(f))
sh(f"ls -la {W}"); print("total", time.time() - t0)
