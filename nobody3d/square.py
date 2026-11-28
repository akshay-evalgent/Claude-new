"""The sets for "They Named Me Nobody", built with ../quicksand/sets.py helpers (pbr, flat, box, grid,
import_gltf) and CC0 Poly Haven assets (fetch_assets.py).

Town square (around the origin): a wooden stage facing -Y with steps, a red velvet banner with a gold
sun crest, a podium, bunting, and stepped bleachers for the crowd at -Y. The Poly Haven piazza HDRI is
the backdrop and the sky light.
Vault (at VAULT): the castle-cellar HDRI around a brick floor, the treasure chest with its lid thrown
open and a few coins left behind.

One world holds both HDRIs; light_key() keys which one shows and how bright/tinted it is per shot.
"""
import math, os
import bmesh
import bpy
from mathutils import Vector

import sets as S

A = S.A
STAGE_W, STAGE_D, STAGE_H = 7.0, 3.6, 0.9
FRONT = -STAGE_D / 2                     # stage front edge (y); the crowd is at -Y
STEP_N, STEP_RUN = 4, 0.3
BLEACH_Y0, BLEACH_DEPTH, BLEACH_RISE, BLEACH_N = -7.3, 0.85, 0.42, 6
GROUND_ROWS_Y = (-5.05, -5.9, -6.75)
VAULT = Vector((200.0, 0.0, 0.0))
PODIUM = Vector((-2.55, 0.15, STAGE_H))

LIGHTS = {  # world strength, world tint, piazza(0)/vault(1), sun energy, sun colour, sun direction (to the light)
    "day": (1.0, (1.0, 1.0, 1.0), 0.0, 4.0, (1.0, 0.9, 0.78), (0.45, -0.75, 0.62)),
    "dusk": (0.32, (1.0, 0.72, 0.5), 0.0, 2.6, (1.0, 0.5, 0.25), (-0.85, -0.35, 0.18)),
    "night": (0.05, (0.45, 0.58, 1.0), 0.0, 0.35, (0.55, 0.68, 1.0), (-0.4, 0.5, 0.75)),
    "vault": (0.22, (1.0, 0.86, 0.7), 1.0, 0.0, (1, 1, 1), (0, 0, 1)),
}


# ----------------------------------------------------------------------------- world
def world():
    """Two HDRIs mixed by a keyable factor, each with its own rotation; strength and tint keyable."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    envs = []
    for name, rot in (("piazza_bologni", 205.0), ("castle_zavelstein_cellar", 100.0)):
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(A, "hdri", name + ".hdr"), check_existing=True)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        envs.append(env)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.name = "WhichSky"
    nt.links.new(envs[0].outputs["Color"], mix.inputs[6]); nt.links.new(envs[1].outputs["Color"], mix.inputs[7])
    tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.name = "SkyTint"
    tint.inputs[0].default_value = 1.0
    nt.links.new(mix.outputs[2], tint.inputs[6])
    nt.links.new(tint.outputs[2], bg.inputs["Color"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.angle = math.radians(1.5)
    return {"world": w, "bg": bg, "which": mix, "tint": tint, "sun": sun}


def light_key(W, fr, light):
    strength, tint, which, sun_e, sun_c, sun_d = LIGHTS[light]
    W["bg"].inputs["Strength"].default_value = strength; W["bg"].inputs["Strength"].keyframe_insert("default_value", frame=fr)
    W["which"].inputs[0].default_value = which; W["which"].inputs[0].keyframe_insert("default_value", frame=fr)
    W["tint"].inputs[7].default_value = (*tint, 1); W["tint"].inputs[7].keyframe_insert("default_value", frame=fr)
    s = W["sun"]
    s.data.energy = sun_e; s.data.keyframe_insert("energy", frame=fr)
    s.data.color = sun_c; s.data.keyframe_insert("color", frame=fr)
    s.rotation_euler = (-Vector(sun_d)).to_track_quat("-Z", "Y").to_euler(); s.keyframe_insert("rotation_euler", frame=fr)


# ----------------------------------------------------------------------------- the town square
def _gold():
    return S.flat("Gold", (0.95, 0.66, 0.22), 0.25, metal=1.0)


def crest(name, centre, r=0.55, mat=None):
    """Flat gold sun: a ring and sixteen rays, facing -Y, a few mm thick."""
    bm = bmesh.new()
    n = 48
    ro, ri = r * 0.55, r * 0.4
    outer = [bm.verts.new((ro * math.cos(2 * math.pi * k / n), 0, ro * math.sin(2 * math.pi * k / n))) for k in range(n)]
    inner = [bm.verts.new((ri * math.cos(2 * math.pi * k / n), 0, ri * math.sin(2 * math.pi * k / n))) for k in range(n)]
    for k in range(n):
        bm.faces.new((outer[k], outer[(k + 1) % n], inner[(k + 1) % n], inner[k]))
    for k in range(16):
        a = 2 * math.pi * k / 16
        c, s = math.cos(a), math.sin(a)
        p = [bm.verts.new((r * 0.6 * math.cos(a - 0.09), 0, r * 0.6 * math.sin(a - 0.09))),
             bm.verts.new((r * c, 0, r * s)),
             bm.verts.new((r * 0.6 * math.cos(a + 0.09), 0, r * 0.6 * math.sin(a + 0.09)))]
        bm.faces.new(p)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat or _gold())
    o = S.new_obj(name, me)
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.012
    o.location = centre
    return o


def town_square():
    coll = S.collection("Square")
    planks = S.pbr("Planks", "brown_planks_05", 1.6, tint=(0.62, 0.45, 0.3))
    velvet = S.pbr("Velvet", "velour_velvet", 0.8, tint=(0.75, 0.05, 0.07))
    gold = _gold()
    R = {}
    S.grid("Cobbles", 90, 90, 1, 1, S.pbr("Cobbles", "cobblestone_floor_001", 2.2), coll)
    # stage: deck, red velvet skirt, gold trim, steps at the front centre
    R["deck"] = S.box("Deck", (-STAGE_W / 2, FRONT, STAGE_H - 0.08), (STAGE_W / 2, -FRONT, STAGE_H), planks, coll, bevel=0.01)
    S.box("Skirt", (-STAGE_W / 2 + 0.02, FRONT + 0.02, 0), (STAGE_W / 2 - 0.02, -FRONT - 0.02, STAGE_H - 0.08), velvet, coll)
    S.box("Trim", (-STAGE_W / 2, FRONT - 0.015, STAGE_H - 0.13), (STAGE_W / 2, FRONT + 0.01, STAGE_H - 0.09), gold, coll)
    rise = STAGE_H / STEP_N
    for k in range(STEP_N):
        y1 = FRONT - (STEP_N - 1 - k) * STEP_RUN
        S.box(f"Step{k}", (-0.75, y1 - STEP_RUN, 0), (0.75, y1 + 0.001, (k + 1) * rise), planks, coll, bevel=0.008)
    # banner frame + velvet banner + gold crest
    post = S.flat("Post", (0.18, 0.11, 0.06), 0.6)
    by = -FRONT - 0.12
    for x in (-2.65, 2.65):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=3.9, vertices=16, location=(x, by, STAGE_H + 1.95))
        o = bpy.context.active_object; o.data.materials.append(post); S.link(o, coll)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=5.6, vertices=16, location=(0, by, STAGE_H + 3.85), rotation=(0, math.radians(90), 0))
    o = bpy.context.active_object; o.data.materials.append(post); S.link(o, coll)
    ban = S.grid("Banner", 5.0, 3.2, 24, 1, velvet, coll)
    ban.rotation_euler = (math.radians(90), 0, 0); ban.location = (0, by + 0.02, STAGE_H + 2.05)
    # gentle folds
    wv = ban.modifiers.new("folds", "WAVE"); wv.use_x = True; wv.use_y = False; wv.height = 0.03; wv.width = 0.35; wv.narrowness = 1.2; wv.speed = 0
    crest("Crest", (0, by - 0.03, STAGE_H + 2.15), 0.85, gold)
    S.box("BannerHem", (-2.5, by - 0.035, STAGE_H + 0.44), (2.5, by - 0.015, STAGE_H + 0.5), gold, coll)
    # podium
    wood = S.flat("PodiumWood", (0.2, 0.11, 0.06), 0.45, coat=0.3)
    S.box("Podium", (PODIUM.x - 0.38, PODIUM.y - 0.25, STAGE_H), (PODIUM.x + 0.38, PODIUM.y + 0.25, STAGE_H + 1.1), wood, coll, bevel=0.01)
    S.box("PodiumCloth", (PODIUM.x - 0.28, PODIUM.y - 0.265, STAGE_H + 0.25), (PODIUM.x + 0.28, PODIUM.y - 0.25, STAGE_H + 1.0), velvet, coll)
    crest("PodiumCrest", (PODIUM.x, PODIUM.y - 0.275, STAGE_H + 0.72), 0.2, gold)
    # bleachers: stepped tiers behind the standing rows
    for k in range(1, BLEACH_N + 1):
        y0 = BLEACH_Y0 - (k - 1) * BLEACH_DEPTH
        S.box(f"Tier{k}", (-8.0, y0 - BLEACH_DEPTH, 0), (8.0, y0, k * BLEACH_RISE), planks, coll)
    # bunting: triangle flags on three sagging lines
    R["bunting"] = bunting(coll, [((-2.65, by, STAGE_H + 3.8), (-6.5, -7.0, 4.4)), ((2.65, by, STAGE_H + 3.8), (6.5, -7.0, 4.4)),
                                  ((-2.65, by, STAGE_H + 3.8), (2.65, by, STAGE_H + 3.8))])
    for x in (-6.5, 6.5):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=4.5, vertices=12, location=(x, -7.0, 2.25))
        o = bpy.context.active_object; o.data.materials.append(post); S.link(o, coll)
    # torches on the stage corners (lit at night)
    R["torches"] = [torch(f"Torch{k}", (x, FRONT + 0.2, STAGE_H), coll) for k, x in enumerate((-STAGE_W / 2 + 0.2, STAGE_W / 2 - 0.2))]
    R["coll"] = coll
    return R


def bunting(coll, lines):
    cols = [S.flat(f"Flag{k}", c, 0.7) for k, c in enumerate(((0.9, 0.65, 0.12), (0.7, 0.06, 0.06), (0.9, 0.9, 0.86), (0.1, 0.25, 0.6)))]
    bm = bmesh.new()
    me = bpy.data.meshes.new("Bunting")
    for m in cols:
        me.materials.append(m)
    k = 0
    for a, b in lines:
        a, b = Vector(a), Vector(b)
        n = int((b - a).length / 0.32)
        d = (b - a).normalized()
        for i in range(1, n):
            t = i / n
            sag = math.sin(t * math.pi) * (0.35 if abs(a.y - b.y) < 0.1 else 0.9)
            p = a.lerp(b, t) - Vector((0, 0, sag))
            v = [bm.verts.new(p - d * 0.11), bm.verts.new(p + d * 0.11), bm.verts.new(p - Vector((0, 0, 0.28)))]
            f_ = bm.faces.new(v); f_.material_index = k % 4; k += 1
    bm.to_mesh(me); bm.free()
    o = S.new_obj("Bunting", me, coll)
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.004
    return o


def torch(name, base, coll):
    wood = S.flat(name + "_pole", (0.15, 0.09, 0.05), 0.7)
    fire = S.flat(name + "_fire", (1.0, 0.6, 0.2), 0.5)
    b = fire.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.5, 0.15, 1); b.inputs["Emission Strength"].default_value = 30.0
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=1.4, vertices=10, location=(base[0], base[1], base[2] + 0.7))
    p = bpy.context.active_object; p.data.materials.append(wood); S.link(p, coll)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(base[0], base[1], base[2] + 1.5))
    fl = bpy.context.active_object; fl.scale = (1, 1, 1.5); fl.data.materials.append(fire); S.link(fl, coll)
    L = bpy.data.objects.new(name + "_light", bpy.data.lights.new(name + "_light", "POINT")); S.link(L, coll)
    L.data.color = (1.0, 0.55, 0.25); L.data.shadow_soft_size = 0.1; L.location = (base[0], base[1], base[2] + 1.55)
    return {"flame": fl, "light": L, "mat": fire}


# ----------------------------------------------------------------------------- the vault
def vault():
    coll = S.collection("Vault")
    R = {}
    S.grid("VaultFloor", 30, 30, 1, 1, S.pbr("Bricks", "brick_floor", 1.4, tint=(0.7, 0.62, 0.55)), coll, z=0.0).location = VAULT
    chest = S.import_gltf("treasure_chest", coll, VAULT + Vector((0, 0.6, 0)), rot_z=0.0, scale=1.0)
    lid = next(o for o in chest.children_recursive if "lid" in o.name)
    lid.rotation_mode = "XYZ"
    R["chest"], R["lid"] = chest, lid
    R["crates"] = [S.import_gltf("wooden_crate_01", coll, VAULT + Vector((-1.6, 1.8, 0)), rot_z=0.4),
                   S.import_gltf("wooden_crate_01", coll, VAULT + Vector((1.7, 2.1, 0)), rot_z=-0.3)]
    gold = S.flat("Coin", (1.0, 0.72, 0.28), 0.18, metal=1.0)
    import random
    rnd = random.Random(5)
    for k in range(11):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.007, vertices=24,
                                            location=VAULT + Vector((rnd.uniform(-0.9, 0.9), rnd.uniform(-0.9, 0.2), 0.0035)),
                                            rotation=(rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(0, 6)))
        c = bpy.context.active_object; c.data.materials.append(gold); S.link(c, coll)
    spot = bpy.data.objects.new("VaultSpot", bpy.data.lights.new("VaultSpot", "SPOT")); S.link(spot, coll)
    spot.data.energy = 900; spot.data.color = (1.0, 0.8, 0.55); spot.data.spot_size = math.radians(55); spot.data.spot_blend = 0.6
    spot.data.shadow_soft_size = 0.25
    spot.location = VAULT + Vector((0.6, -1.6, 4.0))
    spot.rotation_euler = (VAULT + Vector((0, 0.2, 0.3)) - spot.location).to_track_quat("-Z", "Y").to_euler()
    moon = bpy.data.objects.new("VaultMoon", bpy.data.lights.new("VaultMoon", "AREA")); S.link(moon, coll)
    moon.data.energy = 250; moon.data.color = (0.55, 0.68, 1.0); moon.data.size = 1.5
    moon.location = VAULT + Vector((-3, 3, 3)); moon.rotation_euler = (VAULT - moon.location).to_track_quat("-Z", "Y").to_euler()
    R["spot"], R["moon"], R["coll"] = spot, moon, coll
    return R


def build_all():
    W = world()
    R = {"W": W, "square": town_square(), "vault": vault()}
    return R
