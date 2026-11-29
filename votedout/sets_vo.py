"""The sets for "They Voted Me Out".

Home is ../nobody3d's town square (square.town_square()). The four other places are a Poly Haven HDRI
each, with a real textured ground plane under the actors (so feet land on ground that moves with
parallax, not on the photo's infinitely distant floor) that fades into the HDRI's own ground at the
edge. They sit far apart and only the active one is visible. One world mixes all five HDRIs, and
light_key() keys the active one, its brightness and the matching sun per shot. The sun's direction is
found from each HDRI's brightest pixel, so shadows agree with the photograph.
"""
import math, os
import numpy as np
import bpy
from mathutils import Vector

import sets as S
import square as Q

A = S.A
# name -> (hdri, world rotation of the image (deg), world strength, sun energy, sun colour, place origin)
PLACES = {
    "home": ("piazza_bologni", 205.0, 1.0, 4.0, (1.0, 0.9, 0.78), Vector((0, 0, 0))),
    "road": ("sunset_meadow_path", 90.0, 1.1, 3.0, (1.0, 0.62, 0.38), Vector((0, 400, 0))),
    "night": ("qwantani_night", 0.0, 0.16, 0.12, (0.55, 0.65, 1.0), Vector((0, 800, 0))),
    "hill": ("blaubeuren_hillside", 10.0, 1.0, 3.5, (1.0, 0.85, 0.68), Vector((0, 1200, 0))),
    "town": ("cobblestone_parish_road", 160.0, 1.3, 1.2, (1.0, 0.92, 0.82), Vector((0, 1600, 0))),
}
FADE = {"hill": (2.5, 5.0)}    # on the hilltop the valley must show below the horizon
GROUND_TEX = {"road": ("stony_dirt_path", 2.0), "night": ("sparse_grass", 2.0), "hill": ("sparse_grass", 2.0),
              "town": ("cobblestone_floor_001", 2.2)}


def sun_direction(img, rot_deg):
    """World direction toward the brightest pixel of an equirect image under a Z rotation."""
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[..., :3]
    lum = px @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    row, col = np.unravel_index(int(np.argmax(lum)), lum.shape)
    u, v = (col + 0.5) / w, (row + 0.5) / h
    phi = (u - 0.5) * 2 * math.pi
    el = (v - 0.5) * math.pi
    d = Vector((-math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el)))
    r = math.radians(rot_deg)
    # the mapping rotates the lookup vector by +rot, so the image appears rotated by -rot
    return Vector((d.x * math.cos(-r) - d.y * math.sin(-r), d.x * math.sin(-r) + d.y * math.cos(-r), d.z)).normalized()


def world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    total, weights, suns = None, {}, {}
    for name, (hdri, rot, *_rest) in PLACES.items():
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(A, "hdri", hdri + ".hdr"), check_existing=True)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
        nt.links.new(env.outputs["Color"], mul.inputs[6])
        mul.inputs[7].default_value = (0, 0, 0, 1)
        weights[name] = mul.inputs[7]
        if total is None:
            total = mul.outputs[2]
        else:
            add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"; add.inputs[0].default_value = 1.0
            nt.links.new(total, add.inputs[6]); nt.links.new(mul.outputs[2], add.inputs[7])
            total = add.outputs[2]
        suns[name] = sun_direction(env.image, rot)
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
    s = W["sun"]
    d = W["suns"][place] if place != "home" else Vector((0.45, -0.75, 0.62)).normalized()
    if d.z < 0.05:
        d = Vector((d.x, d.y, 0.05)).normalized()
    s.data.energy = sun_e; s.data.keyframe_insert("energy", frame=fr)
    s.data.color = sun_c; s.data.keyframe_insert("color", frame=fr)
    s.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.keyframe_insert("rotation_euler", frame=fr)


def ground(place):
    """A textured disc under the actors whose alpha fades out toward its rim, revealing the HDRI."""
    tex, size = GROUND_TEX[place]
    origin = PLACES[place][5]
    m = S.pbr(f"Ground_{place}", tex, size)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    dist = S._dist_xy(nt, tc.outputs["Object"])
    r0, r1 = FADE.get(place, (14.0, 36.0))     # opaque inside r0, gone by r1
    fadev = S._math(nt, "SUBTRACT", 1.0, S._math(nt, "DIVIDE", S._math(nt, "SUBTRACT", dist, r0), r1 - r0), clamp=True)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fadev, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    g = S.grid(f"Ground_{place}", 80, 80, 1, 1, m)
    g.location = origin
    return g


def other_town():
    """The other town's welcome: bunting, a long table with a cloth, lanterns on poles."""
    coll = S.collection("OtherTown")
    o = PLACES["town"][5]
    R = {"coll": coll}
    R["bunting"] = Q.bunting(coll, [((o.x - 4.5, o.y + 2.5, 3.6), (o.x + 4.5, o.y + 2.5, 3.6)),
                                    ((o.x - 4.5, o.y + 0.5, 3.4), (o.x + 4.5, o.y + 4.0, 3.8)),
                                    ((o.x + 4.5, o.y + 0.5, 3.4), (o.x - 4.5, o.y + 4.0, 3.8))])
    post = S.flat("TownPost", (0.18, 0.11, 0.06), 0.6)
    for x, y in ((-4.5, 2.5), (4.5, 2.5), (-4.5, 0.5), (4.5, 0.5), (-4.5, 4.0), (4.5, 4.0)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=3.8, vertices=12, location=(o.x + x, o.y + y, 1.9))
        p = bpy.context.active_object; p.data.materials.append(post); S.link(p, coll)
    cloth = S.flat("TableCloth", (0.92, 0.9, 0.85), 0.8)
    wood = S.flat("TableWood", (0.3, 0.18, 0.09), 0.55)
    S.box("Table", (o.x - 2.2, o.y + 3.0, 0.0), (o.x + 2.2, o.y + 3.8, 0.74), wood, coll)
    S.box("Cloth", (o.x - 2.25, o.y + 2.95, 0.74), (o.x + 2.25, o.y + 3.85, 0.76), cloth, coll)
    S.box("ClothHang", (o.x - 2.25, o.y + 2.94, 0.45), (o.x + 2.25, o.y + 2.96, 0.76), cloth, coll)
    crust = S.flat("Crust", (0.55, 0.3, 0.1), 0.5, coat=0.4)
    jug = S.flat("Jug", (0.75, 0.45, 0.3), 0.4, coat=0.5)
    for k, x in enumerate((-1.6, -0.8, 0.0, 0.8, 1.6)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(o.x + x, o.y + 3.35, 0.83))
        l = bpy.context.active_object; l.scale = (1.6, 0.9, 0.65); l.data.materials.append(crust); S.link(l, coll)
        for p in l.data.polygons:
            p.use_smooth = True
        bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.22, location=(o.x + x + 0.35, o.y + 3.5, 0.87))
        j = bpy.context.active_object; j.data.materials.append(jug); S.link(j, coll)
    return R


def build_all():
    W = world()
    home = Q.town_square()
    grounds = {p: ground(p) for p in GROUND_TEX}
    town = other_town()
    return {"W": W, "home": home, "grounds": grounds, "town": town}
