"""Build the parking-spot short in Blender and render it.

  python3 -I scene.py stills <shot|frame> ... [--res W H --samples N]   check frames
  python3 -I scene.py preview W H SAMPLES [STEP]                        low-res timing preview
  python3 -I scene.py render W H SAMPLES [START END]                    final frames
  python3 -I scene.py save                                               write dibs.blend
(NOCAST=1 skips the two characters, for quick set checks.)
"""
import importlib.util, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lightning"), os.path.join(HERE, "..", "quicksand")]
import numpy as np
import bpy
from mathutils import Vector, Matrix

import sets as S
import storm as ST
import timeline as T
from timeline import FPS, SHOTS, SHOT, END, f, s, w, word, MELT
import city as C
import fort as FT

SCRATCH = os.environ["QS_SCRATCH"]
EXPOSURE = {"overcast": 0.15, "night": 0.9, "sunny": 0.0, "timelapse": 0.1, "spring": 0.0}
SHOT_EXPOSURE = {}
HDRI = {"overcast": ("kloofendal_overcast_puresky", 1.0), "sunny": ("syferfontein_18d_clear_puresky", 1.0),
        "night": ("kloppenheim_02_puresky", 0.35), "spring": ("qwantani_morning_puresky", 1.0)}
SUN_AZ = {"sunny": -35.0, "spring": -25.0}     # where the key sun comes from (deg from +X toward +Y): down the street
SUN_EL = {"sunny": 30.0, "spring": 34.0}


def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return a + int(round((b - a) * u))


def fcurves(idb):
    return ST._fcurves(idb.animation_data.action) if idb.animation_data and idb.animation_data.action else []


def constant(idb, prefix=None):
    for fc in fcurves(idb):
        if prefix is None or fc.data_path.startswith(prefix):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


# ============================================================================= sky, sun, lamps
def _tame(img, cap=40.0):
    """Clamp an HDRI's sun so the sun lamp does the hard light; return the sun's azimuth/elevation."""
    w_, h_ = img.size
    px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px)
    px = px.reshape(h_, w_, 4)
    lum = px[:, :, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    yy, xx = np.unravel_index(np.argmax(lum), lum.shape)
    az = math.degrees(math.pi - 2 * math.pi * ((xx + 0.5) / w_ - 0.5))
    el = math.degrees(math.pi * ((yy + 0.5) / h_ - 0.5))
    k = np.minimum(1.0, cap / np.maximum(lum, 1e-6))
    px[:, :, :3] *= k[:, :, None]
    img.pixels.foreach_set(px.ravel()); img.pack()
    return az, el


def lighting(sc):
    w_ = bpy.data.worlds.new("Sky"); sc.world = w_; w_.use_nodes = True
    nt = w_.node_tree
    out = nt.nodes["World Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    prev, facs, suns = None, {}, {}
    for k, (hdri, strength) in HDRI.items():
        img = bpy.data.images.load(os.path.join(C.A, "hdri", hdri + ".hdr"), check_existing=True)
        rot = 0.0
        if k in SUN_AZ:
            az, el = _tame(img)
            rot = SUN_AZ[k] - az
            suns[k] = el
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = img
        nt.links.new(mp.outputs[0], env.inputs["Vector"])
        bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        if prev is None:
            prev = bg.outputs[0]; continue
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(prev, mix.inputs[1]); nt.links.new(bg.outputs[0], mix.inputs[2])
        prev = mix.outputs[0]; facs[k] = mix.inputs[0]
    nt.links.new(prev, out.inputs["Surface"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.angle = math.radians(1.0)
    moon = bpy.data.objects.new("Moon", bpy.data.lights.new("Moon", "SUN")); S.link(moon)
    moon.data.color = (0.55, 0.65, 1.0); moon.data.angle = math.radians(1.5)
    _aim(moon, -120.0, 35.0)
    return w_, facs, sun, moon, suns


def _aim(o, az, el):
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def street_lamps(M):
    """City street lamps (Poly Haven) with a warm point light in each head, on only at night."""
    coll = S.collection("Lamps")
    out = []
    for x, sg in C.LAMPS:
        r = C.model("street_lamp_02", coll, (x, sg * 5.75, C.CURB_Z), 90 if sg > 0 else -90, 1.0)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in r.children_recursive if o.type == "MESH" for c in o.bound_box]
        top = max(p.z for p in pts)
        head = max(pts, key=lambda p: p.z + 0.4 * (-(p.y - sg * 5.75) * sg))
        lo = bpy.data.objects.new(f"LampLight{x}", bpy.data.lights.new(f"LampLight{x}", "POINT")); S.link(lo, coll)
        lo.data.color = (1.0, 0.72, 0.42); lo.data.shadow_soft_size = 0.15
        lo.location = (head.x, head.y, top - 0.35)
        out.append((r, lo))
    return out


# ============================================================================= cast
OUT_YOU = [("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.2, 0.13, 0.08), 0.0),
           ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.1, 0.1, 0.12), 0.012),
           ("shirts01/clothes/toigo_fisherman_sweater", "toigo_fisherman_sweater", (0.05, 0.09, 0.24), 0.008)]
OUT_STR = [("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.12, 0.1, 0.09), 0.0),
           ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.2, 0.2, 0.19), 0.004),
           ("shirts01/clothes/toigo_fisherman_sweater", "toigo_fisherman_sweater", (0.22, 0.22, 0.23), 0.008),
           ("hats01/clothes/jujube_newsboy_cap", "jujube_newsboy_cap", (0.1, 0.1, 0.1), 0.004)]


def cast():
    import human
    _spec = importlib.util.spec_from_file_location("apple_cast", os.path.join(HERE, "..", "apple", "cast.py"))
    ac = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(ac)
    you = human.build_human(exact_hide=True, name="You", outfit=OUT_YOU, skin="young_caucasian_male",
                            hair="short02", hair_tint=(0.16, 0.1, 0.06), brows="eyebrow006", eyes="brown",
                            macro=ac.mix(0.7, 0.3, weight="averageweight"))
    st = human.build_human(exact_hide=True, name="Stranger", outfit=OUT_STR, skin="middleage_caucasian_male",
                           hair="short01", hair_tint=(0.1, 0.08, 0.06), brows="eyebrow001", eyes="blue",
                           macro=ac.mix(0.45, 0.55, weight="averageweight"))
    import gear
    gear.beanie(you, (0.78, 0.17, 0.015))
    gear.scarf(you, (0.55, 0.06, 0.05))
    gear.scarf(st, (0.08, 0.08, 0.1))
    coll = S.collection("Cast")
    for ch in (you, st):
        for o in ch["parts"] + [ch["arm"]]:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    return you, st


# ============================================================================= build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    melt0, melt1 = f(MELT[0]), f(MELT[1])
    C.MELT_FRAMES = (melt0, melt1)
    C.SEASON[:] = [(melt0 - 4, 0.0), (melt0 + 10, 0.25), (melt1 - 10, 1.0)]
    nights = [(1, 0.0), (F("spray", 0.0), 1.0), (F("fortress", 0.0), 0.0)]
    # winter: a time-lapse of days and nights
    wa, wb = F("winter", 0.0), F("winter", 1.0)
    days = 3
    day_len = (wb - wa + 1) / days
    tl = []
    for fr in range(wa, wb + 1):
        ph = ((fr - wa) / day_len) % 1.0
        tl.append((fr, ph))
    for fr, ph in tl:
        nights.append((fr, 1.0 if 0.55 < ph < 0.95 else 0.0))
    nights.append((F("melt", 0.0), 0.0))
    C.NIGHT[:] = nights
    FT.ICE[:] = [(F("spray", 0.05), 0.0), (F("spray", 0.95), 1.0)]
    M = C.materials()
    R = C.build_block(M)
    import cars as K
    CARS = K.build_all(M)
    props = S.collection("Spot")
    wm = FT.wall_material()
    # ---------------------------------------------------------------- the spot's snow
    clue_fr = F("dig", 0.68)
    B = FT.spot_banks(M, props, clue_fr)
    fill = FT.dig_fill(M, props, F("dig", 0.0) - 30, F("dig", 1.0) + 8)
    # ---------------------------------------------------------------- props
    P = FT.model_props(props)
    cone = FT.cone(M, props)
    shov = FT.shovel(props)
    tick = FT.ticket(props)
    # ---------------------------------------------------------------- the fortress
    wa_, wb_ = F("wall", 0.02), F("wall", 0.93)
    wall_b = FT.wall_blocks(wa_, wb_)
    hx = C.HYDRANT.x
    chunk = [b for b in wall_b if b[0][1] > FT.YC - 1.0 and hx - 1.3 < b[0][0] < hx + 1.3]
    main = [b for b in wall_b if b not in chunk]
    walls = FT.block_object("Walls", main, wm, props)
    walls_h = FT.block_object("WallsHydrant", chunk, wm, props)
    ta, tb = F("tower", 0.0), F("tower", 0.85)
    tower = FT.block_object("Tower", FT.tower_blocks(ta, tb), wm, props)
    core = FT.tower_core(M, props, wm)
    core.scale = (1, 1, 0.02); core.keyframe_insert("scale", frame=ta)
    core.scale = (1, 1, 1.0); core.keyframe_insert("scale", frame=tb)
    leaves, board = FT.gate(M, props)
    ice_m = FT.icicle_material()
    ici = FT.icicles(props, ice_m)
    top = FT.TOWER + Vector((0, 0, 11 * FT.BLOCK_H + 0.02))
    pole, flag = FT.flag(props, top + Vector((0.45, 0.35, 0)))
    # melting: the main walls and tower go first, the chunk round the hydrant last (into the hydrant shot)
    h0, h1 = F("melt", 0.85), F("hydrant", 0.55)
    for o in (walls, tower, core):
        C.add_melt(o, -0.02, melt0, melt1 - 12, shrink=0.0, scale=0.45, zw=0.0, round_=0.12)
    C.add_melt(walls_h, -0.02, h0, h1, shrink=0.0, scale=0.6, zw=0.0, round_=0.12)
    for k, floor in (("curb_m", -0.05), ("clump", -1.2)):
        for md in B[k].modifiers:
            if md.name == "Melt":
                B[k].modifiers.remove(md)
        C.add_melt(B[k], floor, h0, h1, shrink=0.2, scale=2.0)
    C.add_melt(ici, 11 * FT.BLOCK_H, melt0, melt0 + 30, shrink=0.0, scale=4.0)
    ld = FT.load(M, props)
    block = S.box("CarryBlock", (-0.31, -0.22, 0.0), (0.31, 0.22, 0.3), wm, props, bevel=0.02)
    noz = FT.nozzle(props)
    tgt = bpy.data.objects.new("SprayTarget", None); S.link(tgt, props)
    ps = Vector((2.1, 1.0, 0.0))
    noz.location = (2.35, 1.35, 1.2)
    hose = FT.hose(props, noz, [Vector((2.35, 1.35, 1.2)), Vector((2.05, 1.15, 0.6)), Vector((1.7, 1.1, 0.03)), Vector((0.2, 1.2, 0.02)),
                                Vector((-1.5, 1.6, 0.02)), Vector((-1.75, 3.2, 0.03)), Vector((-1.75, 4.9, 0.7)), Vector((-1.7, 6.4, 0.5)),
                                Vector((-1.2, 7.7, 0.2)), Vector((0.25, 8.4, 0.2)), Vector((0.3, 9.6, 0.3))])
    spray = FT.spray(props, noz, tgt, FT.water_material(), F("spray", 0.0), F("spray", 1.0))
    rig = {"cone_at": Vector((2.25, 3.4, 0.0)),
           "M": M, "R": R, "cars": CARS, "banks": B, "fill": fill, "P": P, "cone": cone, "shovel": shov, "ticket": tick,
           "load": ld, "block": block, "nozzle": noz, "spray_target": tgt, "hose": hose, "spray": spray, "fcurves": fcurves,
           "walls": walls, "walls_h": walls_h, "tower": tower, "core": core, "leaves": leaves, "board": board,
           "icicles": ici, "pole": pole, "flag": flag, "tower_top": top}
    stage(rig)
    # ---------------------------------------------------------------- cast, cameras
    import shots
    if not os.environ.get("NOCAST"):
        you, st = cast()
        rig["you"], rig["stranger"] = shots.Actor(you), shots.Actor(st)
        rig["you"].parts_all, rig["stranger"].parts_all = you["parts"], st["parts"]
        shots.perform(rig)
    finish_vis(rig)
    shots.cameras(rig)
    # ---------------------------------------------------------------- light per view
    w_, facs, sun, moon, sun_el = lighting(sc)
    lamps = street_lamps(M)
    order = list(HDRI)

    def view_keys(fr, v, night_amt=None, sun_e=None, sun_az=None):
        cur = "sunny" if v == "timelapse" else v
        for k, sock in facs.items():
            val = 1.0 if order.index(k) <= order.index(cur) and k == cur else 0.0
            if v == "timelapse" and k == "night":
                val = night_amt
            sock.default_value = val; sock.keyframe_insert("default_value", frame=fr)
        e = {"overcast": 0.0, "night": 0.0, "sunny": 3.2, "spring": 3.6, "timelapse": 3.2}[v] if sun_e is None else sun_e
        sun.data.energy = e; sun.data.keyframe_insert("energy", frame=fr)
        key = "sunny" if v in ("sunny", "timelapse") else "spring"
        az = SUN_AZ.get(key, -60.0) if sun_az is None else sun_az
        _aim(sun, az, SUN_EL[key]); sun.keyframe_insert("rotation_euler", frame=fr)
        sun.data.color = (1.0, 0.88, 0.74) if key == "sunny" else (1.0, 0.95, 0.88); sun.data.keyframe_insert("color", frame=fr)
        lit = (v == "night") if night_amt is None else night_amt > 0.5
        moon.data.energy = 0.25 if lit else 0.0; moon.data.keyframe_insert("energy", frame=fr)
        for _, lo in lamps:
            lo.data.energy = 260.0 if lit else 0.0; lo.data.keyframe_insert("energy", frame=fr)
        sc.view_settings.exposure = EXPOSURE[v] + (0.7 if (v == "timelapse" and lit) else 0.0)
        sc.view_settings.keyframe_insert("exposure", frame=fr)

    for name, t0, t1, v in SHOTS:
        if v == "timelapse":
            for fr, ph in tl:
                n_ = 1.0 if 0.55 < ph < 0.95 else 0.0
                view_keys(fr, v, n_, 3.2 * (1 - n_), -100 + 140 * min(1.0, ph / 0.55))
        elif name == "melt":
            a, b = F("melt", 0.0), F("melt", 1.0)
            for fr in range(a, b + 1, 4):
                view_keys(fr, v, sun_az=-80 + 90 * (fr - a) / (b - a))
        else:
            view_keys(f(t0), v)
    for idb in [sun, sun.data, moon.data, sc] + [lo.data for _, lo in lamps] + [w_.node_tree]:
        constant(idb)
    sc.frame_start, sc.frame_end = 1, f(END) - 1
    sc.render.fps = FPS
    return rig


# ============================================================================= staging
def stage(rig):
    """What is where in each shot: cars, the snow in the spot, props, the fortress."""
    names = [n for n, *_ in SHOTS]
    VIS = {}

    def want(objs, shots_):
        for o in objs:
            VIS[o] = VIS.get(o, set(names)) & set(shots_)

    def from_(n):
        return names[names.index(n):]

    def upto(n):
        return names[:names.index(n) + 1]

    def meshes(root):
        return [root] + [o for o in root.children_recursive]

    def put(root, fr, loc, rot=(0, 0, 0), interp="CONSTANT"):
        root.location = loc; root.rotation_euler = [math.radians(a) for a in rot]
        root.keyframe_insert("location", frame=fr); root.keyframe_insert("rotation_euler", frame=fr)

    K = rig["cars"]
    you_car, str_car = K["you"]["root"], K["stranger"]["root"]
    spot_xy = (FT.CAR_X, FT.CAR_Y, 0.0)
    put(you_car, 1, spot_xy, (0, 0, 180))
    put(str_car, 1, (FT.CAR_X + 0.15, FT.CAR_Y + 0.04, 0.0), (0, 0, 181.5))
    in_spot = ["dig", "spray", "fortress", "melt", "hydrant", "never"]
    want(meshes(you_car), in_spot + ["winter"])
    want([K["you_cap"]], ["dig"])
    want(meshes(str_car), ["moved", "pile"])
    # winter: your car comes and goes, the other cars on the block shuffle (nobody parks in yours)
    wa, wb = F("winter", 0.0), F("winter", 1.0)
    rnd = random.Random(9)
    span = wb - wa + 1
    car_days = [(wa, True), (wa + span // 6, False), (wa + span // 3, True), (wa + span // 2, False),
                (wa + 2 * span // 3, True), (wa + 5 * span // 6, False), (wb + 1, True)]
    winter_cars = {}
    for cp in K["parked"]:
        pat = [(wa + int(span * k / 6), rnd.random() < 0.7) for k in range(6)]
        winter_cars[cp["root"]] = pat
    # ---------------------------------------------------------------- snow in the spot
    B = rig["banks"]
    want([rig["fill"]], ["dig"])
    clue = B["clump"]
    a = F("dig", 0.0)
    for fr, sc_ in ((1, 0.001), (F("dig", 0.66), 0.001), (F("dig", 0.72), 1.55), (F("dig", 0.76), 1.4)):
        clue.scale = (sc_,) * 3; clue.keyframe_insert("scale", frame=fr)
    clue.location = C.HYDRANT + Vector((0.0, -0.04, 0.76))
    # the shovelful flies from the shovel to the cap
    # ---------------------------------------------------------------- props
    P = rig["P"]
    chair, table, couch, cone = P["chair"], P["table"], P["couch"], rig["cone"]
    away = (0, 0, -30)
    put(chair, 1, away)
    put(chair, F("chair", 0.0), (3.2, 3.85, 0.0), (0, 0, 180))
    put(chair, F("moved", 0.0), (-0.35, 5.05, 0.62), (14, -8, 120))
    put(chair, F("cone", 0.0), (1.35, 3.85, 0.0), (0, 0, 160))
    put(chair, F("pile", 0.0), (8.15, 6.2, 0.75), (-8, 6, 215))
    put(chair, F("wall", 0.0), away)
    put(chair, F("tower", 0.86), rig["tower_top"] + Vector((-0.1, -0.15, 0.0)), (0, 0, 200))
    tt = rig["tower_top"]
    m0, m1 = C.MELT_FRAMES
    for fr, z, tilt in ((m0, tt.z, 0), (m0 + (m1 - m0) * 0.35, tt.z * 0.55, 8), (m0 + (m1 - m0) * 0.6, 0.6, 22), (m1, 0.25, 70)):
        chair.location = (tt.x - 0.1 - 0.4 * tilt / 70, tt.y - 0.15 - 0.5 * tilt / 70, z)
        chair.rotation_euler = (math.radians(tilt), 0, math.radians(200))
        chair.keyframe_insert("location", frame=int(fr)); chair.keyframe_insert("rotation_euler", frame=int(fr))
    put(cone, 1, away)
    put(cone, F("cone", 0.0), tuple(rig["cone_at"]), (0, 0, 0))
    put(cone, F("pile", 0.0), (6.6, 5.55, 0.5), (0, 78, 30))
    put(cone, F("wall", 0.0), away)
    put(table, 1, away)
    put(table, F("table", 0.0), (3.35, 3.2, 0.0), (0, 0, 0))
    put(table, F("pile", 0.0), (9.6, 5.65, 0.95), (180, 0, 12))
    put(table, F("wall", 0.0), away)
    put(couch, 1, away)
    put(couch, F("couch", 0.0), (3.3, 4.3, 0.0), (0, 0, 0))
    put(couch, F("pile", 0.0), (8.3, 6.15, 0.36), (6, -4, 186))
    put(couch, F("wall", 0.0), away)
    for o in (chair, table, couch, cone):
        constant(o, "location"); constant(o, "rotation_euler")
    want(meshes(chair), names[names.index("chair"):names.index("pile") + 1] + from_("tower"))
    want(meshes(cone), ["cone", "table", "couch", "pile"])
    want(meshes(table), ["table", "couch", "pile"])
    want(meshes(couch), ["couch", "pile"])
    want(meshes(rig["shovel"]), ["dig"])
    want([rig["ticket"]], ["never"])
    # ---------------------------------------------------------------- the fortress
    want([rig["walls"], rig["walls_h"]], from_("wall"))
    want([rig["tower"], rig["core"]], from_("tower"))
    want([rig["icicles"]], from_("fortress"))
    want([rig["pole"], rig["flag"]], from_("tower"))
    for lv in rig["leaves"]:
        want(meshes(lv), from_("gate"))
    want(meshes(rig["board"]), from_("gate"))
    ga, gb = F("gate", 0.0), F("gate", 0.75)
    for i, lv in enumerate(rig["leaves"]):
        sg = -1 if i == 0 else 1
        lv.rotation_euler = (0, 0, math.radians(sg * 95)); lv.keyframe_insert("rotation_euler", frame=ga)
        lv.rotation_euler = (0, 0, math.radians(sg * -3)); lv.keyframe_insert("rotation_euler", frame=gb - 2)
        lv.rotation_euler = (0, 0, 0); lv.keyframe_insert("rotation_euler", frame=gb)
        # spring: the pillars melt and the leaves fall flat
        lv.rotation_euler = (0, 0, 0); lv.keyframe_insert("rotation_euler", frame=int(m0 + (m1 - m0) * 0.4))
        lv.rotation_euler = (math.radians(-86), 0, 0); lv.keyframe_insert("rotation_euler", frame=int(m0 + (m1 - m0) * 0.62))
    pole = rig["pole"]
    for fr, z in ((F("tower", 0.0), 0.15), (F("tower", 0.85), tt.z)):
        pole.location = (tt.x + 0.45, tt.y + 0.35, z); pole.rotation_euler = (0, 0, 0)
        pole.keyframe_insert("location", frame=fr); pole.keyframe_insert("rotation_euler", frame=fr)
    for fc in fcurves(pole):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    for fr, z, tilt in ((m0, tt.z, 0), (m0 + (m1 - m0) * 0.35, tt.z * 0.55, 10), (m0 + (m1 - m0) * 0.6, 0.5, 60), (m1, 0.2, 85)):
        pole.location = (tt.x + 0.45, tt.y + 0.35, z); pole.rotation_euler = (0, math.radians(tilt), 0)
        pole.keyframe_insert("location", frame=int(fr)); pole.keyframe_insert("rotation_euler", frame=int(fr))
    # ---------------------------------------------------------------- tree buds in spring
    buds = rig["R"]["buds"]
    for fr, hide in ((1, True), (int(m0 + (m1 - m0) * 0.55), False)):
        buds.hide_render = hide; buds.keyframe_insert("hide_render", frame=fr)
    constant(buds, "hide_render")
    want([rig["load"]], ["dig"])
    rig["VIS"] = VIS
    rig["want"] = want
    rig["car_days"] = car_days
    rig["winter_cars"] = winter_cars


def finish_vis(rig):
    """Key hide_render for everything registered with want(), plus the time-lapse comings and goings."""
    VIS = rig["VIS"]
    names = [n for n, *_ in SHOTS]
    K = rig["cars"]
    you_meshes = set([K["you"]["root"]] + list(K["you"]["root"].children_recursive))
    cap = K["you_cap"]
    for o, ok in VIS.items():
        for name, t0, t1, v in SHOTS:
            o.hide_render = name not in ok
            o.keyframe_insert("hide_render", frame=f(t0))
        if o in you_meshes and o is not cap:
            for fr, vis in rig["car_days"]:
                o.hide_render = not vis
                o.keyframe_insert("hide_render", frame=fr)
    for root, pat in rig["winter_cars"].items():
        for o in [root] + list(root.children_recursive):
            if o.hide_render and not any(k.data_path == "hide_render" for k in fcurves(o)):
                continue
            o.hide_render = False; o.keyframe_insert("hide_render", frame=1)
            for fr, vis in pat:
                o.hide_render = not vis; o.keyframe_insert("hide_render", frame=fr)
            o.hide_render = False; o.keyframe_insert("hide_render", frame=F("winter", 1.0) + 1)
    for o in list(VIS) + [o for r in rig["winter_cars"] for o in [r] + list(r.children_recursive)]:
        constant(o, "hide_render")


# ============================================================================= render
def bloom(sc, strength=0.12):
    ng = bpy.data.node_groups.new("Glow", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = 1.6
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
    build()
    sc = bpy.context.scene
    if mode == "stills":
        w_, h_, smp = 360, 640, 16
        if "--res" in args:
            i = args.index("--res"); w_, h_ = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
        if "--samples" in args:
            i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
        render_settings(w_, h_, smp)
        out = os.path.join(SCRATCH, "stills"); os.makedirs(out, exist_ok=True)
        cam = None
        if "--cam" in args:
            i = args.index("--cam"); spec = args[i + 1]; del args[i:i + 2]
            a_, b_, l_ = spec.split(":")
            cam = bpy.data.objects.new("CheckCam", bpy.data.cameras.new("CheckCam")); S.link(cam)
            cam.data.lens = float(l_); cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
            cam.location = [float(v) for v in a_.split(",")]
            cam.rotation_euler = (Vector([float(v) for v in b_.split(",")]) - cam.location).to_track_quat("-Z", "Y").to_euler()
            for mk in sc.timeline_markers:
                mk.camera = None
        frames = []
        for a in args or [n for n, *_ in SHOTS]:
            if a.isdigit():
                frames.append((int(a), a))
            elif ":" in a:
                n_, u = a.split(":"); frames.append((F(n_, float(u)), a.replace(":", "_")))
            else:
                frames.append((F(a, 0.5), a))
        for fr, tag in frames:
            sc.frame_set(fr)
            if cam:
                sc.camera = cam; tag += "_cam"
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
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCRATCH, "dibs.blend"))
    print("done")


if __name__ == "__main__":
    main()
