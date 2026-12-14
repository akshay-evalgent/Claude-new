"""Build the quake-house short in Blender and render it.

  python3 -I scene.py stills <shot|shot:u|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                              low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                          final frames
  python3 -I scene.py save                                                     write quake.blend
(NOCAST=1 skips the character, for quick set checks.)
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato"), os.path.join(HERE, "..", "outside")]
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
from timeline import FPS, SHOTS, SHOT, END, f
import hill as HL
import house as HS
import props as PR
import screens as SC
import daylight as DL
import shots as SH

SCRATCH = os.environ["QS_SCRATCH"]
NAMES = [n for n, *_ in SHOTS]
# per view: world strength, sun energy, exposure
LOOK = {"room": (1.0, 4.2, 0.85), "ride": (1.0, 4.2, 0.75), "room2": (1.0, 4.2, 0.85), "street": (1.0, 4.2, 0.0)}
F = SH.F
V = SH.V
constant = G.constant


# ============================================================================= build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, f(END) - 1
    rig = {}
    PM = SC.all_images()
    HILL = HL.build_all()
    rig["hill"] = HILL
    H = HS.build("House", HILL["M"], HL.HOUSE_C, 0.0, (1.25, 1.62, 1.9), (0.55, 0.08, 0.07), PM)
    Hn = HS.build("Next", HILL["M"], HL.NEXT_C, 180.0, (1.85, 1.6, 1.15), (0.1, 0.2, 0.32), PM)
    rig["house"], rig["next"] = H, Hn
    P = PR.build_all(H, Hn, PM)
    rig["props"] = P
    rig["light"] = DL.world(sc)
    if not os.environ.get("NOCAST"):
        import cast
        ch = cast.build()["You"]
        rig["you"] = SH.Actor(ch)
        rig["ride"] = ch["ride"]
        for o in (P["mug"], P["drill"], P["sheet"], P["wrench"]):
            o.parent = ch["ride"]
        SH.perform(rig)
        # the hard hat on the head bone, placed at the engineer pose
        sc.frame_set(F("engineer", 0.5))
        bpy.context.view_layer.update()
        arm = ch["arm"]
        hm = arm.matrix_world @ arm.pose.bones["mixamorig:Head"].matrix
        hat = P["hat"]
        up = (hm.to_3x3() @ Vector((0, 1, 0))).normalized()
        hat.location = hm.translation + up * 0.115 + Vector((0, -0.01, 0))
        hat.rotation_euler = (0, 0, 0)
        cast.parent_to_bone(hat, arm, "mixamorig:Head")
    SH.motions(rig)
    stage(rig)
    SH.cameras(rig)
    looks(rig)
    return rig


def stage(rig):
    """Which things are rendered in which shots (keyed hide_render at each cut)."""
    VIS = {}
    P, H, Hn = rig["props"], rig["house"], rig["next"]

    def want(objs, shots_):
        for o in objs:
            VIS[o] = VIS.get(o, set(NAMES)) & set(shots_)

    def until(n):
        return NAMES[:NAMES.index(n)]

    def from_(n):
        return NAMES[NAMES.index(n):]

    def tree(root):
        return [root] + list(root.children_recursive)
    want(tree(H["inside"]["tv"]["root"]), until("bolt"))
    B = P["bolted"]
    want(B["wall_tv"] + [B["shelf_bolts"], B["fridge_strap"], B["plant_ties"], B["small_bolts"]], from_("bolt"))
    U = P["units"]
    want(U["tops"] + U["springs"] + U["bottoms"], from_("springs"))
    want(U["shock_bodies"] + U["shock_rods"], from_("shocks"))
    want(U["dishes"] + U["balls"], from_("bearings"))
    want(tree(P["truck"]["root"]), ["truck"])
    want([P["drill"]], ["bolt"])
    want([P["mug"]], from_("next"))
    want([P["hat"], P["sheet"]], ["engineer"])
    want([P["wrench"]], ["shocks"])
    want(P["crash"]["pieces"] + P["crash"]["puffs"], ["crash"])
    rig["VIS"] = VIS
    for o, ok in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in ok
            o.keyframe_insert("hide_render", frame=f(t0))
        constant(o, "hide_render")


def looks(rig):
    sc = bpy.context.scene
    L = rig["light"]
    for name, t0, t1, v in SHOTS:
        fr = f(t0)
        ws, se, ex = LOOK[v]
        L["bg"].default_value = ws; L["bg"].keyframe_insert("default_value", frame=fr)
        L["sun"].data.energy = se; L["sun"].data.keyframe_insert("energy", frame=fr)
        sc.view_settings.exposure = ex; sc.view_settings.keyframe_insert("exposure", frame=fr)
    for idb in (sc, L["sun"].data, sc.world.node_tree):
        constant(idb)


# ============================================================================= render
def compositor(sc, strength=0.1):
    ng = bpy.data.node_groups.new("Grade", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = 1.2
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = 0.3
    ng.links.new(rl.outputs["Image"], g.inputs["Image"])
    ng.links.new(g.outputs["Image"], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.compositor_device = "CPU"


def render_settings(w_, h_, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_indirect = 6.0; sc.cycles.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w_, h_
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = True
    if os.environ.get("THREADS"):
        sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ["THREADS"])
    compositor(sc)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    args = sys.argv[2:]
    rig = build()
    sc = bpy.context.scene
    if mode == "stills":
        w_, h_, smp = 360, 640, 16
        if "--res" in args:
            i = args.index("--res"); w_, h_ = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
        if "--samples" in args:
            i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
        render_settings(w_, h_, smp)
        out = os.path.join(SCRATCH, "stills"); os.makedirs(out, exist_ok=True)
        frames = []
        for a in args or NAMES:
            if a.isdigit():
                frames.append((int(a), a))
            elif ":" in a:
                n_, u = a.split(":"); frames.append((F(n_, float(u)), a.replace(":", "_")))
            else:
                frames.append((F(a, 0.5), a))
        for fr, tag in frames:
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(out, f"{fr:04d}_{tag}.png")
            bpy.ops.render.render(write_still=True)
    elif mode in ("preview", "render"):
        w_, h_, smp = int(args[0]), int(args[1]), int(args[2])
        render_settings(w_, h_, smp)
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "quake.blend"))
    print("done")


if __name__ == "__main__":
    main()
