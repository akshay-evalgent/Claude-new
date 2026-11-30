"""How A Pile Of Snow Becomes A Shelter: builds the snowfield, the mound and its cutters, the props and
the builder, keys the build, the performance, the cameras, visibility and exposure, then renders stills,
a preview or the frames (same modes and layout as ../doghouse/scene.py and ../nobody3d/scene.py).

usage: python3 -I scene.py stills [shot names or frame numbers] [--res W H] [--samples N]
       python3 -I scene.py preview W H SAMPLES [STEP]
       python3 -I scene.py render W H SAMPLES [START END]
       python3 -I scene.py save
  add --from-blend to render from $QS_SCRATCH/snowshelter.blend written by "save" (skips the 4-minute build)
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "nobody3d"), os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import field as Q
import cast_sn
import actor as A
import shots_sn as shots
from timeline import FPS, SHOTS, SHOT, END, f

SCRATCH = os.environ["QS_SCRATCH"]
EXPOSURE = {"ext": -0.15, "cut": 0.1}
SHOT_EXPOSURE = {"outside": -0.35, "candle": -0.2, "melt": -0.2}


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = Q.build_all()
    rig = {"sets": R, "builder": A.Actor(cast_sn.builder())}
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.7, vertices=8)
    pole = bpy.context.active_object; pole.name = "VentStick"; pole.data.materials.append(bpy.data.materials["Stick"])
    rig["vent_stick"] = pole

    VIS = {}

    def want(objs, names):
        for o in objs:
            VIS[o] = VIS.get(o, {n for n, *_ in SHOTS}) & set(names)
    rig["want"] = want
    shots.perform(rig)
    shots.cameras(rig)
    for o, names in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in names
            o.keyframe_insert("hide_render", frame=f(t0))
        _constant(o)
    for name, t0, t1, v in SHOTS:
        sc.view_settings.exposure = EXPOSURE[v] + SHOT_EXPOSURE.get(name, 0.0)
        sc.view_settings.keyframe_insert("exposure", frame=f(t0))
    _constant(sc)
    sc.frame_start, sc.frame_end = 1, f(END)
    sc.render.fps = FPS
    return rig


def _constant(idb):
    ad = idb.animation_data
    if not (ad and ad.action):
        return
    act = ad.action
    curves = []
    if hasattr(act, "fcurves") and act.fcurves:
        curves = list(act.fcurves)
    else:   # Blender 5 layered actions
        for layer in getattr(act, "layers", []):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    for fc in curves:
        if fc.data_path in ("hide_render", "view_settings.exposure", "energy", "color") or "default_value" in fc.data_path \
                or fc.data_path == "rotation_euler" and idb.name == "Sun":
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def motion_blur():
    sc = bpy.context.scene
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    args = sys.argv[2:]
    blend = os.path.join(SCRATCH, "snowshelter.blend")
    if "--from-blend" in args and os.path.exists(blend):
        args.remove("--from-blend")
        bpy.ops.wm.open_mainfile(filepath=blend)
    else:
        args = [x for x in args if x != "--from-blend"]
        build()
    sc = bpy.context.scene
    if mode == "stills":
        w, h, smp = 360, 640, 12
        if "--res" in args:
            i = args.index("--res"); w, h = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
        if "--samples" in args:
            i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
        A.render_settings(w, h, smp); motion_blur()
        out = os.path.join(SCRATCH, "stills"); os.makedirs(out, exist_ok=True)
        frames = []
        for a in args or [n for n, *_ in SHOTS]:
            if a.isdigit():
                frames.append((int(a), a))
            else:
                t0, t1, _ = SHOT[a]
                frames.append(((f(t0) + f(t1) - 1) // 2, a))
        for fr, tag in frames:
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(out, f"{fr:04d}_{tag}.png")
            bpy.ops.render.render(write_still=True)
    elif mode in ("preview", "render"):
        w, h, smp = int(args[0]), int(args[1]), int(args[2])
        A.render_settings(w, h, smp); motion_blur()
        sub = "preview_frames" if mode == "preview" else "frames"
        out = os.path.join(SCRATCH, sub); os.makedirs(out, exist_ok=True)
        if mode == "preview":
            sc.frame_step = int(args[3]) if len(args) > 3 else 2
        elif len(args) > 4:
            sc.frame_start, sc.frame_end = int(args[3]), int(args[4])
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        sc.render.filepath = os.path.join(out, "f####")
        bpy.ops.render.render(animation=True)
    elif mode == "save":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "snowshelter.blend"))
    print("done")


if __name__ == "__main__":
    main()
