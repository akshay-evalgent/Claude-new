"""The new faces for "They Voted Me Out" (generic MakeHuman CC0 characters via ../quicksand/human.py).
The mayor and the ten crowd variants are ../nobody3d/cast.py's; props are modelled here."""
import math
import bpy
from mathutils import Vector

import human
import sets as S
import cast                         # ../nobody3d: mayor(), crowd_person(), lantern(), gold_sack(); adds laugh/yell
import people                       # ../pool: mix()

mix = people.mix
SYSC = "makehuman_system_assets/clothes/"
TEE = "shirts01/clothes/elvs_crude_t-shirt_male"
TEE_F = "shirts01/clothes/joepal_crude_t-shirt_female"
human.EXPRESSIONS.setdefault("whistle", {"mouth-pursing": 1.0, "mouth-compression": 0.3, "eyebrows-left-up": 0.4,
                                         "eyebrows-right-up": 0.4, "eye-left-slit": 0.2, "eye-right-slit": 0.2})
human.EXPRESSIONS.setdefault("sad", {"eyebrows-left-inner-up": 0.9, "eyebrows-right-inner-up": 0.9, "mouth-depression": 0.6,
                                     "eye-left-slit": 0.35, "eye-right-slit": 0.35})


def hero():
    """'Me': early twenties, teal tee, cargo trousers, boots."""
    return cast._move_to_cast(human.build_human(
        exact_hide=True, name="Me", skin="young_caucasian_male", hair="short02", hair_tint=(0.22, 0.13, 0.07),
        brows="eyebrow001", eyes="brown", macro=mix(0.95, 0.05, weight="minweight"),
        outfit=[("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.3, 0.2, 0.12), 0.0),
                ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.38, 0.35, 0.27), 0.004),
                (TEE, "elvs_crude_t-shirt_male", (0.06, 0.38, 0.42), 0.008)]))


def mother():
    return cast._move_to_cast(human.build_human(
        exact_hide=True, name="Mother", skin="middleage_caucasian_female", hair="bob02", hair_tint=(0.25, 0.16, 0.1),
        brows="eyebrow002", eyes="brown", macro=mix(0.4, 0.6, sex="female"),
        outfit=[(SYSC + "shoes05", "shoes05", None, 0.0),
                ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.2, 0.2, 0.24), 0.004),
                (TEE_F, "joepal_crude_t-shirt_female", (0.55, 0.28, 0.42), 0.008)]))


def baker():
    """Round, floury white, grey hair."""
    return cast._move_to_cast(human.build_human(
        exact_hide=True, name="Baker", skin="middleage_caucasian_male", hair="short01", hair_tint=(0.62, 0.6, 0.57),
        hair_recolor=True, brows="eyebrow010", eyes="blue", macro=mix(0.4, 0.6, weight="maxweight"),
        outfit=[(SYSC + "shoes02", "shoes02", None, 0.0),
                ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.85, 0.83, 0.78), 0.004),
                (TEE, "elvs_crude_t-shirt_male", (0.95, 0.94, 0.9), 0.008)]))


def whistler():
    """Lanky, polo shirt, flat cap."""
    return cast._move_to_cast(human.build_human(
        exact_hide=True, name="Whistler", skin="young_asian_male", hair="short03", hair_tint=(0.05, 0.05, 0.05),
        brows="eyebrow006", eyes="brown", macro=mix(0.7, 0.3, weight="minweight"),
        outfit=[(SYSC + "shoes01", "shoes01", None, 0.0),
                ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.3, 0.25, 0.2), 0.004),
                ("shirts01/clothes/namuhekam_male_polo_shirt", "namuhekam_male_polo_shirt", (0.55, 0.62, 0.2), 0.008),
                ("hats01/clothes/jujube_newsboy_cap", "jujube_newsboy_cap", (0.3, 0.26, 0.22), 0.004)]))


# ----------------------------------------------------------------------------- props
def scroll(name):
    """The mayor's list: a paper sheet between two wooden rollers. Origin = centre; long side along X."""
    root = bpy.data.objects.new(name, None); S.link(root)
    paper = S.flat(name + "_paper", (0.93, 0.88, 0.74), 0.8)
    wood = S.flat(name + "_wood", (0.32, 0.18, 0.08), 0.5)
    s = S.grid(name + "_sheet", 0.32, 0.42, 1, 1, paper); s.parent = root
    s.rotation_euler = (math.radians(90), 0, 0)
    for z in (0.21, -0.21):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.015, depth=0.38, vertices=12, location=(0, 0, z), rotation=(0, math.radians(90), 0))
        r = bpy.context.active_object; r.data.materials.append(wood); r.parent = root
    return root


def loaf(name, burnt=False):
    """A bloomer loaf with slashes; burnt = charcoal-black and smoking hot."""
    col = (0.04, 0.03, 0.025) if burnt else (0.62, 0.36, 0.12)
    m = S.flat(name + "_crust", col, 0.75 if burnt else 0.45, coat=0.0 if burnt else 0.35)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, segments=32, ring_count=16, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name; o.scale = (1.7, 0.85, 0.7); o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    d = o.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new(name + "_t", "CLOUDS"); tx.noise_scale = 0.05
    d.texture = tx; d.strength = 0.012
    return o


def bag(name):
    """A canvas duffel hanging from its strap. Origin = where the hand holds the strap."""
    canvas = S.flat(name + "_canvas", (0.42, 0.36, 0.22), 0.85)
    root = bpy.data.objects.new(name, None); S.link(root)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.5, vertices=24, location=(0, 0, -0.3), rotation=(0, math.radians(90), 0))
    b = bpy.context.active_object; b.data.materials.append(canvas); b.parent = root
    bev = b.modifiers.new("round", "BEVEL"); bev.width = 0.06; bev.segments = 4
    for p in b.data.polygons:
        p.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.01, location=(0, 0, -0.1), rotation=(0, math.radians(90), 0))
    s = bpy.context.active_object; s.data.materials.append(canvas); s.parent = root; s.scale = (1, 1, 1.3)
    return root
