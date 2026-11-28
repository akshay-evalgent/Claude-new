"""The cast of "They Named Me Nobody": generic MakeHuman characters (CC0 data), built with
../quicksand/human.py exactly like the pool/apple/doghouse casts. Kids use MakeHuman's child macro
targets. The mayor's chain of office, the guards' helmets and the props are modelled here and ride
bones, like people.hard_hat / apple glasses."""
import math, os
import bpy
import bmesh
from mathutils import Vector, Matrix

import human
import sets as S
import people                      # ../pool: hard_hat(), sunglasses(), _ride_head(), mix, glasses

mix, glasses = people.mix, people.glasses
SYSC = "makehuman_system_assets/clothes/"
TEE = "shirts01/clothes/elvs_crude_t-shirt_male"             # takes a tint (the toigo tee does not)
TEE_F = "shirts01/clothes/joepal_crude_t-shirt_female"

# a laugh and a crying-laugh, added to the expression set before any character is built
human.EXPRESSIONS.setdefault("laugh", {"mouth-open": 0.55, "mouth-corner-puller": 1.0, "mouth-elevation": 0.3,
                                       "eye-left-slit": 0.65, "eye-right-slit": 0.65, "eyebrows-left-up": 0.3,
                                       "eyebrows-right-up": 0.3, "nose-left-elevation": 0.3, "nose-right-elevation": 0.3})
human.EXPRESSIONS.setdefault("yell", {"mouth-open": 0.85, "eyebrows-left-up": 0.6, "eyebrows-right-up": 0.6,
                                      "eye-left-opened-up": 0.5, "eye-right-opened-up": 0.5, "neck-platysma": 0.5})


def kid(sex="male", child=1.0, weight="averageweight", race="caucasian"):
    """MakeHuman 'child' is about 11 years old; blend a little toward 'young' for a taller kid."""
    young = max(0.0, 1.0 - child)
    return {f"universal-{sex}-child-averagemuscle-{weight}": child, f"universal-{sex}-young-averagemuscle-{weight}": young,
            f"{race}-{sex}-child": child, f"{race}-{sex}-young": young}


def _move_to_cast(ch):
    cast = S.collection("Cast")
    for o in ch["parts"] + [ch["arm"]]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        cast.objects.link(o)
    return ch


# ----------------------------------------------------------------------------- the people
def hero_kid():
    """'Nobody' at ten: charcoal tee, jeans-blue trousers, dark trainers."""
    ch = human.build_human(exact_hide=True, name="HeroKid", skin="young_caucasian_male", hair="short04",
                           hair_tint=(0.14, 0.09, 0.05), brows="eyebrow001", eyes="brown", macro=kid(child=0.92),
                           outfit=[(SYSC + "shoes02", "shoes02", None, 0.0),
                                   ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.16, 0.22, 0.34), 0.004),
                                   (TEE, "elvs_crude_t-shirt_male", (0.09, 0.09, 0.1), 0.008)])
    return _move_to_cast(ch)


def hero_adult():
    """The same boy, years later: same colours, a shadow of stubble-age."""
    ch = human.build_human(exact_hide=True, name="Hero", skin="young_caucasian_male", hair="short04",
                           hair_tint=(0.14, 0.09, 0.05), brows="eyebrow001", eyes="brown", macro=mix(0.85, 0.15),
                           outfit=[(SYSC + "shoes02", "shoes02", None, 0.0),
                                   ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.16, 0.22, 0.34), 0.004),
                                   (TEE, "elvs_crude_t-shirt_male", (0.09, 0.09, 0.1), 0.008)])
    return _move_to_cast(ch)


def friend():
    """'Brave': blue tee, cargo shorts look."""
    ch = human.build_human(exact_hide=True, name="Friend", skin="young_african_male", hair="short02",
                           hair_tint=(0.04, 0.03, 0.03), brows="eyebrow006", eyes="brown",
                           macro=kid(child=0.9, race="african"),
                           outfit=[(SYSC + "shoes01", "shoes01", None, 0.0),
                                   ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.42, 0.38, 0.28), 0.004),
                                   (TEE, "elvs_crude_t-shirt_male", (0.08, 0.3, 0.75), 0.008)])
    return _move_to_cast(ch)


def sister():
    """'Clever': green tee, ponytail."""
    ch = human.build_human(exact_hide=True, name="Sister", skin="young_caucasian_female", hair="ponytail01",
                           hair_tint=(0.16, 0.1, 0.06), brows="eyebrow002", eyes="brown", macro=kid("female", 0.95),
                           outfit=[(SYSC + "shoes05", "shoes05", None, 0.0),
                                   ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.3, 0.26, 0.22), 0.004),
                                   (TEE_F, "joepal_crude_t-shirt_female", (0.12, 0.5, 0.25), 0.008)])
    return _move_to_cast(ch)


def mayor():
    """Big, older, red suit, a fedora, a gold chain of office."""
    ch = human.build_human(exact_hide=True, name="Mayor", skin="old_caucasian_male", hair="short01",
                           hair_tint=(0.55, 0.53, 0.5), hair_recolor=True, brows="eyebrow010", eyes="blue",
                           macro=mix(0.25, 0.75, weight="maxweight"),
                           outfit=[(SYSC + "shoes02", "shoes02", None, 0.0),
                                   (SYSC + "male_elegantsuit01", "male_elegantsuit01", (0.62, 0.05, 0.06), 0.004),
                                   (SYSC + "fedora01", "fedora01", (0.08, 0.07, 0.07), 0.004)])
    chain_of_office(ch, "Mayor")
    return _move_to_cast(ch)


def yeller():
    """The voice from the back row: mustard tee, flat cap."""
    ch = human.build_human(exact_hide=True, name="Yeller", skin="middleage_caucasian_male", hair="short03",
                           hair_tint=(0.3, 0.2, 0.12), brows="eyebrow003", eyes="brown", macro=mix(0.5, 0.5),
                           outfit=[(SYSC + "shoes01", "shoes01", None, 0.0),
                                   ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.3, 0.3, 0.32), 0.004),
                                   (TEE, "elvs_crude_t-shirt_male", (0.85, 0.62, 0.08), 0.008),
                                   ("hats01/clothes/jujube_newsboy_cap", "jujube_newsboy_cap", (0.25, 0.22, 0.2), 0.004)])
    return _move_to_cast(ch)


def guard(i):
    ch = human.build_human(exact_hide=True, name=f"Guard{i}", skin=("middleage_african_male", "middleage_caucasian_male")[i % 2],
                           hair="short02", hair_tint=(0.06, 0.05, 0.04), brows="eyebrow006", eyes="brown",
                           macro=mix(0.6, 0.4, muscle="maxmuscle"),
                           outfit=[("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.12, 0.1, 0.08), 0.0),
                                   (SYSC + "male_worksuit01", "male_worksuit01", (0.28, 0.3, 0.34), 0.004)])
    helmet(ch, f"Guard{i}")
    return _move_to_cast(ch)


# crowd variety: (sex, skin, hair, hair tint, macro, shirt tint, trousers tint)
CROWD_SPECS = [
    ("male", "young_caucasian_male", "short02", (0.2, 0.13, 0.07), mix(0.9, 0.1), (0.7, 0.12, 0.1), (0.2, 0.22, 0.28)),
    ("female", "young_african_female", "afro01", (0.03, 0.02, 0.02), mix(0.85, 0.15, sex="female"), (0.92, 0.75, 0.2), (0.15, 0.15, 0.18)),
    ("male", "middleage_asian_male", "short03", (0.04, 0.04, 0.04), mix(0.5, 0.5), (0.15, 0.4, 0.62), (0.35, 0.3, 0.24)),
    ("female", "middleage_caucasian_female", "bob02", (0.45, 0.3, 0.15), mix(0.45, 0.55, sex="female"), (0.52, 0.2, 0.55), (0.2, 0.2, 0.22)),
    ("male", "old_caucasian_male", "short01", (0.7, 0.68, 0.65), mix(0.1, 0.9, weight="maxweight"), (0.85, 0.85, 0.82), (0.3, 0.27, 0.22)),
    ("female", "young_caucasian_female2", "long01", (0.55, 0.38, 0.2), mix(0.9, 0.1, sex="female"), (0.25, 0.6, 0.35), (0.16, 0.2, 0.3)),
    ("male", "young_african_male", "short04", (0.03, 0.03, 0.03), mix(0.85, 0.15, muscle="maxmuscle"), (0.95, 0.45, 0.1), (0.25, 0.25, 0.27)),
    ("female", "old_asian_female", "bob01", (0.6, 0.6, 0.6), mix(0.15, 0.85, sex="female"), (0.3, 0.45, 0.75), (0.28, 0.24, 0.2)),
    ("male", "middleage_african_male", "short02", (0.03, 0.03, 0.03), mix(0.5, 0.5, weight="maxweight"), (0.9, 0.9, 0.88), (0.12, 0.14, 0.2)),
    ("female", "young_asian_female", "ponytail01", (0.04, 0.04, 0.04), mix(0.9, 0.1, sex="female"), (0.85, 0.3, 0.45), (0.2, 0.2, 0.24)),
]


def crowd_person(i):
    sex, skin, hair, ht, macro, shirt, pants = CROWD_SPECS[i % len(CROWD_SPECS)]
    tee = (TEE, "elvs_crude_t-shirt_male") if sex == "male" else (TEE_F, "joepal_crude_t-shirt_female")
    ch = human.build_human(exact_hide=True, name=f"Crowd{i}", skin=skin, hair=hair, hair_tint=ht,
                           hair_recolor=hair in ("short01", "bob01"), brows=("eyebrow001", "eyebrow002")[sex == "female"],
                           eyes="brown", macro=macro,
                           outfit=[(SYSC + ("shoes02" if sex == "male" else "shoes05"), "shoes02" if sex == "male" else "shoes05", None, 0.0),
                                   ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", pants, 0.004),
                                   (tee[0], tee[1], shirt, 0.008)])
    return _move_to_cast(ch)


# ----------------------------------------------------------------------------- modelled extras
def _bone_parent(ch, obj, bone):
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = ch["arm"]; obj.parent_type = "BONE"; obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw
    ch["parts"].append(obj)


def chain_of_office(ch, name):
    """A heavy gold chain draped over the shoulders with a medallion, riding the upper spine."""
    arm = ch["arm"]
    bpy.context.view_layer.update()
    neck = arm.matrix_world @ arm.data.bones["mixamorig:Neck"].head_local
    gold = S.flat(name + "_gold", (0.95, 0.68, 0.25), 0.22, metal=1.0)
    links = []
    n = 26
    for k in range(n):
        a = 2 * math.pi * k / n
        # an oval around the neck that dips at the front
        x = 0.16 * math.sin(a); y = -0.13 * math.cos(a) - 0.01
        z = -0.03 - 0.13 * max(0.0, math.cos(a)) ** 1.6
        bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.0045, major_segments=12, minor_segments=6,
                                         location=(neck.x + x, neck.y + y, neck.z + z),
                                         rotation=(math.radians(90), 0, a + (math.pi / 2 if k % 2 else 0)))
        links.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.042, depth=0.008, vertices=32,
                                        location=(neck.x, neck.y - 0.155, neck.z - 0.2), rotation=(math.radians(80), 0, 0))
    links.append(bpy.context.active_object)
    for o in links:
        o.data.materials.append(gold)
    bpy.ops.object.select_all(action="DESELECT")
    for o in links:
        o.select_set(True)
    bpy.context.view_layer.objects.active = links[0]
    bpy.ops.object.join()
    chain = bpy.context.active_object; chain.name = name + "_chain"
    for p in chain.data.polygons:
        p.use_smooth = True
    _bone_parent(ch, chain, "mixamorig:Spine2")
    ch["chain"] = chain
    return chain


def helmet(ch, name):
    """Round guard's helmet (kettle hat): reuse the hard-hat shell builder, in steel."""
    hat = people.hard_hat(ch, name, col=(0.55, 0.57, 0.6))
    m = hat.data.materials[0]
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.35
    ch["helmet"] = hat
    return hat


def spear(name):
    """Shaft along local +Z from z=0 (butt) to 2.1 m, steel point on top."""
    wood = S.flat(name + "_shaft", (0.25, 0.15, 0.08), 0.6)
    steel = S.flat(name + "_point", (0.75, 0.77, 0.8), 0.25, metal=1.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=2.1, vertices=12, location=(0, 0, 1.05))
    sh = bpy.context.active_object; sh.data.materials.append(wood); sh.name = name + "_shaft"
    bpy.ops.mesh.primitive_cone_add(radius1=0.035, depth=0.24, vertices=12, location=(0, 0, 2.2))
    pt = bpy.context.active_object; pt.data.materials.append(steel); pt.name = name + "_point"
    root = bpy.data.objects.new(name, None); S.link(root)
    for o in (sh, pt):
        o.parent = root
    return root


def lantern(name, energy=25.0):
    """A hand lantern (iron cage, glowing glass) with a warm point light. Origin = handle."""
    iron = S.flat(name + "_iron", (0.05, 0.05, 0.05), 0.5, metal=1.0)
    glow = S.flat(name + "_glass", (1.0, 0.75, 0.4), 0.2)
    b = glow.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.62, 0.28, 1); b.inputs["Emission Strength"].default_value = 18.0
    root = bpy.data.objects.new(name, None); S.link(root)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.14, vertices=16, location=(0, 0, -0.16))
    g = bpy.context.active_object; g.data.materials.append(glow); g.parent = root
    for z in (-0.08, -0.24):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.02, vertices=16, location=(0, 0, z))
        c = bpy.context.active_object; c.data.materials.append(iron); c.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.005, location=(0, 0, -0.03), rotation=(math.radians(90), 0, 0))
    h = bpy.context.active_object; h.data.materials.append(iron); h.parent = root
    L = bpy.data.objects.new(name + "_light", bpy.data.lights.new(name + "_light", "POINT")); S.link(L)
    L.data.energy = energy; L.data.color = (1.0, 0.65, 0.35); L.data.shadow_soft_size = 0.04
    L.location = (0, 0, -0.16); L.parent = root
    return root


def gold_sack(name):
    """A bulging burlap sack, tied at the neck, gold coins showing. Origin = the knot (where it's held)."""
    burlap = S.flat(name + "_burlap", (0.42, 0.31, 0.18), 0.85)
    gold = S.flat(name + "_coin", (1.0, 0.72, 0.28), 0.18, metal=1.0)
    root = bpy.data.objects.new(name, None); S.link(root)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, segments=32, ring_count=16, location=(0, 0, -0.28))
    s = bpy.context.active_object; s.scale = (1.0, 0.85, 1.15); s.data.materials.append(burlap); s.parent = root
    for p in s.data.polygons:
        p.use_smooth = True
    d = s.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new(name + "_lumps", "CLOUDS"); tx.noise_scale = 0.08
    d.texture = tx; d.strength = 0.03
    bpy.ops.mesh.primitive_cone_add(radius1=0.07, radius2=0.03, depth=0.1, vertices=16, location=(0, 0, -0.05))
    n = bpy.context.active_object; n.data.materials.append(burlap); n.parent = root
    for k, (x, y, z, rx) in enumerate(((0.02, 0.01, -0.02, 0.4), (-0.03, -0.01, -0.01, -0.3), (0.0, 0.02, 0.0, 0.9))):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.006, vertices=24, location=(x, y, z), rotation=(rx, 0.3 * k, 0))
        c = bpy.context.active_object; c.data.materials.append(gold); c.parent = root
    return root
