"""Build the Christmas lights short in Blender and render it.

  python3 -I scene.py stills <shot|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                        low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                    final frames
  python3 -I scene.py save                                               write xmas.blend
"""
import importlib.util, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lightning"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector, Matrix

import sets as S
import storm as ST
import human
import bulbs as B
import street as ST_
import displays as DS
import car as CAR
import shots
from timeline import FPS, SHOTS, SHOT, END, f, BLACKOUT

SCRATCH = os.environ["QS_SCRATCH"]
EXPOSURE = {"lit": 0.35, "dark": 1.0}
SHOT_EXPOSURE = {"plug": 0.3, "battery": 0.2, "bulbs": -0.2}

_spec = importlib.util.spec_from_file_location("apple_cast", os.path.join(HERE, "..", "apple", "cast.py"))
_ac = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_ac)

OUT_YOU = [("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.22, 0.15, 0.09), 0.0),
           ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.12, 0.12, 0.14), 0.012),
           ("shirts01/clothes/toigo_fisherman_sweater", "toigo_fisherman_sweater", (0.62, 0.05, 0.05), 0.008),
           ("hats01/clothes/joepal_xmas_cap", "joepal_xmas_cap", None, 0.004)]
OUT_NB = [("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.3, 0.22, 0.14), 0.0),
          ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.32, 0.3, 0.24), 0.004),
          ("shirts01/clothes/toigo_fisherman_sweater", "toigo_fisherman_sweater", (0.08, 0.3, 0.15), 0.008),
          ("hats01/clothes/jujube_newsboy_cap", "jujube_newsboy_cap", (0.3, 0.27, 0.23), 0.004)]


def bone_parent(obj, arm, bone, local):
    """Parent obj to a pose bone with a fixed offset `local` (in the bone's space)."""
    obj.parent = arm; obj.parent_type = "BONE"; obj.parent_bone = bone
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]
    obj.matrix_parent_inverse = Matrix.Translation((0, -pb.length, 0))
    obj.matrix_basis = local


def cast():
    you = human.build_human(exact_hide=True, name="You", outfit=OUT_YOU, skin="young_caucasian_male2",
                            hair="short02", hair_tint=(0.2, 0.12, 0.07), brows="eyebrow006", eyes="brown",
                            macro=_ac.mix(0.65, 0.35, weight="averageweight"))
    nb = human.build_human(exact_hide=True, name="Neighbor", outfit=OUT_NB, skin="old_caucasian_male",
                           hair="short01", hair_tint=(0.6, 0.58, 0.55), hair_recolor=True, brows="eyebrow010",
                           eyes="blue", macro=_ac.mix(0.2, 0.8, weight="maxweight"))
    _ac.glasses(nb, "Neighbor", rim=(0.25, 0.2, 0.15))
    coll = S.collection("Cast")
    for ch in (you, nb):
        for o in ch["parts"] + [ch["arm"]]:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    return you, nb


def bloom(sc):
    ng = bpy.data.node_groups.new("Glow", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = 1.0
    g.inputs["Strength"].default_value = 0.45
    g.inputs["Size"].default_value = 0.22
    ng.links.new(rl.outputs["Image"], g.inputs["Image"]); ng.links.new(g.outputs["Image"], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.compositor_device = "CPU"


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = ST_.build_all(f(BLACKOUT))
    c = CAR.build_car("Car", (0.03, 0.07, 0.18), S.collection("Car"), rain=False)
    for k in ("head", "tail"):
        c["mats"][k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    for lamp in c["lamps"] if isinstance(c["lamps"], list) else c["lamps"].values():
        for o in (lamp if isinstance(lamp, (list, tuple)) else [lamp]):
            if getattr(o, "type", "") == "LIGHT":
                o.hide_render = True
    car = c["root"]; car.location = (16.0, 8.6, ST_.WALK_Z); car.rotation_euler = (0, 0, math.radians(-90))
    D = DS.build_all(R, car)
    props = S.collection("YardProps")
    ST_.model("Rockingchair_01", props, (-12.6, 10.9, 0.6), 200, 1.0)
    ST_.model("wooden_ladder", props, (19.75, 11.6, ST_.LAWN_Z - 0.02), 90, 1.25)
    you, nb = cast()
    O, N = shots.Actor(you), shots.Actor(nb)
    O.parts_all, N.parts_all = you["parts"], nb["parts"]

    VIS = {}

    def want(objs, names):
        for o in objs:
            VIS[o] = VIS.get(o, {n for n, *_ in SHOTS}) & set(names)
    rig = {"street": R, "displays": D, "you": O, "nb": N, "car": c, "bone_parent": bone_parent, "want": want}
    shots.perform(rig)
    shots.cameras(rig)
    for o, names in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in names
            o.keyframe_insert("hide_render", frame=f(t0))
        ad = o.animation_data
        if ad and ad.action:
            for fc in ST._fcurves(ad.action):
                if fc.data_path == "hide_render":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
    # light keys: porch lights and street lamps go out with the windows
    for h in R["houses"].values():
        pl = h["porch_light"]
        off = ST_.wave_off(pl.location.x + h["mw"].translation.x, h["mw"].translation.y, f(BLACKOUT))
        for fr, e in ((1, pl.data.energy), (off, 0.0)):
            pl.data.energy = e; pl.data.keyframe_insert("energy", frame=fr)
    for root, lo, off in R["lamps"]:
        e0 = lo.data.energy
        for fr, e in ((1, e0), (off - 1, e0 * 1.3), (off, 0.0)):
            lo.data.energy = e; lo.data.keyframe_insert("energy", frame=fr)
    for idb in [h["porch_light"].data for h in R["houses"].values()] + [lo.data for _, lo, _ in R["lamps"]]:
        ST.set_interp(idb, "CONSTANT")
    for name, t0, t1, v in SHOTS:
        sc.view_settings.exposure = EXPOSURE[v] + SHOT_EXPOSURE.get(name, 0.0)
        sc.view_settings.keyframe_insert("exposure", frame=f(t0))
    ST.set_interp(sc, "CONSTANT")
    sc.frame_start, sc.frame_end = 1, f(END)
    sc.render.fps = FPS
    return rig


def render_settings(w, h, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_indirect = 8.0; sc.cycles.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = True
    if os.environ.get("THREADS"):
        sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ["THREADS"])
    if os.environ.get("NOBLOOM") is None:
        bloom(sc)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    args = sys.argv[2:]
    build()
    sc = bpy.context.scene
    if mode == "stills":
        w, h, smp = 360, 640, 16
        if "--res" in args:
            i = args.index("--res"); w, h = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
        if "--samples" in args:
            i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
        render_settings(w, h, smp)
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
        render_settings(w, h, smp)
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "xmas.blend"))
    print("done")


if __name__ == "__main__":
    main()
