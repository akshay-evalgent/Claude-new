"""The cast: you, in a green polo shirt, grey wool trousers and ankle boots. Built with the MakeHuman character
builder shared from ../quicksand. The armature hangs from an empty, "Ride", which follows the house while
you are inside it as it moves."""
import bpy

import sets as S
import human

human.EXPRESSIONS.update({
    "shock": {"mouth-open": 0.55, "eye-left-opened-up": 1.0, "eye-right-opened-up": 1.0, "eyebrows-left-inner-up": 0.8,
              "eyebrows-right-inner-up": 0.8, "eyebrows-left-up": 0.7, "eyebrows-right-up": 0.7},
    "smug": {"mouth-corner-puller": 0.55, "eye-left-slit": 0.4, "eye-right-slit": 0.4, "eyebrows-left-extern-up": 0.2},
    "grin": {"mouth-corner-puller": 0.75, "eye-left-slit": 0.2, "eye-right-slit": 0.2, "eyebrows-left-extern-up": 0.3,
             "eyebrows-right-extern-up": 0.3},
    "effort": {"mouth-compression": 0.8, "eyebrows-left-down": 0.7, "eyebrows-right-down": 0.7, "eye-left-slit": 0.5,
               "eye-right-slit": 0.5, "nose-left-elevation": 0.4, "nose-right-elevation": 0.4},
    "dismay": {"eyebrows-left-inner-up": 1.0, "eyebrows-right-inner-up": 1.0, "mouth-depression": 0.8, "mouth-open": 0.15,
               "eye-left-opened-up": 0.3, "eye-right-opened-up": 0.3},
    "deadpan": {"eye-left-slit": 0.45, "eye-right-slit": 0.45, "mouth-compression": 0.35, "mouth-depression": 0.25},
    "calm": {"mouth-compression": 0.15, "eyebrows-left-inner-up": 0.15, "eyebrows-right-inner-up": 0.15},
    "worried": {"eyebrows-left-inner-up": 0.8, "eyebrows-right-inner-up": 0.8, "mouth-compression": 0.5, "eye-left-opened-up": 0.4,
                "eye-right-opened-up": 0.4},
})

YOU = dict(skin="young_caucasian_male2", hair="short04", hair_tint=(0.2, 0.12, 0.07), brows="eyebrow001", eyes="blue",
           macro={"universal-male-young-averagemuscle-averageweight": 0.7, "universal-male-old-averagemuscle-averageweight": 0.3,
                  "caucasian-male-young": 0.7, "caucasian-male-old": 0.3},
           outfit=[("shoes01/clothes/toigo_ankle_boots_male", "toigo_ankle_boots_male", (0.24, 0.15, 0.09), 0.0),
                   ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.2, 0.2, 0.21), 0.004),
                   ("shirts01/clothes/namuhekam_male_polo_shirt", "namuhekam_male_polo_shirt", (0.03, 0.2, 0.12), 0.008)])


def parent_to_bone(o, arm, bone):
    """Hang o from a pose bone, keeping where it is now."""
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def build():
    sp = dict(YOU)
    outfit = sp.pop("outfit")
    ch = human.build_human(exact_hide=True, name="You", outfit=outfit, **sp)
    coll = S.collection("Cast")
    for o in ch["parts"] + [ch["arm"]]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    ride = bpy.data.objects.new("Ride", None); S.link(ride, coll)
    ch["arm"].parent = ride
    ch["ride"] = ride
    return {"You": ch}
