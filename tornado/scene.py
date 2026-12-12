"""Build the tornado-watch short in Blender and render it.

  python3 -I scene.py stills <shot|shot:u|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                              low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                          final frames
  python3 -I scene.py save                                                     write tornado.blend
(NOCAST=1 skips the character, for quick set checks.)
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato"), os.path.join(HERE, "..", "outside")]
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
import timeline as T
from timeline import FPS, SHOTS, SHOT, END, f
import plains as PL
import props as PR
import twister as TW
import storm_light as SL

SCRATCH = os.environ["QS_SCRATCH"]
NAMES = [n for n, *_ in SHOTS]
# per view: world strength, sun energy, cloud-deck glow, exposure, bathroom lamp, haze
LOOK = {"storm": (0.75, 2.4, 0.9, 0.15, 0.0, 0.12), "bath": (0.75, 2.4, 0.9, 0.55, 70.0, 0.0),
        "hit": (0.55, 1.4, 0.65, 0.35, 0.0, 0.08), "sky": (0.75, 2.8, 0.7, 0.75, 0.0, 0.0)}
SKY_SUN = (35.0, 14.0)          # up beside the funnel the sun comes from the yard's side (az, el), not from behind the funnel
# (the mist pass sees through volumes, so haze would veil the funnel: keep it faint)
# where the storm sits in the early shots: (distance from the camera, angle off its line of sight, degrees)
STORM_VIEW = {"phone": (520, -6), "watch": (500, -9), "warning": (470, -7), "bolts": (330, 12),
              "chains": (280, 11), "concrete": (240, 9)}


def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return a + int(round((b - a) * u))


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


constant = G.constant


# ============================================================================= build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, f(END) - 1
    rig = {}
    SET = PL.build_all()
    M = SET["M"]
    rig["set"], rig["M"] = SET, M
    lot_coll = S.collection("Lot")
    P = PR.build_all(M, S.collection("Set"), lot_coll)
    rig["props"], rig["bolts"] = P, P["bolts"]
    # the rubber duck sits on the tub's rim at the tap end
    tx0, ty0, tx1, ty1, rim = PL.TUB
    P["duck"].location = (tx0 + 0.11, ty0 + 0.12, rim); P["duck"].rotation_euler = (0, 0, math.radians(35))
    root = SET["lot_root"]
    rig["lot_root"] = root
    # storm
    sc_coll = S.collection("Storm")
    tor, ctl = TW.tornado(sc_coll)
    deck, glow = TW.cloud_deck(sc_coll, (0.0, 0.0))
    pc = S.collection("_debris"); pc.hide_render = True
    TW.debris_protos(M, pc)
    deb, deb_md, deb_ids = TW.debris("Debris", sc_coll, pc, n=900)
    deb.parent = tor
    rig.update({"tor": tor, "ctl": ctl, "deck": deck, "glow": glow, "debris": (deb, deb_md, deb_ids)})
    light = SL.storm_world(sc)
    rig["light"] = light
    # cast and performance
    import shots
    rig["shots"] = shots
    if not os.environ.get("NOCAST"):
        import cast as CA
        C = CA.build()
        ch = C["You"]
        Y = shots.Actor(ch)
        Y.parts_all = ch["parts"]
        rig["you"] = Y
        shots.perform(rig)
        # you ride with the yard: hang the armature from it (parent inverse at rest)
        arm = ch["arm"]
        arm.parent = root
        arm.matrix_parent_inverse = Matrix.Translation(root.location).inverted()
        helmet_on(rig, ch)
    # the chains: thrown over the roof link by link through the chains shot
    a, b = F("chains", 0.0), F("chains", 1.0)
    ch_obj, anchors = PR.chains(M, lot_coll, P["link_proto"], a + 1, (b - a) * 0.17, 0.12)
    P["chains"], P["anchors"] = ch_obj, anchors
    # everything on the lot that is not yet hanging from it
    hang = [o for o in lot_coll.objects if o.parent is None and o is not root]
    PL._hang(hang, root)
    shots.motions(rig)
    stage(rig)
    shots.cameras(rig)
    storm_keys(rig)
    looks(rig)
    rain(rig)
    return rig


def helmet_on(rig, ch):
    """Sit the helmet on your head at a frame where it is on, and hang it from the head bone."""
    import cast as CA
    sc = bpy.context.scene
    h = rig["props"]["helmet"]
    arm = ch["arm"]
    sc.frame_set(F("tub", 0.5))
    bpy.context.view_layer.update()
    pb = arm.pose.bones["mixamorig:Head"]
    Mh = arm.matrix_world @ pb.matrix
    up = (Mh.to_3x3() @ Vector((0, 1, 0))).normalized()
    face = (Mh.to_3x3() @ Vector((0, 0, 1))).normalized()
    side = up.cross(face).normalized()
    centre = Mh.translation + up * 0.115 - face * 0.01
    # helmet local: +Z up, -Y front
    R = Matrix((side, -face, up)).transposed()
    h.matrix_world = Matrix.Translation(centre) @ R.to_4x4()
    CA.parent_to_bone(h, arm, "mixamorig:Head")


# ============================================================================= staging
def stage(rig):
    VIS = {}
    P, SET = rig["props"], rig["set"]

    def want(objs, shots_):
        for o in objs:
            VIS[o] = VIS.get(o, set(NAMES)) & set(shots_)

    def from_(n):
        return NAMES[NAMES.index(n):]

    def tree(root):
        return [root] + list(root.children_recursive)
    want(tree(P["phone"]), ["phone"])
    want(tree(P["binoculars"]), ["watch", "warning"])
    want(tree(P["mattress"]), ["tub", "peek", "inside"])
    want(tree(P["helmet"]), ["tub", "peek", "bolts", "inside"])
    want(tree(P["driver"]), ["bolts"])
    want(tree(P["truck"]["root"]) + [P["truck"]["stream"]], ["concrete"])
    want([P["collar"]], from_("concrete"))
    want([P["anchors"]], from_("chains"))
    want([P["brackets"]] + [b["obj"] for b in P["bolts"]], from_("bolts"))
    if "you" in rig:
        want(rig["you"].parts_all, ["phone", "watch", "warning", "tub", "peek", "bolts", "inside"])
    want([rig["tor"]], [n for n in NAMES if n not in ("tub", "peek")])
    want([rig["debris"][0]], from_("warning"))
    rig["VIS"] = VIS
    for o, ok in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in ok
            o.keyframe_insert("hide_render", frame=f(t0))
        constant(o, "hide_render")


def storm_keys(rig):
    """Where the funnel stands, how far down it has come, how full and dense it is, per shot; it turns
    all the time."""
    sh = rig["shots"]
    tor, ctl = rig["tor"], rig["ctl"]
    deb, md, ids = rig["debris"]
    sc = bpy.context.scene
    for name, t0, t1, v in SHOTS:
        p0, p1, base, core, dens, amount = sh.STORM[name]
        for u in (0.0, 1.0):
            fr = F(name, u)
            if name in STORM_VIEW:
                cam = rig["cams"][name]
                sc.frame_set(fr)
                bpy.context.view_layer.update()
                cm = cam.matrix_world
                d = -(cm.to_3x3() @ Vector((0, 0, 1)))
                d.z = 0.0; d.normalize()
                dist, ang = STORM_VIEW[name]
                d = Matrix.Rotation(math.radians(ang), 3, "Z") @ d
                p = cm.translation + d * dist
                p = (p.x, p.y)
            else:
                p = p0 if u == 0.0 else p1
            tor.location = (p[0], p[1], 0.0); tor.keyframe_insert("location", frame=fr)
            b = base if not isinstance(base, tuple) else (base[0] if u == 0.0 else base[1])
            for key, val in (("base", b), ("core", core), ("density", 0.45 * dens)):
                ctl[key].default_value = val; ctl[key].keyframe_insert("default_value", frame=fr)
            sk = getattr(md.properties.inputs, ids["Amount"]); sk.value = amount
            deb.keyframe_insert(sk.path_from_id("value"), frame=fr)
    # the debris lifts with the yard in the last shots
    for fr, lift in ((F("lift", 0.0), 0.0), (F("inside", 0.0), 40.0), (F("float", 0.0), 100.0)):
        sk = getattr(md.properties.inputs, ids["Lift"]); sk.value = lift
        deb.keyframe_insert(sk.path_from_id("value"), frame=fr)
    # the spin never stops
    for fr in (1, f(END) + 1):
        ctl["spin"].default_value = (fr / FPS) * 2.4; ctl["spin"].keyframe_insert("default_value", frame=fr)
    nt = tor.data.materials[0].node_tree
    for fc in G.fcurves(nt):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR" if "Spin" in fc.data_path else "BEZIER"


def looks(rig):
    sc = bpy.context.scene
    L = rig["light"]
    lamp = rig["set"]["bath"]["lamp_light"]
    lamp_mat = rig["M"]["light"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    haze = rig.setdefault("haze", None)
    for name, t0, t1, v in SHOTS:
        fr = f(t0)
        ws, se, gl, ex, lp, hz = LOOK[v]
        L["bg"].default_value = ws; L["bg"].keyframe_insert("default_value", frame=fr)
        L["sun"].data.energy = se; L["sun"].data.keyframe_insert("energy", frame=fr)
        SL.aim_sun(L["sun"], *(SKY_SUN if v == "sky" else (SL.SUN_AZ, SL.SUN_EL))); L["sun"].keyframe_insert("rotation_euler", frame=fr)
        rig["glow"].default_value = gl; rig["glow"].keyframe_insert("default_value", frame=fr)
        sc.view_settings.exposure = ex; sc.view_settings.keyframe_insert("exposure", frame=fr)
        lamp.data.energy = lp; lamp.data.keyframe_insert("energy", frame=fr)
        lamp_mat.default_value = 6.0 if lp else 0.0; lamp_mat.keyframe_insert("default_value", frame=fr)
    # the bathroom light flickers when the house shakes
    r = random.Random(3)
    for fr in range(F("peek", 0.3), F("peek", 1.0)):
        if r.random() < 0.18:
            lamp.data.energy = 70.0 * r.uniform(0.1, 0.5); lamp.data.keyframe_insert("energy", frame=fr)
            lamp.data.energy = 70.0; lamp.data.keyframe_insert("energy", frame=fr + 1)
    for idb in (sc, L["sun"], L["sun"].data, lamp.data, rig["M"]["light"].node_tree, bpy.context.scene.world.node_tree, rig["deck"].data.materials[0].node_tree):
        constant(idb)


def rain(rig):
    """Rain streaks in front of the outdoor cameras from the warning on."""
    mat = TW.rain_material()
    coll = S.collection("Rain")
    for name in ("warning", "bolts", "chains", "concrete", "hits", "tramp", "mailbox", "shed", "budge", "lift"):
        cam = rig["cams"][name]
        for o in TW.rain_planes(cam, mat, coll):
            for nm, t0, t1, v in SHOTS:
                o.hide_render = nm != name
                o.keyframe_insert("hide_render", frame=f(t0))
            constant(o, "hide_render")


# ============================================================================= render
def compositor(sc, strength=0.14):
    """Bloom, then distance haze from the mist pass (a storm-grey veil over the far plains)."""
    sc.view_layers[0].use_pass_mist = True
    w = sc.world
    w.mist_settings.start = 25.0; w.mist_settings.depth = 900.0; w.mist_settings.falloff = "QUADRATIC"
    ng = bpy.data.node_groups.new("Grade", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = 1.4
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = 0.25
    ng.links.new(rl.outputs["Image"], g.inputs["Image"])
    mul = ng.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.use_clamp = True
    ng.links.new(rl.outputs["Mist"], mul.inputs[0])
    hz = ng.nodes.new("ShaderNodeValue"); hz.name = "Haze"; hz.outputs[0].default_value = 0.45
    ng.links.new(hz.outputs[0], mul.inputs[1])
    mix = ng.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    ng.links.new(mul.outputs[0], mix.inputs["Factor"])
    ng.links.new(g.outputs["Image"], mix.inputs["A"])
    mix.inputs["B"].default_value = (0.36, 0.38, 0.36, 1.0)
    ng.links.new(mix.outputs["Result"], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.compositor_device = "CPU"
    for name, t0, t1, v in SHOTS:
        hz.outputs[0].default_value = LOOK[v][5]
        hz.outputs[0].keyframe_insert("default_value", frame=f(t0))
    constant(ng)


def render_settings(w_, h_, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
    sc.cycles.volume_biased = True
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "tornado.blend"))
    print("done")


if __name__ == "__main__":
    main()
