"""How A Man Can Train His Body To Run Like A Cheetah: builds the four places, the runner, the cheetah
and the props, keys the performance, the cameras, visibility and exposure, then renders stills, a
preview or the frames (same modes and layout as ../rootcellar/scene.py).

usage: python3 -I scene.py stills [shot names or frame numbers] [--res W H] [--samples N]
       python3 -I scene.py preview W H SAMPLES [STEP]
       python3 -I scene.py render W H SAMPLES [START END]
       python3 -I scene.py save
  add --from-blend to render from $QS_SCRATCH/cheetah.blend written by "save" (skips the build)
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [os.path.join(HERE, "..", d) for d in ("rootcellar", "snowshelter", "votedout", "nobody3d", "pool", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import places as PL
import cast_ch
import cat as C
import actor as A
import shots_ch as shots
from timeline import FPS, SHOTS, SHOT, END, f

SCRATCH = os.environ["QS_SCRATCH"]
EXPOSURE = {"sav": -0.45, "track": -0.3, "hill": -0.3, "dusk": -0.1}
SHOT_EXPOSURE = {}


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = PL.build_all()
    props = S.collection("Props")
    rig = {"places": R, "runner": A.Actor(cast_ch.runner()), "cat": C.build(), "props_coll": props}
    wood = S.flat("BenchWood", (0.35, 0.22, 0.12), 0.6)
    o = PL.origin("track")
    rig["bench"] = S.box("Bench", (o.x - 1.1, o.y + 6.78, 0.0), (o.x + 1.1, o.y + 7.32, 0.45), wood, props, bevel=0.02)

    VIS = {}

    def want(objs, names):
        for ob in objs:
            VIS[ob] = VIS.get(ob, {n for n, *_ in SHOTS}) & set(names)
    rig["want"] = want
    shots.perform(rig)
    shots.cameras(rig)
    for ob, names in VIS.items():
        for name, t0, t1, v in SHOTS:
            ob.hide_render = name not in names
            ob.keyframe_insert("hide_render", frame=f(t0))
        _constant(ob, ("hide_render",))
    for name, t0, t1, v in SHOTS:
        sc.view_settings.exposure = EXPOSURE[v] + SHOT_EXPOSURE.get(name, 0.0)
        sc.view_settings.keyframe_insert("exposure", frame=f(t0))
    _constant(sc, ("view_settings.exposure",))
    _constant(sc.world.node_tree)
    _constant(R["W"]["sun"], ("rotation_euler",)); _constant(R["W"]["sun"].data)
    cut_holds()
    sc.frame_start, sc.frame_end = 1, f(END)
    sc.render.fps = FPS
    return rig


def _constant(idb, paths=None):
    for fc in shots.fcurves(idb):
        if paths is None or any(p in fc.data_path for p in paths):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def cut_holds():
    """Hold every animated value constant from the last frame of each shot to the first of the next,
    so motion blur (shutter from the frame onwards) never smears across a cut."""
    lasts = {f(t1) - 1 for _, t0, t1, _ in SHOTS}
    ids = list(bpy.data.objects) + list(bpy.data.cameras) + list(bpy.data.materials) + list(bpy.data.shape_keys)
    for idb in ids:
        for fc in shots.fcurves(idb):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in lasts:
                    kp.interpolation = "CONSTANT"


def motion_blur():
    sc = bpy.context.scene
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "START"


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    args = sys.argv[2:]
    blend = os.path.join(SCRATCH, "cheetah.blend")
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
        sc.render.use_persistent_data = False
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "cheetah.blend"))
    print("done")


if __name__ == "__main__":
    main()
