"""Build the ice-card short in Blender and render it.

  python3 -I scene.py stills <shot|shot:u|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                              low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                          final frames
  python3 -I scene.py save                                                     write icecard.blend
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
import backyard as BY
import kitchen as KI
import props as PR
import daylight as DL
import shots as SH

SCRATCH = os.environ["QS_SCRATCH"]
NAMES = [n for n, *_ in SHOTS]
# per view: world strength, sun energy, exposure, kitchen lights (pendant W), shed bulb (W)
LOOK = {"kitchen": (0.9, 3.2, 0.55, 45.0, 0.0), "freezer": (0.9, 3.2, 0.35, 45.0, 0.0),
        "yard": (0.9, 3.2, 0.05, 45.0, 0.0), "shed": (0.9, 3.2, 0.55, 0.0, 60.0)}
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
    SET = BY.build_all()
    M = SET["M"]
    rig["set"], rig["M"] = SET, M
    K = KI.build_all(M)
    rig["kitchen"] = K
    P = PR.build_all(M, K)
    rig["props"] = P
    # the stools at counter height, the lawn chair facing the house
    for o in bpy.data.objects:
        if o.name.startswith("bar_chair_round_01_root"):
            o.scale = (0.86, 0.86, 0.86)
    G.model("plastic_monobloc_chair_01", S.collection("Set"), SH.LAWN_CHAIR, -90, 1.0)
    # the letter on the island, turned to the camera
    rig["letter_at"] = V(KI.STOOLS[0].x + 0.05, -2.86, KI.CT + 0.0015)
    P["letter"].location = rig["letter_at"]
    P["letter"].rotation_euler = (0, 0, math.radians(184))
    rig["light"] = DL.world(sc)
    ld = bpy.data.lights.new("HoleFill", "AREA"); ld.energy = 0.0; ld.size = 0.7; ld.color = (1.0, 0.92, 0.82)
    hf = bpy.data.objects.new("HoleFill", ld); S.link(hf, S.collection("Lights"))
    hf.location = (SH.HC.x, SH.HC.y, 0.9)
    for fr, en in ((1, 0.0), (F("dig", 0.0), 30.0), (F("pour", 0.0), 0.0)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    constant(ld)
    if not os.environ.get("NOCAST"):
        import cast
        ch = cast.build()["You"]
        rig["you"] = SH.Actor(ch)
        rig["you"].parts_all = ch["parts"]
        SH.perform(rig)
    else:
        rig["block_bottom"] = V(SH.HC.x + 0.12, SH.HC.y + 0.18, SH.PIT_FLOOR[1])
    SH.motions(rig)
    stage(rig)
    SH.cameras(rig)
    looks(rig)
    days_light(rig)
    return rig


def stage(rig):
    """Which things are rendered in which shots (keyed hide_render at each cut)."""
    VIS = {}
    P, SET = rig["props"], rig["set"]
    g = SET["ground"]

    def want(objs, shots_):
        for o in objs:
            VIS[o] = VIS.get(o, set(NAMES)) & set(shots_)

    def until(n):
        return NAMES[:NAMES.index(n)]

    def from_(n):
        return NAMES[NAMES.index(n):]

    def tree(root):
        return [root] + list(root.children_recursive)
    want(tree(P["tub"]["root"]), ["drop"])
    want(tree(P["letter"]), ["newcard", "because"])
    want([P["mug"]], ["news", "fedup", "apr", "newcard", "because"])
    want(tree(P["truck"]["root"]), ["pour"])
    want([P["pour"]["stream"], P["pour"]["fill"]], ["pour"])
    want([SET["forms"]], ["pour"])
    want([P["heap"]], until("pour"))
    want([g["hole_lid"]], until("dig"))
    want([g["hole_walls"]], ["dig"])
    want([g["hole_floor"]], ["dig", "pour"])
    want(g["slab_lawn"], until("pour"))
    want([SET["slab"]["rim"]], from_("shed"))        # (the rings are keyed in shots.motions: they break out)
    want([g["pit_walls"], g["pit_floor"]], from_("breaking"))
    want(tree(P["rubble"]), from_("days"))
    want(tree(P["lamp"]["root"]) + [P["lamp"]["light"]], from_("days"))
    want(SET["shed_items"] and [o for r in SET["shed_items"] for o in tree(r)], from_("shed"))
    shed_parts = []
    for o in SET["shed"]["parts"].values():
        shed_parts += tree(o)
    want(shed_parts + [P["sign"]], from_("shed"))
    want(tree(SET["shed"]["padlock"]), [n for n in from_("shed") if n in until("breaking")])
    want([SET["shed"]["bulb"], SET["shed"]["bulb_light"]], from_("hammer"))
    # the phone shows one picture at a time
    scr = P["phone"]["screens"]
    spans = {"apr0": [("apr", 0.0, 0.4)], "apr1": [("apr", 0.4, 1.0)],
             "sale1": [("sales", 0.0, 0.3)], "sale2": [("sales", 0.3, 0.6)], "sale3": [("sales", 0.6, 1.0)],
             "loan0": [("loan", 0.0, 0.36)], "loan1": [("loan", 0.36, 0.46)], "loan2": [("loan", 0.46, 1.0)]}
    for k, sp in spans.items():
        G.key_vis([scr[k]], [(F(n_, a_) + (0 if a_ == 0.0 else 1), F(n_, b_)) for n_, a_, b_ in sp])
    rig["VIS"] = VIS
    for o, ok in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in ok
            o.keyframe_insert("hide_render", frame=f(t0))
        constant(o, "hide_render")


def looks(rig):
    sc = bpy.context.scene
    L = rig["light"]
    K = rig["kitchen"]
    pend = K["light"]["lights"]
    glow = rig["M"]["lamp"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    bulb = rig["set"]["shed"]["bulb_light"]
    for name, t0, t1, v in SHOTS:
        fr = f(t0)
        ws, se, ex, kl, sb = LOOK[v]
        L["bg"].default_value = ws; L["bg"].keyframe_insert("default_value", frame=fr)
        L["sun"].data.energy = se; L["sun"].data.keyframe_insert("energy", frame=fr)
        sc.view_settings.exposure = ex; sc.view_settings.keyframe_insert("exposure", frame=fr)
        for lo in pend:
            lo.data.energy = kl * (2.0 if lo.data.type == "AREA" else 1.0); lo.data.keyframe_insert("energy", frame=fr)
        glow.default_value = 18.0 if kl else 0.0; glow.keyframe_insert("default_value", frame=fr)
        bulb.data.energy = sb; bulb.data.keyframe_insert("energy", frame=fr)
    for idb in [sc, L["sun"].data, bulb.data, rig["M"]["lamp"].node_tree, sc.world.node_tree] + [lo.data for lo in pend]:
        constant(idb)


def days_light(rig):
    """The three days in the shed flash by: day, night (work lamp on), day..."""
    sc = bpy.context.scene
    L = rig["light"]
    lamp = rig["props"]["lamp"]["light"]
    glow = rig["M"]["lamp_glow"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    a, b = F("days", 0.0), F("days", 1.0)
    pattern = [1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1]
    for i, fr in enumerate(range(a, b + 1)):
        day = pattern[i % len(pattern)]
        L["bg"].default_value = 0.9 if day else 0.03; L["bg"].keyframe_insert("default_value", frame=fr)
        L["sun"].data.energy = 3.2 if day else 0.0; L["sun"].data.keyframe_insert("energy", frame=fr)
        lamp.data.energy = 0.0 if day else 380.0; lamp.data.keyframe_insert("energy", frame=fr)
        glow.default_value = 0.0 if day else 40.0; glow.keyframe_insert("default_value", frame=fr)
    fr = b + 1
    lamp.data.energy = 0.0; lamp.data.keyframe_insert("energy", frame=fr)
    lamp.data.energy = 0.0; lamp.data.keyframe_insert("energy", frame=1)
    glow.default_value = 0.0; glow.keyframe_insert("default_value", frame=fr); glow.keyframe_insert("default_value", frame=1)
    L["bg"].default_value = LOOK["shed"][0]; L["bg"].keyframe_insert("default_value", frame=fr)
    L["sun"].data.energy = LOOK["shed"][1]; L["sun"].data.keyframe_insert("energy", frame=fr)
    for idb in (sc.world.node_tree, L["sun"].data, lamp.data, rig["M"]["lamp_glow"].node_tree):
        constant(idb)


# ============================================================================= render
def compositor(sc, strength=0.12):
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
    sc.cycles.transmission_bounces = 6; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "icecard.blend"))
    print("done")


if __name__ == "__main__":
    main()
