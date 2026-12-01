# Feasibility test: Blender 4.2 on a Kaggle GPU. EEVEE (EGL headless) and Cycles OptiX speed.
import subprocess, os, time, json, glob
def sh(c, check=False):
    print("$", c, flush=True); r = subprocess.run(c, shell=True, capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-3000:], flush=True); return r
W = "/kaggle/working"; os.chdir("/tmp")
sh("nvidia-smi; nproc; free -g")
sh("ls /usr/lib/x86_64-linux-gnu/ | grep -i -E 'egl|nvidia' | head -40")
t = time.time()
sh("wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz")
print("download+extract", time.time() - t)
sh("apt-get install -y -qq libxi6 libxkbcommon0 libxkbcommon-x11-0 libsm6 libxrender1 libxxf86vm1 libxfixes3 libgl1 libegl1 >/dev/null 2>&1; echo apt done")
B = "/tmp/blender-4.2.3-linux-x64/blender"
# NVIDIA EGL userspace libs matching the host driver, so EEVEE renders on the GPU instead of Mesa
ver = subprocess.run("nvidia-smi --query-gpu=driver_version --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.split()[0]
for url in (f"https://us.download.nvidia.com/tesla/{ver}/NVIDIA-Linux-x86_64-{ver}.run", f"https://us.download.nvidia.com/XFree86/Linux-x86_64/{ver}/NVIDIA-Linux-x86_64-{ver}.run"):
    if sh(f"wget -q -O nv.run {url} && echo got").stdout.strip() == "got": break
sh(f"sh nv.run --extract-only --target nvx >/dev/null && cd nvx && cp -v libEGL_nvidia.so.{ver} libnvidia-eglcore.so.{ver} libnvidia-glsi.so.{ver} libnvidia-glcore.so.{ver} libGLX_nvidia.so.{ver} libnvidia-gpucomp.so.{ver} libnvidia-tls.so.{ver} /usr/lib/x86_64-linux-gnu/ 2>&1 | tail -3; ls *.json")
sh(f"cd /usr/lib/x86_64-linux-gnu && ln -sf libEGL_nvidia.so.{ver} libEGL_nvidia.so.0 && ln -sf libGLX_nvidia.so.{ver} libGLX_nvidia.so.0 && mkdir -p /usr/share/glvnd/egl_vendor.d && cp /tmp/nvx/10_nvidia.json /usr/share/glvnd/egl_vendor.d/ && ldconfig && cat /usr/share/glvnd/egl_vendor.d/10_nvidia.json")
open("scene.py", "w").write(r'''
import bpy, sys, time, math
eng = sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
for i in range(12):
    bpy.ops.mesh.primitive_monkey_add(location=((i%4-1.5)*2.2, (i//4)*2.5, 1)); bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("m%d"%i); m.use_nodes=True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.2+0.06*i,0.4,0.8-0.05*i,1)
    bpy.context.object.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=60)
bpy.ops.object.light_add(type="AREA", location=(3,-3,6)); bpy.context.object.data.energy=2000; bpy.context.object.data.size=3
bpy.ops.object.light_add(type="POINT", location=(-3,2,2)); bpy.context.object.data.energy=500; bpy.context.object.data.color=(1,.6,.3)
bpy.ops.object.camera_add(location=(0,-12,4), rotation=(math.radians(75),0,0)); sc.camera=bpy.context.object
w = bpy.data.worlds.new("w"); w.use_nodes=True; w.node_tree.nodes["Background"].inputs[1].default_value=0.3; sc.world=w
if eng=="eevee":
    sc.render.engine="BLENDER_EEVEE_NEXT"; e=sc.eevee
    e.taa_render_samples=32; e.use_raytracing=True; e.use_shadows=True
    try: e.use_bloom=True
    except: pass
else:
    sc.render.engine="CYCLES"; sc.cycles.samples=64; sc.cycles.use_denoising=True
    p=bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX","CUDA"):
        try:
            p.compute_device_type=dt; p.get_devices(); [setattr(d,"use",d.type==dt) for d in p.devices]; break
        except Exception as ex: print("no",dt,ex)
    print("devices",[(d.name,d.type,d.use) for d in p.devices])
    sc.cycles.device="GPU"
sc.render.image_settings.file_format="JPEG"
for f in range(1,6):
    sc.frame_set(f); t=time.time(); sc.render.filepath="/kaggle/working/%s_%d.jpg"%(eng,f)
    bpy.ops.render.render(write_still=True); print("FRAMETIME",eng,f,round(time.time()-t,2),flush=True)
''')
res = {}
for eng in ("eevee", "cycles"):
    r = sh(f"{B} -b --python-exit-code 1 -P scene.py -- {eng} 2>&1 | grep -E 'FRAMETIME|devices|rror|GPU|EGL|OpenGL|no ' | head -40")
    res[eng] = r.stdout
if False:
    sh("apt-get install -y -qq xvfb >/dev/null 2>&1; echo xvfb")
    r = sh(f"xvfb-run -a -s '-screen 0 1280x720x24' {B} -b -P scene.py -- eevee 2>&1 | grep -E 'FRAMETIME|rror|OpenGL|renderer' | head -20")
    res["eevee_xvfb"] = r.stdout
json.dump(res, open(f"{W}/result.json", "w"), indent=1)
sh(f"{B} -b --python-expr \"import gpu;print('GPU', gpu.platform.renderer_get(), gpu.platform.backend_type_get())\" 2>&1 | tail -5")
