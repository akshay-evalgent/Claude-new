"""Build the don't-look-outside short in Blender and render it.

  python3 -I scene.py stills <shot|shot:u|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                              low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                          final frames
  python3 -I scene.py save                                                     write outside.blend
(NOCAST=1 skips the characters, for quick set checks.) The drone-camera shots ("see", "street") are
graded afterwards by postfx.py.
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato"), os.path.join(HERE, "..", "lightning")]
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import timeline as T
from timeline import FPS, SHOTS, SHOT, END, f
import geo as G
import street as ST
import house as HS
import fort as FT

SCRATCH = os.environ["QS_SCRATCH"]
NAMES = [n for n, *_ in SHOTS]
FL = HS.FL
EXPOSURE = {"tvroom": 0.3, "dark": 0.0, "day": 0.0, "dusk": 0.3, "night": 0.7, "hall": 0.5, "morning": 0.15, "feed": 0.15}
HDRI = {"day": ("kloofendal_48d_partly_cloudy_puresky", 1.0), "morning": ("qwantani_morning_puresky", 0.9),
        "dusk": ("qwantani_dusk_2_puresky", 0.9), "night": ("kloppenheim_02_puresky", 0.2)}
SKY_OF = {"tvroom": "night", "dark": "day", "day": "day", "dusk": "dusk", "night": "night", "hall": "night",
          "morning": "morning", "feed": "morning"}
# key sun per view: azimuth (deg from +X toward +Y, where the light comes from), elevation, energy, colour
SUN = {"day": (70.0, 42.0, 3.8, (1.0, 0.93, 0.83)), "dark": (-60.0, 24.0, 6.0, (1.0, 0.9, 0.75)),
       "morning": (98.0, 17.0, 3.4, (1.0, 0.82, 0.6)), "feed": (98.0, 17.0, 3.4, (1.0, 0.82, 0.6)),
       "dusk": (150.0, 6.0, 1.6, (1.0, 0.56, 0.3))}
CURTAIN_OPEN = 0.84                     # the curtains start nearly closed: a gap in the middle
DRONE_UP = [(0.12, Vector((0, 0, -0.5)), 90.0), (0.42, Vector((0.05, 0.0, 0.7)), 96.0), (0.8, Vector((0.2, 0.25, 1.45)), 104.0),
            (1.0, Vector((0.45, 0.55, 1.7)), 110.0)]    # (u, offset from the flue top, yaw)
HDRI_ROT_AZ = {"day": 70.0, "morning": 98.0, "dusk": 150.0}


def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return a + int(round((b - a) * u))


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


fcurves, constant, key_vis = G.fcurves, G.constant, G.key_vis


def linear(idb):
    for fc in fcurves(idb):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


# ============================================================================= sky, sun, moon
def _tame(img, cap=40.0):
    w_, h_ = img.size
    px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px)
    px = px.reshape(h_, w_, 4)
    lum = px[:, :, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    yy, xx = np.unravel_index(np.argmax(lum), lum.shape)
    az = math.degrees(math.pi - 2 * math.pi * ((xx + 0.5) / w_ - 0.5))
    k = np.minimum(1.0, cap / np.maximum(lum, 1e-6))
    px[:, :, :3] *= k[:, :, None]
    img.pixels.foreach_set(px.ravel()); img.pack()
    return az


def _aim(o, az, el):
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def lighting(sc):
    w_ = bpy.data.worlds.new("Sky"); sc.world = w_; w_.use_nodes = True
    nt = w_.node_tree
    out = nt.nodes["World Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    prev, facs, bgs = None, {}, {}
    for k, (hdri, strength) in HDRI.items():
        img = bpy.data.images.load(os.path.join(S.A, "hdri", hdri + ".hdr"), check_existing=True)
        rot = 0.0
        if k in HDRI_ROT_AZ:
            rot = HDRI_ROT_AZ[k] - _tame(img)
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = img
        nt.links.new(mp.outputs[0], env.inputs["Vector"])
        bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bgs[k] = bg
        if prev is None:
            prev = bg.outputs[0]; continue
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(prev, mix.inputs[1]); nt.links.new(bg.outputs[0], mix.inputs[2])
        prev = mix.outputs[0]; facs[k] = mix.inputs[0]
    nt.links.new(prev, out.inputs["Surface"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.angle = math.radians(1.0)
    moon = bpy.data.objects.new("Moon", bpy.data.lights.new("Moon", "SUN")); S.link(moon)
    moon.data.color = (0.55, 0.66, 1.0); moon.data.angle = math.radians(1.5)
    _aim(moon, 120.0, 40.0)
    return w_, facs, bgs, sun, moon


def light(name, kind, loc, tgt, energy=0.0, col=(1, 1, 1), size=0.1, spot=None, blend=0.3, cam=False):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = col
    if kind == "AREA":
        ld.shape = "RECTANGLE" if isinstance(size, tuple) else "DISK"
        if isinstance(size, tuple):
            ld.size, ld.size_y = size
        else:
            ld.size = size
    else:
        ld.shadow_soft_size = size
    if kind == "SPOT":
        ld.spot_size = math.radians(spot or 60); ld.spot_blend = blend
    o = bpy.data.objects.new(name, ld); S.link(o, S.collection("Lights"))
    o.location = loc
    if tgt is not None:
        o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = cam
    return o


def key_energy(lo, spans, energy):
    """Light on (energy) only during the frame spans [(a, b)]."""
    edges = sorted({1} | {a for a, b in spans} | {b + 1 for a, b in spans})
    for fr in edges:
        lo.data.energy = energy if any(a <= fr <= b for a, b in spans) else 0.0
        lo.data.keyframe_insert("energy", frame=fr)
    constant(lo.data)


def shots_span(names):
    return [(F(n, 0.0), F(n, 1.0)) for n in names]


# ============================================================================= props
def tool(name, coll, rot=(0, 0, 0), loc=(0, 0, 0)):
    r = G.model(name, coll, (0, 0, 0), 0.0, 1.0)
    g = bpy.data.objects.new(name + "Grip", None); S.link(g, coll)
    r.parent = g
    r.rotation_euler = rot; r.location = loc
    return g


def _parent_keep(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def seat_of(sofa):
    bpy.context.view_layer.update()
    pts = []
    for o in sofa.children_recursive:
        if o.type != "MESH":
            continue
        n3 = o.matrix_world.to_3x3()
        for p in o.data.polygons:
            c = o.matrix_world @ p.center
            if (n3 @ p.normal).normalized().z > 0.85 and 0.75 < c.z < 1.0:
                pts.append(c)
    xs = sorted(p.x for p in pts)
    zs = sorted(p.z for p in pts)
    x = xs[len(xs) // 2] if xs else -2.5
    z = zs[int(len(zs) * 0.8)] if zs else 0.87
    return V(x + 0.05, -16.42, z + 0.1)


# ============================================================================= build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    M = {}
    R = ST.build_all(M)
    H = HS.build_all(M)
    D = FT.build_all(M, H, T.F)
    import car as CAR
    c = CAR.build_car("Car", (0.5, 0.05, 0.04), S.collection("Cars"), rain=False)
    for k in ("head", "tail"):
        c["mats"][k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    for o in list(c["root"].children_recursive):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    c["root"].location = FT.CAR_AT; c["root"].rotation_euler = (0, 0, math.radians(FT.CAR_YAW))
    pc = S.collection("Props")
    import human
    rig = {"M": M, "R": R, "H": H, "D": D, "car": c, "expr": human.EXPRESSIONS}
    rig["hammer"] = tool("cross_pein_hammer", pc, (0, 0, 0), (0, 0, 0.09))
    rig["mower"] = D["mower"]
    rig["envelope"] = D["envelope"]
    rig["bag"] = D["bags"][0]
    rig["fridge"] = H["kitchen"]["fridge"]
    rig["flue_top"] = H["flue_top"]
    rig["rope_pts"] = D["rope"][2]
    rig["seat"] = seat_of(H["living"]["sofa"])
    rig["drone_up"] = [(u, H["flue_top"] + d) for u, d, _ in DRONE_UP]
    a, zb, b, zt = HS.WIN_FRONT["living"]
    w0 = (a + b) / 2 - (a - 0.28)
    rig["curtain_edges"] = ((a - 0.28 + CURTAIN_OPEN * w0, b + 0.28 - CURTAIN_OPEN * w0), HS.YF - HS.T - 0.12)
    stage(rig)
    # ---------------------------------------------------------------- cast, performance, cameras
    import shots
    if not os.environ.get("NOCAST"):
        import cast as CA
        C = CA.build()
        for k, key in (("You", "you"), ("Lady", "lady"), ("Mail", "mail"), ("Jogger", "jog"), ("Mower", "mow")):
            rig[key] = shots.Actor(C[k])
            rig[key].parts_all = C[k]["parts"]
        # the mail carrier's bag hangs at his left hip
        mc = C["Mail"]
        bag = D["mailbag"]
        hip = mc["arm"].data.bones["mixamorig:Hips"].head_local.z
        bag.location = (0.22, 0.03, hip - 0.06); bag.rotation_euler = (0, 0, math.radians(90))
        _parent_keep(bag, mc["arm"], "mixamorig:Hips")
        shots.perform(rig)
        want = rig["want"]
        want(rig["you"].parts_all, ["tv", "shut", "boards", "fridge", "rope", "slip", "knock"])
        want([C["You"]["blindfold"]], ["rope", "slip"])
        want(rig["lady"].parts_all, ["shut", "see", "street", "house"])
        want(rig["mail"].parts_all + [bag], ["street", "house"])
        want(rig["jog"].parts_all, ["street", "house"])
        want(rig["mow"].parts_all, ["street"])
    finish_vis(rig)
    shots.cameras(rig)
    # ---------------------------------------------------------------- light per view
    w_, facs, bgs, sun, moon = lighting(sc)

    def view_keys(fr, v):
        sky = SKY_OF[v]
        for k, sock in facs.items():
            sock.default_value = 1.0 if k == sky else 0.0
            sock.keyframe_insert("default_value", frame=fr)
        if v in SUN:
            az, el, e, col = SUN[v]
            _aim(sun, az, el); sun.data.energy = e; sun.data.color = col
        else:
            sun.data.energy = 0.0
        sun.keyframe_insert("rotation_euler", frame=fr)
        sun.data.keyframe_insert("energy", frame=fr); sun.data.keyframe_insert("color", frame=fr)
        moon.data.energy = {"night": 0.6, "hall": 0.05, "tvroom": 0.25}.get(v, 0.0); moon.data.keyframe_insert("energy", frame=fr)
        sc.view_settings.exposure = EXPOSURE[v]
        sc.view_settings.keyframe_insert("exposure", frame=fr)

    for name, t0, t1, v in SHOTS:
        view_keys(f(t0), v)
    for idb in [sun, sun.data, moon.data, sc, w_.node_tree]:
        constant(idb)
    effects(rig)
    fills(rig)
    sc.frame_start, sc.frame_end = 1, f(END) - 1
    sc.render.fps = FPS
    return rig


# ============================================================================= staging
def stage(rig):
    """What is where in each shot."""
    VIS = {}
    D, H = rig["D"], rig["H"]

    def want(objs, shots_):
        for o in objs:
            VIS[o] = VIS.get(o, set(NAMES)) & set(shots_)

    def from_(n):
        return NAMES[NAMES.index(n):]

    def tree(root):
        return [root] + list(root.children_recursive)
    rig["want"] = want
    want(tree(rig["hammer"]), ["boards"])
    rope, knots, _ = D["rope"]
    want([rope, knots], from_("rope"))
    want([D["bags"][0]], ["rope", "slip"])
    want([D["bags"][1]], ["rope"])
    want([D["envelope"]], ["see", "street", "house"])
    want([D["mower"]], ["street"])
    root, parts, eye = D["drone"]
    want(tree(root), ["drone", "house"])
    want(D["soot"], ["drone"])
    want(tree(D["sign"]), ["street", "house"])
    want([D["door_bar"]], from_("knock"))
    for froot, lenses, lamps in D["floods"]:
        want(tree(froot) + lenses, from_("flood"))
    for bc in D["beacons"]:
        want([bc["base"], bc["dome"]], from_("sirens"))
    rig["VIS"] = VIS


def finish_vis(rig):
    VIS = rig["VIS"]
    for o, ok in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in ok
            o.keyframe_insert("hide_render", frame=f(t0))
        constant(o, "hide_render")


# ============================================================================= effects
def effects(rig):
    sc = bpy.context.scene
    D, H, M = rig["D"], rig["H"], rig["M"]
    last = f(END) + 10
    # ---------------------------------------------------------------- curtains: open a little, then yanked shut
    for k, pn in enumerate(H["living"]["curtains"]):
        sg = 1 if k == 0 else -1
        for fr, sx in ((1, CURTAIN_OPEN), (F("shut", 0.46), CURTAIN_OPEN), (F("shut", 0.56), 1.0)):
            pn.scale.x = sg * sx; pn.keyframe_insert("scale", frame=fr)
    # ---------------------------------------------------------------- the TV: flickering blue light
    tv = light("TVGlow", "AREA", HS.TV_AT + V(0.12, 0, 0), HS.TV_AT + V(2, 0, 0), 0.0, (0.62, 0.74, 1.0), (1.25, 0.72))
    rnd = random.Random(3)
    for fr in range(1, F("shut", 1.0) + 2, 3):
        tv.data.energy = rnd.uniform(28, 55) if fr <= F("shut", 1.0) else 0.0
        tv.data.keyframe_insert("energy", frame=fr)
    tv.data.energy = 0.0; tv.data.keyframe_insert("energy", frame=F("shut", 1.0) + 1)
    constant(tv.data)
    scr = H["living"]["tv_screen_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, e in ((1, 1.6), (F("shut", 1.0) + 1, 0.0)):
        scr.default_value = e; scr.keyframe_insert("default_value", frame=fr)
    constant(H["living"]["tv_screen_mat"].node_tree)
    # the street light behind the curtain: throws the passer-by's shadow on it
    sl = light("StreetSpot", "SPOT", V(-3.5, -6.0, 2.3), V(-3.5, -13.0, 1.9), 0.0, (1.0, 0.78, 0.5), 0.04, 70, 0.4)
    key_energy(sl, shots_span(["tv", "shut"]), 2600.0)
    # street lamps at night
    for i, (x, y, rot) in enumerate(((-12.0, -4.6, 90), (14.0, 4.6, -90), (-32.0, 4.6, -90), (36.0, -4.6, 90))):
        lo = light("Lamp%d" % i, "POINT", V(x, y, 3.65), None, 0.0, (1.0, 0.75, 0.45), 0.15)
        key_energy(lo, shots_span(["tv", "shut", "flood", "sirens", "knock"]), 260.0)
    # ---------------------------------------------------------------- the fridge: door (keyed in shots), light on
    fr_ = rig["fridge"]
    fo = F("fridge", 0.06)
    key_energy(fr_["lamp"], [(fo, F("fridge", 1.0))], 45.0)
    em = fr_["lamp_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, e in ((1, 0.0), (fo, 6.0), (F("fridge", 1.0) + 1, 0.0)):
        em.default_value = e; em.keyframe_insert("default_value", frame=fr)
    constant(fr_["lamp_mat"].node_tree)
    # ---------------------------------------------------------------- foil: a wipe up the house
    hold = {}
    inside = (HS.HX0 + 0.05, HS.HX1 - 0.05, HS.YB + 0.05, HS.YF - 0.1, -1.0, HS.EAVE - 0.05)
    for k in ("siding", "htrim", "hroof", "brick", "fdoor"):
        G.foil_wipe(M[k], hold, inside)
    for v in hold["nodes"]:
        s_ = v.outputs[0]
        for fr, z in ((1, -10.0), (F("foil", 0.0), -10.0), (F("foil", 0.04), -0.4), (F("foil", 0.88), 10.6)):
            s_.default_value = z; s_.keyframe_insert("default_value", frame=fr)
    # ---------------------------------------------------------------- floodlights click on, one by one
    order = [2, 0, 1, 3, 4, 5]
    for j, i in enumerate(order):
        froot, lenses, lamps = D["floods"][i]
        on = F("flood", 0.08 + 0.12 * j)
        for lo in lamps:
            key_energy(lo, [(on, last)], 2600.0 if len(lamps) == 1 else 1500.0)
        for ln in lenses:
            pass
    lens = M["lens"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, e in ((1, 0.0), (F("flood", 0.08), 0.0), (F("flood", 0.09), 40.0)):
        lens.default_value = e; lens.keyframe_insert("default_value", frame=fr)
    constant(M["lens"].node_tree)
    # each lens lights with its own lamp: a per-object multiplier through the object's "on" property
    for j, i in enumerate(order):
        froot, lenses, lamps = D["floods"][i]
        on = F("flood", 0.08 + 0.12 * j)
        for ln in lenses:
            ln.scale = (0.001, 0.001, 0.001); ln.keyframe_insert("scale", frame=1)
            ln.keyframe_insert("scale", frame=on - 1)
            ln.scale = (1, 1, 1); ln.keyframe_insert("scale", frame=on)
            constant(ln)
    # ---------------------------------------------------------------- sirens: beacons spin from "sirens" on
    bm_ = M["beacon"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    s0 = F("sirens", 0.05)
    for fr, e in ((1, 0.0), (s0 - 1, 0.0), (s0, 9.0)):
        bm_.default_value = e; bm_.keyframe_insert("default_value", frame=fr)
    constant(M["beacon"].node_tree)
    for i, bc in enumerate(D["beacons"]):
        sp = bc["spin"]
        ph = i * 0.9
        sp.rotation_euler = (0, 0, ph); sp.keyframe_insert("rotation_euler", frame=s0)
        sp.rotation_euler = (0, 0, ph + 2 * math.pi * 1.6 * (last - s0) / FPS); sp.keyframe_insert("rotation_euler", frame=last)
        linear(sp)
        for lo in bc["lamps"]:
            key_energy(lo, [(s0, last)], 450.0)
    # ---------------------------------------------------------------- the front hall: light round the door, knocks
    a, zb, b, zt = HS.DOOR
    gm = G.emit_mat("DoorGap", (1.0, 0.95, 0.85), 0.0)
    y = HS.YF - 0.1
    gaps = G.boxes("DoorGaps", [((a, y - 0.03, FL), (a + 0.012, y + 0.03, zt), 0), ((b - 0.012, y - 0.03, FL), (b, y + 0.03, zt), 0),
                                ((a, y - 0.03, zt - 0.01), (b, y + 0.03, zt), 0), ((a, y - 0.03, FL), (b, y + 0.03, FL + 0.008), 0)],
                   [gm], S.collection("Lights"))
    ge = gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, e in ((1, 0.0), (F("knock", 0.0), 30.0), (F("knock", 1.0) + 1, 0.0)):
        ge.default_value = e; ge.keyframe_insert("default_value", frame=fr)
    constant(gm.node_tree)
    under = light("UnderDoor", "AREA", V(0.0, HS.YF - HS.T - 0.06, FL + 0.03), V(0.0, HS.YF - 3.0, FL - 0.4), 0.0, (1.0, 0.93, 0.8), (0.95, 0.03))
    key_energy(under, shots_span(["knock"]), 60.0)
    hall_fill = light("HallMoon", "AREA", V(1.1, -18.6, 2.9), V(0.4, -14.5, 1.2), 0.0, (0.55, 0.65, 1.0), 1.2)
    key_energy(hall_fill, shots_span(["knock"]), 25.0)
    hinge = H["door_hinge"]
    hinge.rotation_euler = (0, 0, 0); hinge.keyframe_insert("rotation_euler", frame=1)
    for u in (0.5, 0.58, 0.66):
        k0 = F("knock", u)
        for dt, ang in ((0, 0.0), (1, 0.7), (3, -0.15), (5, 0.0)):
            hinge.rotation_euler = (0, 0, math.radians(ang)); hinge.keyframe_insert("rotation_euler", frame=k0 + dt)
    rig["knock_frames"] = [F("knock", u) for u in (0.5, 0.58, 0.66)]
    # ---------------------------------------------------------------- the drone: up the chimney; hovering at the end
    root, parts, eye = D["drone"]
    ft = H["flue_top"]
    root.rotation_mode = "XYZ"
    for fr, loc, yaw in [(1, ft + V(0, 0, -0.5), 90.0)] + [(F("drone", u), ft + d, yw) for u, d, yw in DRONE_UP]:
        root.location = loc; root.keyframe_insert("location", frame=fr)
        root.rotation_euler = (0, 0, math.radians(yaw)); root.keyframe_insert("rotation_euler", frame=fr)
    hv = V(0.9, -8.4, 6.3)
    for k in range(0, 8):
        fr = F("house", k / 7)
        root.location = hv + V(0.06 * math.sin(k * 1.7), 0.05 * math.cos(k * 1.3), 0.07 * math.sin(k * 2.1))
        root.keyframe_insert("location", frame=fr)
        root.rotation_euler = (math.radians(2 * math.sin(k)), math.radians(2 * math.cos(k)), math.radians(90)); root.keyframe_insert("rotation_euler", frame=fr)
    # soot puffs out of the flue as it comes up
    sm = M["soot"].node_tree.nodes["SootK"].inputs[1]
    for fr, d in ((1, 0.0), (F("drone", 0.16), 0.0), (F("drone", 0.3), 3.0), (F("drone", 1.0), 0.6)):
        sm.default_value = d; sm.keyframe_insert("default_value", frame=fr)
    for i, o in enumerate(D["soot"]):
        p0 = o.location.copy()
        dr = V(*o["drift"]); r = o["r"]
        for fr, k in ((F("drone", 0.16), 0.0), (F("drone", 0.3 + 0.02 * i), 0.45), (F("drone", 1.0), 1.0)):
            o.location = p0 + dr * k * 1.4 + V(0, 0, 0.6 * k); o.keyframe_insert("location", frame=fr)
            s_ = r * (0.3 + 1.5 * k); o.scale = (s_, s_, s_); o.keyframe_insert("scale", frame=fr)


def fills(rig):
    """Soft fill lights for faces in the interiors and close-ups, on only during their shot and never
    seen by the camera."""
    up = V(0, 0, 0.05)
    spec = {
        "shut": [(rig.get("shut_face", V(-3.5, -13.95, 1.62)) + V(1.4, -0.6, 0.3), rig.get("shut_face", V(-3.5, -13.95, 1.62)), 6.0, 0.8, (0.6, 0.72, 1.0))],
        "fridge": [(V(-5.2, -19.5, 1.9), rig.get("fridge_face", V(-5.25, -20.5, 1.62)), 10.0, 0.5, (1.0, 0.97, 0.92))],
        "knock": [(rig.get("stair_face", V(1.25, -15.6, 2.85)) + V(-0.3, 1.4, -0.3), rig.get("stair_face", V(1.25, -15.6, 2.85)), 6.0, 0.6, (1.0, 0.93, 0.82))],
        "tv": [(V(-2.2, -14.9, 2.4), rig.get("tv_face", V(-2.45, -16.45, 1.6)), 3.0, 0.8, (0.6, 0.72, 1.0))],
    }
    for shot, items in spec.items():
        for i, (loc, tgt, e, size, col) in enumerate(items):
            o = light("Fill_%s%d" % (shot, i), "AREA", loc, tgt + up, 0.0, col, size)
            key_energy(o, shots_span([shot]), e)


# ============================================================================= render
def bloom(sc, strength=0.16):
    ng = bpy.data.node_groups.new("Glow", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = 1.4
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = 0.25
    ng.links.new(rl.outputs["Image"], g.inputs["Image"]); ng.links.new(g.outputs["Image"], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.compositor_device = "CPU"


def render_settings(w_, h_, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 10; sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_indirect = 6.0; sc.cycles.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w_, h_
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
        tests = {}
        for a in args or NAMES:
            if "@" in a:
                spec, lo, lk, ln = a.split("@")
                n_, u = spec.split(":")
                fr = F(n_, float(u))
                frames.append((fr, "test_%s_%s" % (n_, "_".join(lo.split(",")))))
                tests[len(frames) - 1] = (n_, Vector(eval(lo)), Vector(eval(lk)), float(ln))
            elif a.isdigit():
                frames.append((int(a), a))
            elif ":" in a:
                n_, u = a.split(":"); frames.append((F(n_, float(u)), a.replace(":", "_")))
            else:
                frames.append((F(a, 0.5), a))
        for i, (fr, tag) in enumerate(frames):
            sc.frame_set(fr)
            mk, keep = None, None
            if i in tests:
                n_, lo, lk, ln = tests[i]
                cd = bpy.data.cameras.new("TestCam%d" % i); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
                cd.clip_start = 0.01; cd.clip_end = 800; cd.lens = ln
                tc = bpy.data.objects.new("TestCam%d" % i, cd); sc.collection.objects.link(tc)
                tc.location = lo; tc.rotation_euler = (lk - lo).to_track_quat("-Z", "Y").to_euler()
                mk = next(m for m in sc.timeline_markers if m.name == n_); keep = mk.camera; mk.camera = tc; sc.camera = tc
            sc.render.filepath = os.path.join(out, f"{fr:04d}_{tag}.png")
            bpy.ops.render.render(write_still=True)
            if mk:
                mk.camera = keep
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "outside.blend"))
    print("done")


if __name__ == "__main__":
    main()
