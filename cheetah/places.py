"""The places for "How A Man Can Train His Body To Run Like A Cheetah".

Four Poly Haven HDRIs, each with a real textured ground under the actors that fades into the
photograph's own ground at its rim (the method of ../votedout/sets_vo.py). They sit far apart and one
world mixes all four; light_key() keys the active HDRI, its brightness and a sun matched to the
image's brightest pixel, so shadows agree with the photograph.

  sav    savanna at midday: dry ground and golden grass tufts (the cheetah's ground)
  track  a stadium: an eight-lane red track with white lane lines, along +X
  hill   green hills: a grass path climbing at 12 degrees along +X
  dusk   plains at sunset: dry ground and grass for the long run and the chase

Everyone runs along +X (yaw 90 for the Actor, 0 for the cheetah).
"""
import math, os
import bpy
from mathutils import Vector

import sets as S
import sets_vo                       # ../votedout: sun_direction()

A = S.A
# name -> (hdri, image rotation (deg), world strength, sun energy, sun colour, origin)
PLACES = {
    "sav": ("countrytrax_midday", 120.0, 1.0, 4.0, (1.0, 0.93, 0.82), Vector((0, 0, 0))),
    "track": ("orlando_stadium", 0.0, 1.0, 3.2, (1.0, 0.94, 0.86), Vector((0, 400, 0))),
    "hill": ("rolling_hills", 0.0, 1.0, 3.6, (1.0, 0.93, 0.84), Vector((0, 800, 0))),
    "dusk": ("plains_sunset", 200.0, 1.2, 3.0, (1.0, 0.6, 0.32), Vector((0, 1200, 0))),
}
HILL_SLOPE = math.radians(12.0)
LANE = 1.22


def origin(place):
    return PLACES[place][5].copy()


def floor_z(place, p):
    """Ground height under world point p."""
    o = PLACES[place][5]
    if place == "hill":
        return o.z + (p.x - o.x) * math.tan(HILL_SLOPE)
    return o.z


# ----------------------------------------------------------------------------- world + sun
def world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    total, weights, suns = None, {}, {}
    for name, (hdri, rot, *_r) in PLACES.items():
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(A, "hdri", hdri + ".hdr"), check_existing=True)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
        nt.links.new(env.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (0, 0, 0, 1)
        weights[name] = mul.inputs[7]
        if total is None:
            total = mul.outputs[2]
        else:
            add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"; add.inputs[0].default_value = 1.0
            nt.links.new(total, add.inputs[6]); nt.links.new(mul.outputs[2], add.inputs[7])
            total = add.outputs[2]
        suns[name] = sets_vo.sun_direction(env.image, rot)
        print("place", name, "sun", tuple(round(c, 2) for c in suns[name]))
    nt.links.new(total, bg.inputs["Color"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.angle = math.radians(1.2)
    return {"world": w, "bg": bg, "weights": weights, "suns": suns, "sun": sun}


def light_key(W, fr, place):
    for name, sock in W["weights"].items():
        k = 1.0 if name == place else 0.0
        sock.default_value = (k, k, k, 1); sock.keyframe_insert("default_value", frame=fr)
    _, _, strength, sun_e, sun_c, _ = PLACES[place]
    W["bg"].inputs["Strength"].default_value = strength; W["bg"].inputs["Strength"].keyframe_insert("default_value", frame=fr)
    d = W["suns"][place]
    if d.z < 0.12:                    # low sun: lift it a little so the runner is lit, not silhouetted
        d = Vector((d.x, d.y, 0.12)).normalized()
    s = W["sun"]
    s.data.energy = sun_e; s.data.keyframe_insert("energy", frame=fr)
    s.data.color = sun_c; s.data.keyframe_insert("color", frame=fr)
    s.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.keyframe_insert("rotation_euler", frame=fr)


# ----------------------------------------------------------------------------- grounds
def _fade(m, r0, r1, centre_obj=None):
    """Mix the material to transparent beyond r0..r1 from the object's origin (the HDRI shows through)."""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    dist = S._dist_xy(nt, tc.outputs["Object"])
    fadev = S._math(nt, "SUBTRACT", 1.0, S._math(nt, "DIVIDE", S._math(nt, "SUBTRACT", dist, r0), r1 - r0), clamp=True)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else b.outputs[0]
    nt.links.new(fadev, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(src, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def dirt_ground(name, place, coll, tint=(1.0, 1.0, 1.0), size=2.5, r=(30.0, 70.0)):
    m = S.pbr(name, "dry_ground_01", size, tint=tint)
    _fade(m, *r)
    g = S.grid(name, 160, 160, 1, 1, m, coll)
    g.location = origin(place)
    return g


def track_material(name):
    """Red polyurethane track with fine rubber grain, white lane lines every 1.22 m along X, a
    concrete kerb and a grass infield beyond the inside lane."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    y = sep.outputs[1]
    grain = S._noise(nt, tc.outputs["Object"], 160.0, 2.0, 0.8)
    blot = S._noise(nt, tc.outputs["Object"], 0.6, 3.0, 0.5)
    red = S._ramp(nt, S._math(nt, "ADD", S._math(nt, "MULTIPLY", grain, 0.7), S._math(nt, "MULTIPLY", blot, 0.3)),
                  [(0.3, (0.3, 0.045, 0.025)), (0.7, (0.46, 0.09, 0.05))])
    # lane lines: |y - k*LANE - LANE/2| < 2.5 cm for 9 lines spanning 8 lanes centred on y = 0
    ys = S._math(nt, "ADD", y, LANE / 2)   # lines at y = +-LANE/2 + k*LANE
    fr = S._math(nt, "FRACT", S._math(nt, "DIVIDE", ys, LANE))
    d = S._math(nt, "MINIMUM", fr, S._math(nt, "SUBTRACT", 1.0, fr))
    line = S._math(nt, "LESS_THAN", S._math(nt, "MULTIPLY", d, LANE), 0.025)
    in_track = S._math(nt, "LESS_THAN", S._math(nt, "ABSOLUTE", y), 4.5 * LANE + 0.03)
    line = S._math(nt, "MULTIPLY", line, in_track)
    col = S._mix(nt, line, red, (0.85, 0.85, 0.82))
    # beyond the outer lines: a concrete kerb, then grass
    ay = S._math(nt, "ABSOLUTE", y)
    infield = S._math(nt, "GREATER_THAN", ay, 4.5 * LANE + 0.6)
    kerb = S._math(nt, "MULTIPLY", S._math(nt, "GREATER_THAN", ay, 4.5 * LANE + 0.35), S._math(nt, "SUBTRACT", 1.0, infield))
    gn = S._math(nt, "ADD", S._math(nt, "MULTIPLY", S._noise(nt, tc.outputs["Object"], 2.0, 4.0, 0.6), 0.6),
                 S._math(nt, "MULTIPLY", S._noise(nt, tc.outputs["Object"], 90.0, 2.0, 0.7), 0.4))
    grass = S._ramp(nt, gn, [(0.3, (0.035, 0.08, 0.02)), (0.7, (0.08, 0.16, 0.035))])
    col = S._mix(nt, kerb, col, (0.7, 0.7, 0.68))
    col = S._mix(nt, infield, col, grass)
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.2
    nt.links.new(grain, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def track(coll):
    m = track_material("Track")
    _fade(m, 28.0, 60.0)
    g = S.grid("Track", 140, 140, 1, 1, m, coll)
    g.location = origin("track")
    return g


def hill(coll):
    """A grassy slope rising along +X with a worn dirt path up its middle."""
    m = S.pbr("HillPath", "grass_path_2", 2.5, tint=(0.95, 0.9, 0.55))
    _fade(m, 18.0, 45.0)
    g = S.grid("Hill", 120, 120, 1, 1, m, coll)
    g.location = origin("hill")
    g.rotation_euler = (0, -HILL_SLOPE, 0)
    return g


def grass_tufts(name, ground, coll, density=0.6, clear=1.6, tint=(1.0, 0.78, 0.4), radius=45.0, seed=3):
    """Scatter grass_medium_01 clumps over a ground (geometry nodes), keeping a strip |y| < clear open
    for the runners, thinning out with distance."""
    root = S.import_gltf("grass_medium_01", coll, (0, 0, -500.0))
    src = [o for o in root.children if o.type == "MESH" and o.name.split("_")[3] in ("large", "mid")]   # leafy clumps only
    for o in src:
        for slot in o.material_slots:
            mm = slot.material
            if mm and not mm.name.endswith("_golden"):
                mm = mm.copy(); mm.name = mm.name + "_golden"; slot.material = mm
                b = mm.node_tree.nodes.get("Principled BSDF")
                lk = b.inputs["Base Color"].links
                if lk:
                    mix = mm.node_tree.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
                    mix.inputs[0].default_value = 1.0; mix.inputs[7].default_value = (*tint, 1)
                    hs = mm.node_tree.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.6
                    hs.inputs["Hue"].default_value = 0.42; hs.inputs["Value"].default_value = 1.9
                    mm.node_tree.links.new(lk[0].from_socket, hs.inputs["Color"])
                    mm.node_tree.links.new(hs.outputs["Color"], mix.inputs[6])
                    mm.node_tree.links.new(mix.outputs[2], b.inputs["Base Color"])
    gc = bpy.data.collections.new(name + "_src")
    for o in src:
        gc.objects.link(o)
    ng = bpy.data.node_groups.new(name + "_scatter", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "RANDOM"
    dist.inputs["Seed"].default_value = seed; dist.inputs["Density"].default_value = density
    L.new(gi.outputs[0], dist.inputs["Mesh"])
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sep.inputs[0])

    def m_(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    r = m_("SQRT", m_("ADD", m_("MULTIPLY", sep.outputs[0], sep.outputs[0]), m_("MULTIPLY", sep.outputs[1], sep.outputs[1])))
    # thin out: drop the strip the runners use, everything past radius, and a random share growing with r
    noise = N.new("FunctionNodeRandomValue"); noise.data_type = "FLOAT"; noise.inputs["Seed"].default_value = seed + 5
    drop = m_("MAXIMUM", m_("LESS_THAN", m_("ABSOLUTE", sep.outputs[1]), clear),
              m_("LESS_THAN", m_("SUBTRACT", 1.0, m_("DIVIDE", r, radius)), noise.outputs[0]))
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    L.new(dist.outputs["Points"], dele.inputs["Geometry"]); L.new(drop, dele.inputs["Selection"])
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = gc
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(dele.outputs[0], inst.inputs["Points"]); L.new(ci.outputs[0], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "INT"; rv.inputs["Min"].default_value = 0; rv.inputs["Max"].default_value = 99
    L.new(rv.outputs[0], inst.inputs["Instance Index"])
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
    rr.inputs[0].default_value = (0, 0, 0); rr.inputs[1].default_value = (0, 0, 6.283)
    rr.inputs["Seed"].default_value = seed + 1
    L.new(rr.outputs[0], inst.inputs["Rotation"])
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    rs.inputs[0].default_value = 2.0; rs.inputs[1].default_value = 3.8; rs.inputs["Seed"].default_value = seed + 2
    L.new(rs.outputs[0], inst.inputs["Scale"])
    jn = N.new("GeometryNodeJoinGeometry")
    L.new(gi.outputs[0], jn.inputs[0]); L.new(inst.outputs[0], jn.inputs[0])
    L.new(jn.outputs[0], go.inputs[0])
    mod = ground.modifiers.new(name, "NODES"); mod.node_group = ng
    root.hide_render = True
    for o in root.children:
        o.hide_render = True
    return mod


def build_all():
    coll = S.collection("Places")
    W = world()
    R = {"W": W, "coll": coll}
    R["sav"] = dirt_ground("Savanna", "sav", coll, tint=(0.85, 0.66, 0.45), size=6.0)
    R["dusk"] = dirt_ground("Plains", "dusk", coll, tint=(0.8, 0.62, 0.45), size=6.0)
    R["track"] = track(coll)
    R["hill"] = hill(coll)
    grass_tufts("SavGrass", R["sav"], coll, density=3.0, seed=3, clear=3.2)
    grass_tufts("DuskGrass", R["dusk"], coll, density=3.0, seed=9, tint=(1.0, 0.7, 0.42))
    grass_tufts("HillGrass", R["hill"], coll, density=2.0, seed=5, tint=(0.95, 0.85, 0.5), clear=5.5, radius=35.0)
    return R
