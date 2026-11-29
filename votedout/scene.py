"""They Voted Me Out: builds the two towns, the road, the cast and the crowds, keys the performance,
cameras, visibility, lights and exposure, then renders stills, a preview or the frames (same modes and
layout as ../doghouse/scene.py and ../nobody3d/scene.py).

usage: python3 -I scene.py stills [shot names or frame numbers] [--res W H] [--samples N]
       python3 -I scene.py preview W H SAMPLES [STEP]
       python3 -I scene.py render W H SAMPLES [START END]
       python3 -I scene.py save
  add --from-blend to render from $QS_SCRATCH/votedout.blend written by "save" (skips the 4-minute build)
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "nobody3d"), os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import sets_vo as SV
import cast
import people_vo as PV
import actor as A
import shots_vo as shots
from timeline import FPS, SHOTS, SHOT, END, f

SCRATCH = os.environ["QS_SCRATCH"]
EXPOSURE = {"home": 0.0, "road": 0.15, "night": 0.2, "hill": 0.0, "town": 0.1}
SHOT_EXPOSURE = {}
N_VARIANTS = int(os.environ.get("VO_CROWD_VARIANTS", "10"))



def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = SV.build_all()
    rig = {"sets": R}
    for key, fn in (("hero", PV.hero), ("mother", PV.mother), ("baker", PV.baker), ("whistler", PV.whistler),
                    ("mayor", cast.mayor)):
        rig[key] = A.Actor(fn())
    rig["scroll"] = PV.scroll("Scroll")
    rig["loaves"] = [PV.loaf("BurntLoaf", burnt=True), PV.loaf("FreshLoaf")]
    rig["bag"] = PV.bag("Bag")
    rig["lantern"] = cast.lantern("Lantern", energy=40.0)

    # crowd: N full characters, each in its own collection, posed in place, instanced in both towns
    variants, srcs = [], []
    for i in range(N_VARIANTS):
        ch = cast.crowd_person(i)
        coll = bpy.data.collections.new(f"CrowdSrc{i}")
        sc.collection.children.link(coll)
        for o in ch["parts"] + [ch["arm"]]:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
        variants.append(A.Actor(ch)); srcs.append(coll)
    rig["crowd_variants"] = variants
    inst_coll = S.collection("Crowd")

    def instances(tag, positions):
        out = []
        for k, (p, yaw, s) in enumerate(positions):
            e = bpy.data.objects.new(f"{tag}{k}", None)
            e.instance_type = "COLLECTION"; e.instance_collection = srcs[(k * 7 + (k // 15) * 3) % N_VARIANTS]
            e.location = p; e.rotation_euler = (0, 0, math.radians(yaw)); e.scale = (s, s, s)
            inst_coll.objects.link(e); out.append(e)
        return out
    rig["home_instances"] = instances("HomeCrowd", shots.home_crowd())
    rig["town_instances"] = instances("TownCrowd", shots.town_crowd())

    VIS = {}

    def want(objs, names):
        for o in objs:
            VIS[o] = VIS.get(o, {n for n, *_ in SHOTS}) & set(names)
    rig["want"] = want
    shots.perform(rig)
    shots.cameras(rig)
    # the crowd sources are only seen through their instances
    for coll in srcs:
        bpy.context.view_layer.layer_collection.children[coll.name].exclude = True

    for o, names in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in names
            o.keyframe_insert("hide_render", frame=f(t0))
        _constant(o)
    for name, t0, t1, v in SHOTS:
        sc.view_settings.exposure = EXPOSURE[v] + SHOT_EXPOSURE.get(name, 0.0)
        sc.view_settings.keyframe_insert("exposure", frame=f(t0))
    _constant(sc)
    for idb in [R["W"]["world"].node_tree] + [L.data for L in bpy.data.objects if L.type == "LIGHT"] + [R["W"]["sun"]]:
        _constant(idb)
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


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    args = sys.argv[2:]
    blend = os.path.join(SCRATCH, "votedout.blend")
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
        A.render_settings(w, h, smp)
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
        A.render_settings(w, h, smp)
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "votedout.blend"))
    print("done")


if __name__ == "__main__":
    main()
