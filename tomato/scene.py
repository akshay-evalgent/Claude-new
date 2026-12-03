"""Build the tomato-thief short in Blender and render it.

  python3 -I scene.py stills <shot|shot:u|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                              low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                          final frames
  python3 -I scene.py save                                                     write tomato.blend
(NOCAST=1 skips the characters, for quick set checks.) The night-camera shots ("footage", "you")
are graded afterwards by postfx.py.
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand")]
import numpy as np
import bpy
from mathutils import Vector, Matrix

import sets as S
import timeline as T
from timeline import FPS, SHOTS, SHOT, END, f
import yard as Y
import defend as DF
import plants as PL

SCRATCH = os.environ["QS_SCRATCH"]
NAMES = [n for n, *_ in SHOTS]
EXPOSURE = {"night": 1.2, "morning": 0.3, "day": 0.0, "dusk": 0.0, "ir": 0.4}
HDRI = {"day": ("kloofendal_48d_partly_cloudy_puresky", 1.0), "morning": ("qwantani_morning_puresky", 0.9),
        "dusk": ("qwantani_dusk_2_puresky", 0.9), "night": ("kloppenheim_02_puresky", 0.22)}
# key sun per view: azimuth (deg from +X toward +Y, where the light comes from), elevation, energy, colour
SUN = {"day": (-62.0, 52.0, 3.8, (1.0, 0.93, 0.83)), "morning": (158.0, 17.0, 3.4, (1.0, 0.8, 0.58)),
       "dusk": (150.0, 7.0, 1.4, (1.0, 0.58, 0.32))}
SHOT_SUN = {}


def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return a + int(round((b - a) * u))


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


def fcurves(idb):
    return DF._fcurves(idb)


def constant(idb, prefix=None):
    for fc in fcurves(idb):
        if prefix is None or fc.data_path.startswith(prefix):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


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
        if k in SUN:
            rot = SUN[k][0] - _tame(img)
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
    _aim(moon, 65.0, 42.0)
    return w_, facs, bgs, sun, moon


def ir_lamps(rig):
    """The cameras' infrared illuminators (white here; the footage is graded to mono in post)."""
    out = []
    for key, look in (("cam1_eye", "cam1_look"), ("cam2_eye", "cam2_look")):
        lo = bpy.data.objects.new("IR_" + key, bpy.data.lights.new("IR_" + key, "SPOT")); S.link(lo)
        lo.data.spot_size = math.radians(110); lo.data.spot_blend = 0.6; lo.data.shadow_soft_size = 0.12
        lo.location = rig[key] + V(0, 0, 0.06)
        lo.rotation_euler = (rig[look] - lo.location).to_track_quat("-Z", "Y").to_euler()
        out.append(lo)
    return out


# ============================================================================= hero tomatoes
def hero(name, plant, node, d, coll, ripe="red", r=0.045, seed=0, drop=0.13, reach=0.3, bite_yaw=None):
    """An extra tomato on its own truss off `plant`'s main stem at `node`, hanging out along d. The
    truss is a curve hooked to the fruit's pivot (at the fruit's top), so you can pull the fruit away
    and it springs back. Returns {pivot, pivot_rest, centre, intact, bitten, objs}."""
    pts = PL.STEMS[plant]
    P = pts[node].copy()
    d = Vector(d); d.z = 0; d.normalize()
    cen = P + d * reach + V(0, 0, -drop)
    top = cen + V(0, 0, r * 0.94)
    cu = bpy.data.curves.new(name + "Truss", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.0034; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    cp = [P, P + d * (reach * 0.45) + V(0, 0, 0.02), P + d * (reach * 0.8) + V(0, 0, 0.0), top + V(0, 0, 0.012), top]
    sp.points.add(len(cp) - 1)
    for i, p in enumerate(cp):
        sp.points[i].co = (p.x, p.y, p.z, 1.0)
    cu.materials.append(PL.stem_material())
    st = S.new_obj(name + "Truss", cu, coll)
    piv = bpy.data.objects.new(name + "Pivot", None); S.link(piv, coll); piv.location = top
    bpy.context.view_layer.update()
    for idx, strength in ((4, 1.0), (3, 1.0), (2, 0.45)):
        hk = st.modifiers.new("hook%d" % idx, "HOOK"); hk.object = piv
        hk.vertex_indices_set([idx]); hk.strength = strength
        hk.center = top; hk.matrix_inverse = piv.matrix_world.inverted()
    fd = {"loc": cen, "r": r, "ripe": ripe, "seed": seed, "yaw": 0.0}
    yaw = math.atan2(d.y, d.x)
    objs = {}
    for k, bit in (("intact", False), ("bitten", True)):
        o = PL.fruit_object(fd, coll, name + ("Bit" if bit else ""), bitten=bit, bite_seed=seed)
        o.parent = piv; o.location = (0, 0, -r * 0.94)
        o.rotation_euler = (0, 0, math.radians(bite_yaw) if (bit and bite_yaw is not None) else yaw)
        objs[k] = o
    return {"pivot": piv, "pivot_rest": top.copy(), "centre": cen, "intact": objs["intact"], "bitten": objs["bitten"],
            "truss": st, "fd": fd, "bite_at": None}


# ============================================================================= build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = Y.build_all()
    M = R["M"]
    D = DF.build_all(M, F)
    gcoll = S.collection("Garden")
    for i, fr in enumerate(R["fruits"]):
        for j, fd in enumerate(fr):
            PL.fruit_object(fd, gcoll, "Fr%d_%d" % (i, j))
    # hero tomatoes: plants are Tomato<bed><k>, bed 0 on the left (x < 0)
    HA = hero("HeroA", "Tomato00", 10, (1.0, 0.05, 0), gcoll, "red", 0.046, 1, bite_yaw=10.0)
    HB = hero("HeroB", "Tomato10", 10, (-1.0, 0.0, 0), gcoll, "red2", 0.044, 2, bite_yaw=-112.0)
    HC = hero("HeroC", "Tomato01", 11, (1.0, -0.15, 0), gcoll, "red", 0.045, 3, bite_yaw=70.0)
    HD = hero("HeroD", "Tomato00", 12, (1.0, 0.3, 0), gcoll, "red", 0.044, 4, drop=0.12, reach=0.3)
    rig = {"R": R, "M": M, "D": D, "HA": HA, "HB": HB, "HC": HC, "HD": HD, "fcurves": fcurves}
    swaps = {}

    def swap(H, fr):
        swaps[H["intact"].name] = (H, fr)
    rig["swap"] = swap
    # ---------------------------------------------------------------- props
    import cast as CA
    pc = S.collection("Props")
    rig["mug"], _ = CA.mug(pc, "Mug", (0.82, 0.78, 0.68))
    rig["mug2"], _ = CA.mug(pc, "Mug2", (0.12, 0.3, 0.5))
    rig["hammer"], _ = CA.tool("cross_pein_hammer", pc)
    rig["spade"], _ = CA.tool("rusted_spade_01", pc)
    tbl = Y.model("outdoor_table_chair_set_01", pc, (-3.0, -6.2, 0.02), 0.0, 1.0)
    bpy.context.view_layer.update()
    chair = next(o for o in tbl.children_recursive if o.name.endswith("chair_01"))
    cv = [chair.matrix_world @ v.co for v in chair.data.vertices]
    cxy = sum((Vector((p.x, p.y, 0)) for p in cv), Vector()) / len(cv)
    nm3 = chair.matrix_world.to_3x3()
    ups = [(chair.matrix_world @ p.center).z for p in chair.data.polygons if (nm3 @ p.normal).normalized().z > 0.9
           and 0.3 < (chair.matrix_world @ p.center).z < 0.62]
    seat_z = max(ups) if ups else 0.47
    tab = next(o for o in tbl.children_recursive if o.name.endswith("table"))
    table_top = max((tab.matrix_world @ v.co).z for v in tab.data.vertices)
    rig["seat"] = Vector((cxy.x, cxy.y + 0.06, seat_z + 0.09))
    rig["table_top"] = table_top
    lap, lap_parts = CA.laptop(pc)
    lap.location = (cxy.x + 0.0, -6.12, table_top + 0.001)
    rig["laptop"] = lap
    # the ladder (camera shot): steps towards you, its top towards the light post
    post = V(Y.FX + 0.1, Y.FY0 - 0.1, 0.0)
    stand0 = V(1.92, -0.66, 0.0)
    dirp = (post - stand0); dirp.z = 0; dirp.normalize()
    lad = Y.model("wooden_ladder", pc, (0, 0, 0), 0.0, 1.0)
    bpy.context.view_layer.update()
    steps = next(o for o in lad.children_recursive if o.type == "MESH" and "steps" in o.name.lower())
    tops = sorted({round((steps.matrix_world @ p.center).z, 2) for p in steps.data.polygons if p.normal.z > 0.95 and (steps.matrix_world @ p.center).z > 0.2})
    step_z = min(tops, key=lambda z: abs(z - 0.85)) if tops else 0.85
    xs = [(steps.matrix_world @ p.center).x for p in steps.data.polygons if p.normal.z > 0.95 and abs((steps.matrix_world @ p.center).z - step_z) < 0.02]
    step_x = sum(xs) / len(xs) if xs else -0.16
    lad.rotation_euler = (0, 0, math.atan2(dirp.y, dirp.x))
    lad.location = stand0 - dirp * step_x
    rig["ladder"] = lad
    rig["ladder_stand"] = V(stand0.x, stand0.y, step_z)
    # the tomato you pick up for "anyway", and the one in your pocket
    rig["anyway_fruit"] = PL.fruit_object(dict(HA["fd"], loc=Vector()), pc, "AnywayFruit", bitten=True, bite_seed=5)
    # ---------------------------------------------------------------- anchors for cameras and staging
    rig["cam1_at"] = DF.CAM1_AT
    piv1 = D["cam1"][1]
    bpy.context.view_layer.update()
    rig["cam1_eye"] = piv1.matrix_world @ Vector((0, -0.52, 0.05))
    rig["cam1_look"] = DF.CAM1_LOOK.copy()
    piv2 = D["cam2"][1]
    rig["cam2_eye"] = piv2.matrix_world @ Vector((0, -0.52, 0.05))
    rig["cam2_look"] = V(-0.4, -0.2, 1.35)
    lamp = D["light"]
    rig["lamp_head"] = lamp.matrix_world @ Vector((0, 0, 2.4))
    stage(rig)
    # ---------------------------------------------------------------- cast, performance, cameras
    import shots
    if not os.environ.get("NOCAST"):
        day, night = CA.build()
        rig["day"], rig["night"] = shots.Actor(day), shots.Actor(night)
        rig["day"].parts_all, rig["night"].parts_all = day["parts"], night["parts"]
        # the half-eaten tomato in your pocket (rides the chest), and the one you pull out
        mouth, n_ = night["pocket_mouth"], night["pocket_n"]
        fdp = dict(HA["fd"], loc=Vector())
        pt = CA.half_eaten(fdp, pc, "PocketTomato")
        pt.location = mouth + n_ * 0.014 + V(0, 0, -0.022)
        pt.rotation_euler = (0.25, math.radians(-90), math.radians(-10))     # bite up, the skin facing out
        CA._parent_keep(pt, night["arm"], "mixamorig:Spine2")
        held = CA.half_eaten(fdp, pc, "HeldTomato")
        held.rotation_euler = (0.25, 0.0, math.radians(70))                  # the bite towards the camera
        rig["pocket_tomato"], rig["held_tomato"] = pt, held
        shots.perform(rig)
        want = rig["want"]
        want(rig["day"].parts_all, ["fence", "moat", "vault", "camera"])
        want(rig["night"].parts_all, ["grab", "find", "anyway", "morning", "footage", "you", "gag"])
        pf = rig["pull_frame"]
        DF.key_vis([pt], [(F("gag", 0.0), pf - 1)])
        DF.key_vis([held], [(pf, F("gag", 1.0))])
    for H, fr in swaps.values():
        DF.key_vis([H["intact"]], [(1, fr - 1)])
        DF.key_vis([H["bitten"]], [(fr, f(END) + 10)])
    finish_vis(rig)
    clear_sightlines(rig)
    shots.cameras(rig)
    # ---------------------------------------------------------------- light per view
    w_, facs, bgs, sun, moon = lighting(sc)
    irl = ir_lamps(rig)
    order = list(HDRI)
    flood = D["flood"]

    def view_keys(fr, v):
        cur = "night" if v == "ir" else v
        for k, sock in facs.items():
            sock.default_value = 1.0 if k == cur else 0.0
            sock.keyframe_insert("default_value", frame=fr)
        bg = bgs["night"]
        bg.inputs["Strength"].default_value = 0.06 if v == "ir" else HDRI["night"][1]
        bg.inputs["Strength"].keyframe_insert("default_value", frame=fr)
        if v in SUN:
            az, el, e, col = SUN[v]
            _aim(sun, az, el); sun.data.energy = e; sun.data.color = col
        else:
            sun.data.energy = 0.0
        sun.keyframe_insert("rotation_euler", frame=fr)
        sun.data.keyframe_insert("energy", frame=fr); sun.data.keyframe_insert("color", frame=fr)
        moon.data.energy = {"night": 0.7, "ir": 0.03}.get(v, 0.0); moon.data.keyframe_insert("energy", frame=fr)
        for lo, en in zip(irl, (340.0, 190.0)):
            lo.data.energy = en if v == "ir" else 0.0; lo.data.keyframe_insert("energy", frame=fr)
        sc.view_settings.exposure = EXPOSURE[v]
        sc.view_settings.keyframe_insert("exposure", frame=fr)

    for name, t0, t1, v in SHOTS:
        view_keys(f(t0), v)
    fills(rig)
    # the bitten tomato turns its bite to each shot's camera (across the cut nobody can tell)
    bA = HA["bitten"]
    for fr, yaw in ((1, 10.0), (F("find", 0.0), 150.0)):
        bA.rotation_euler = (0, 0, math.radians(yaw)); bA.keyframe_insert("rotation_euler", frame=fr)
    constant(bA)
    # the motion light clicks on
    lens = D["lens"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, on in ((1, 0.0), (F("lights", 0.3), 1.0), (F("lights", 1.0) + 1, 0.0)):
        flood.data.energy = 650.0 * on; flood.data.keyframe_insert("energy", frame=fr)
        lens.default_value = 4.0 * on; lens.keyframe_insert("default_value", frame=fr)
    for idb in [sun, sun.data, moon.data, sc, flood.data, w_.node_tree, D["lens"].node_tree] + [lo.data for lo in irl]:
        constant(idb)
    sc.frame_start, sc.frame_end = 1, f(END) - 1
    sc.render.fps = FPS
    return rig


def fills(rig):
    """Soft fill lights for the close-ups whose faces fall in the plants' (or the house's) shade; each is
    on only during its shot and never seen by the camera."""
    import shots as SH
    up = V(0, 0, 0.12)
    ff = rig.get("find_face", V(-0.39, -0.43, 1.38)) + up
    fm = rig.get("morning_face", V(-0.38, 0.6, 1.38)) + up
    fg = rig.get("gag_face", V(-2.97, -6.58, 1.2)) + up * 0.5
    lad = rig["ladder_stand"] + V(0, 0, 1.55)
    lap = rig["laptop"].location

    def toward(face, cam, dist, lift):
        d = cam - face; d.z = 0; d.normalize()
        return face + d * dist + V(0, 0, lift)
    spec = {
        "find": [(toward(ff, SH.FIND_CAM, 1.2, 0.5), ff, 60.0, 1.4, (1.0, 0.9, 0.78))],
        "morning": [(toward(fm, SH.MORNING_CAM[0], 1.2, 0.5), fm, 60.0, 1.4, (1.0, 0.9, 0.78))],
        "anyway": [(V(0.4, 1.6, 2.0), V(0.0, 0.44, 1.5), 45.0, 1.4, (1.0, 0.9, 0.78))],
        "camera": [(V(3.3, -1.8, 3.0), lad, 70.0, 1.2, (1.0, 0.78, 0.6))],
        "gag": [(V(lap.x, lap.y - 0.05, lap.z + 0.2), fg, 6.0, 0.3, (0.7, 0.82, 1.0)),
                (V(-2.55, -5.5, 1.9), fg, 12.0, 1.2, (1.0, 0.88, 0.74))],
        "still": [(V(0.4, -1.0, 1.3), rig["HB"]["centre"], 12.0, 0.8, (1.0, 0.9, 0.78))],
    }
    for shot, items in spec.items():
        for i, (loc, tgt, e, size, col) in enumerate(items):
            ld = bpy.data.lights.new("Fill_%s%d" % (shot, i), "AREA"); ld.shape = "DISK"; ld.size = size; ld.color = col
            o = bpy.data.objects.new(ld.name, ld); S.link(o)
            o.location = loc; o.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
            o.visible_camera = False
            for fr, en in ((1, 0.0), (F(shot, 0.0), e), (F(shot, 1.0) + 1, 0.0)):
                ld.energy = en; ld.keyframe_insert("energy", frame=fr)
            constant(ld)


def clear_sightlines(rig):
    """Open the bushes along the close shots' lines of sight (leaflets only; stems and fruit stay)."""
    import shots as SH
    HA, HB, HC, HD = (rig[k]["centre"] for k in ("HA", "HB", "HC", "HD"))
    face_find = rig.get("find_face", V(-0.26, -0.5, 1.55))
    face_you = rig.get("you_face", V(-0.4, -0.12, 1.62))
    face_find = face_find + V(0, 0, 0.12)
    face_mn = rig.get("morning_face", V(-0.38, 0.6, 1.38)) + V(0, 0, 0.12)
    m0, m1 = SH.MORNING_CAM
    fnd = [(SH.FIND_CAM, face_find), (SH.FIND_CAM, HA), (SH.FIND_CAM, HA * 0.5 + face_find * 0.5)]
    mrn = [(m0, face_mn), (m1, face_mn), (m0, HC), (m1, HC), (m0, HC * 0.5 + face_mn * 0.5)]
    jobs = {
        "Tomato00": ([(V(-0.42, -0.72, 0.96), HA), (V(-0.47, -0.64, 0.94), HA), (rig["cam2_eye"], face_you), (rig["cam1_eye"], HD)] + fnd,
                     [(SH.FIND_CAM, 0.26)]),
        "Tomato10": ([(SH.STILL_CAM, HB), (SH.STILL_CAM + V(0, 0.16, 0), HB)], []),
        "Tomato01": (fnd + mrn, [(m0, 0.25), (m1, 0.25)]),
        "Tomato02": (mrn, [(m0, 0.3), (m1, 0.3)]),
    }
    for name, (segs, sph) in jobs.items():
        o = bpy.data.objects[name]
        PL.clear_view(o, segs, 0.09, sph)
    # plain fruit that would sit in those lines too
    allsegs = [s_ for segs, _ in jobs.values() for s_ in segs]
    for o in [o for o in bpy.data.objects if o.name.startswith("Fr")]:
        p = o.location
        for a, b in allsegs:
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared)))
            if (a + ab * t - p).length < 0.1 and t < 0.92:
                o.hide_render = True
                break


# ============================================================================= staging
def stage(rig):
    """What is where in each shot."""
    VIS = {}
    D, R = rig["D"], rig["R"]

    def want(objs, shots_):
        for o in objs:
            VIS[o] = VIS.get(o, set(NAMES)) & set(shots_)

    def from_(n):
        return NAMES[NAMES.index(n):]

    def tree(root):
        return [root] + list(root.children_recursive)
    rig["want"] = want
    # ---------------------------------------------------------------- fence and gate (gate pops in last)
    hinge, parts = D["gate"], D["gate_parts"]
    posts = [o for o in bpy.data.objects if o.name.startswith("GatePost")]
    ga = F("fence", 0.6)
    for o in [hinge] + posts:
        o.scale = (1, 1, 0.001); o.keyframe_insert("scale", frame=ga)
        o.scale = (1, 1, 1.08); o.keyframe_insert("scale", frame=ga + 3)
        o.scale = (1, 1, 1.0); o.keyframe_insert("scale", frame=ga + 5)
    want(parts + posts, from_("fence"))
    # the sleepwalker pushes the gate open
    hinge.rotation_euler = (0, 0, 0); hinge.keyframe_insert("rotation_euler", frame=F("footage", 0.04))
    hinge.rotation_euler = (0, 0, math.radians(80)); hinge.keyframe_insert("rotation_euler", frame=F("footage", 0.22))
    # ---------------------------------------------------------------- scarecrow drops in
    scr = D["scarecrow"]
    want(tree(scr), from_("scarecrow"))
    s0 = F("scarecrow", 0.0)
    base = scr.location.copy()
    for k, (u, dz, rx) in enumerate(((0.0, 2.6, 0), (0.22, 0.0, 0), (0.3, 0.04, 7), (0.37, 0.0, -5), (0.47, 0.0, 3), (0.58, 0.0, -1.5), (0.7, 0.0, 0))):
        fr = F("scarecrow", u)
        scr.location = base + V(0, 0, dz); scr.keyframe_insert("location", frame=fr)
        scr.rotation_euler = (math.radians(rx), math.radians(-rx * 0.5), 0); scr.keyframe_insert("rotation_euler", frame=fr)
    for fc in fcurves(scr):
        if fc.data_path == "location":
            for kp in fc.keyframe_points[:2]:
                kp.interpolation = "QUAD"; kp.easing = "EASE_IN"
    # ---------------------------------------------------------------- motion light, sprinklers
    want(tree(D["light"]), from_("lights"))
    # the lamp head would fill the frame of the close shot of the camera going up on the same post
    want([o for o in tree(D["light"]) if not o.name.startswith(("LightPost", "FloodSpot", "MotionLight"))],
         [n for n in NAMES if n != "camera"])
    for root, spray, md in D["sprinklers"]:
        want([o for o in tree(root) if o is not spray], from_("sprinklers"))
        want([spray], ["sprinklers"])
    # ---------------------------------------------------------------- moat: the lawn over it is dug away, then it fills
    G = R["ground"]
    lids = G["lids"]
    a, b = F("moat", 0.06), F("moat", 0.66)
    for i, lid in enumerate(lids):
        fr = int(a + (b - a) * i / (len(lids) - 1))
        lid.scale = (1, 1, 1); lid.keyframe_insert("scale", frame=fr)
        lid.scale = (0.001, 0.001, 1); lid.keyframe_insert("scale", frame=fr + 3)
    want(lids, NAMES[:NAMES.index("moat") + 1])
    wat = G["water"]
    for fr, z in ((1, -Y.MOAT_D + 0.02), (F("moat", 0.5), -Y.MOAT_D + 0.02), (F("moat", 0.95), Y.WATER_Z)):
        wat.location.z = z; wat.keyframe_insert("location", frame=fr)
    # ---------------------------------------------------------------- wall, bridge, vault
    want([D["bridge"]], from_("wall"))
    want([D["portal"]] + D["portal_parts"] + [D["door"], D["wheel"]], from_("vault"))
    vh, wh = D["vault"], D["wheel"]
    for fr, ang in ((1, 100.0), (F("vault", 0.04), 100.0), (F("vault", 0.36), 0.0), (F("vault", 0.4), 1.2), (F("vault", 0.44), 0.0),
                    (F("morning", 0.0) - 1, 0.0), (F("morning", 0.0), 100.0)):
        vh.rotation_euler = (0, 0, math.radians(ang)); vh.keyframe_insert("rotation_euler", frame=fr)
    for fc in fcurves(vh):
        for kp in fc.keyframe_points:
            if kp.co.x == F("vault", 0.04):
                kp.interpolation = "QUAD"; kp.easing = "EASE_IN"
    for fr, ang in ((1, 0.0), (F("vault", 0.5), 0.0), (F("vault", 0.95), 540.0)):
        wh.rotation_euler = (0, math.radians(ang), 0); wh.keyframe_insert("rotation_euler", frame=fr)
    scr_m = rig["M"]["led_green"]
    em = scr_m.node_tree.nodes["Principled BSDF"]
    for fr, col in ((1, (0.1, 1.0, 0.25)), (F("vault", 0.8), (1.0, 0.04, 0.02))):
        em.inputs["Emission Color"].default_value = (*col, 1); em.inputs["Emission Color"].keyframe_insert("default_value", frame=fr)
        em.inputs["Base Color"].default_value = (*col, 1); em.inputs["Base Color"].keyframe_insert("default_value", frame=fr)
    constant(scr_m.node_tree)
    # ---------------------------------------------------------------- lasers
    L = D["lasers"]
    la = F("lasers", 0.05)
    lb = F("lasers", 0.6)
    for i, (beams, ems) in enumerate(L):
        want(ems, from_("lasers"))
        on = int(la + (lb - la) * i / max(1, len(L) - 1))
        DF.key_vis(beams, [(on, F("lasers", 1.0))])
    # ---------------------------------------------------------------- security cameras
    root1, piv1, led1 = D["cam1"]
    root2, piv2, led2 = D["cam2"]
    want([o for o in tree(root1) if o is not led1], from_("camera"))
    want([o for o in tree(root2) if o is not led2], from_("camera"))
    DF.key_vis([led1], [(F("camera", 0.62), f(END) + 10)])
    DF.key_vis([led2], [(F("camera", 0.62), f(END) + 10)])
    q0 = piv1.rotation_quaternion.copy()
    from mathutils import Quaternion
    for fr, ang in ((F("camera", 0.0), -14.0), (F("camera", 0.3), -6.0), (F("camera", 0.55), 0.0)):
        piv1.rotation_quaternion = Quaternion((0, 0, 1), math.radians(ang)) @ q0; piv1.keyframe_insert("rotation_quaternion", frame=fr)
    # ---------------------------------------------------------------- props
    want(tree(rig["mug"]), ["find"])
    want(tree(rig["mug2"]), ["morning"])
    want(tree(rig["hammer"]), ["fence"])
    want(tree(rig["spade"]), ["moat"])
    want(tree(rig["ladder"]), ["camera"])
    want(tree(rig["laptop"]), ["gag"])
    want([rig["anyway_fruit"]], ["anyway"])
    # cages right by a close-up's lens are left out of that shot
    import shots as SH
    for c_ in R["cages"]:
        for shot, cam in (("morning", SH.MORNING_CAM[0]), ("find", SH.FIND_CAM)):
            if (c_.location.to_2d() - cam.to_2d()).length < 0.45:
                want([c_], [n for n in NAMES if n != shot])
    # the bites people find each morning
    rig["swap"](rig["HB"], F("still", 0.0))
    rig["swap"](rig["HC"], F("morning", 0.0))
    rig["VIS"] = VIS


def finish_vis(rig):
    VIS = rig["VIS"]
    for o, ok in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in ok
            o.keyframe_insert("hide_render", frame=f(t0))
        constant(o, "hide_render")


# ============================================================================= render
def bloom(sc, strength=0.14):
    ng = bpy.data.node_groups.new("Glow", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = 1.4
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = 0.2
    ng.links.new(rl.outputs["Image"], g.inputs["Image"]); ng.links.new(g.outputs["Image"], go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.compositor_device = "CPU"


def render_settings(w_, h_, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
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
                cd.clip_start = 0.01; cd.clip_end = 600; cd.lens = ln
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
    elif mode == "probe":
        bpy.context.view_layer.update()
        for k, v in sorted(rig.items()):
            if isinstance(v, Vector):
                print("PROBE", k, tuple(round(c, 3) for c in v))
            elif isinstance(v, dict) and "centre" in v:
                print("PROBE", k, tuple(round(c, 3) for c in v["centre"]))
        for nm in args:
            o = bpy.data.objects.get(nm)
            if o:
                print("PROBE obj", nm, tuple(round(c, 3) for c in o.matrix_world.translation))
        for nm in ("Sprinkler1", "Sprinkler2", "Scarecrow", "SecCam1", "SecCam2"):
            o = bpy.data.objects.get(nm)
            if o:
                print("PROBE obj", nm, tuple(round(c, 3) for c in o.matrix_world.translation))
    elif mode == "save":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "tomato.blend"))
    print("done")


if __name__ == "__main__":
    main()
