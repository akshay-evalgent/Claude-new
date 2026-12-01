# Render the ballast2 short with Blender EEVEE on a Kaggle GPU.
# MODE "stills": one frame per shot. MODE "full": every frame -> frames.mp4 (near-lossless) for local compositing.
MODE = "full"
SAMPLES = 64
import subprocess, os, glob, time, shutil, tarfile
def sh(c):
    print("$", c, flush=True); r = subprocess.run(c, shell=True, capture_output=True, text=True)
    print(r.stdout[-4000:], r.stderr[-4000:], flush=True); return r
W = "/kaggle/working"; T = "/tmp/work"; os.makedirs(T, exist_ok=True); os.chdir(T)
# ---- blender + NVIDIA EGL (so EEVEE runs on the GPU in background mode)
sh("wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz")
sh("apt-get install -y -qq libxi6 libxkbcommon0 libxkbcommon-x11-0 libsm6 libxrender1 libxxf86vm1 libxfixes3 libgl1 libegl1 >/dev/null 2>&1; echo apt done")
ver = subprocess.run("nvidia-smi --query-gpu=driver_version --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.split()[0]
for url in (f"https://us.download.nvidia.com/tesla/{ver}/NVIDIA-Linux-x86_64-{ver}.run", f"https://us.download.nvidia.com/XFree86/Linux-x86_64/{ver}/NVIDIA-Linux-x86_64-{ver}.run"):
    if sh(f"wget -q -O nv.run {url} && echo got").stdout.strip() == "got": break
sh(f"sh nv.run --extract-only --target nvx >/dev/null && cd nvx && cp libEGL_nvidia.so.{ver} libnvidia-eglcore.so.{ver} libnvidia-glsi.so.{ver} libnvidia-glcore.so.{ver} libGLX_nvidia.so.{ver} libnvidia-gpucomp.so.{ver} libnvidia-tls.so.{ver} /usr/lib/x86_64-linux-gnu/")
sh(f"cd /usr/lib/x86_64-linux-gnu && ln -sf libEGL_nvidia.so.{ver} libEGL_nvidia.so.0 && ln -sf libGLX_nvidia.so.{ver} libGLX_nvidia.so.0 && mkdir -p /usr/share/glvnd/egl_vendor.d && cp {T}/nvx/10_nvidia.json /usr/share/glvnd/egl_vendor.d/ && ldconfig")
B = f"{T}/blender-4.2.3-linux-x64/blender"
# ---- project source (dataset) + CC0 assets
src = glob.glob("/kaggle/input/**/src.tgz", recursive=True)
print("src", src, glob.glob("/kaggle/input/**", recursive=True)[:30])
os.makedirs(f"{T}/shorts", exist_ok=True)
if src: tarfile.open(src[0]).extractall(f"{T}/shorts")
else: sh(f"cp -r /kaggle/input/shorts-ballast2-src/* {T}/shorts/")
os.chdir(f"{T}/shorts")
sh("python3 toonkit/fetch_assets.py assets/ph 2>&1 | tail -3")
args = f"--engine eevee --res 1080 --samples {SAMPLES} --out {T}/frames"
if MODE == "stills":
    r = sh(f"{B} -b -P ballast2/scene.py -- {args} --stills 2>&1 | grep -vE '^Fra:|Sample|Updating|Compil' | tail -60")
    shutil.copytree(f"{T}/frames_stills", f"{W}/stills", dirs_exist_ok=True) if os.path.isdir(f"{T}/frames_stills") else None
else:
    t0 = time.time()
    import math, json
    n = int(math.ceil(json.load(open("ballast/timings.json"))["duration"] * 24)) + 1
    half = n // 2
    p1 = subprocess.Popen(f"{B} -b -P ballast2/scene.py -- {args} --frames 0 {n} > {T}/r1.log 2>&1", shell=True)
    k = 0
    while p1.poll() is None:
        time.sleep(30); k += 1
        mem = subprocess.run("free -m | awk '/Mem/{print $3\"/\"$2\"MB\"}'; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader | head -1", shell=True, capture_output=True, text=True).stdout.split("\n")
        print("frames", len(glob.glob(f"{T}/frames/f_*.jpg")), "/", n, f"{time.time()-t0:.0f}s", "ram", mem[0], "gpu", mem[1] if len(mem) > 1 else "", flush=True)
        if k % 10 == 1: print(subprocess.run(f"tail -c 400 {T}/r1.log", shell=True, capture_output=True, text=True).stdout, flush=True)
    print("blender exit", p1.returncode, flush=True)
    sh(f"grep -E 'FRAME|rror|Traceback' {T}/r1.log | tail -5; true")
    sh(f"ffmpeg -v error -y -framerate 24 -start_number 0 -i {T}/frames/f_%05d.jpg -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p {W}/frames.mp4 && ls -la {W}")
    print("total", time.time() - t0)
sh(f"cp {T}/*.log {W}/ 2>/dev/null; ls {W}")
