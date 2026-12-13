"""The cast: you, in a red fisherman sweater, cargo pants and boots. Built with the MakeHuman character
builder shared from ../quicksand."""
import bpy

import sets as S
import human

human.EXPRESSIONS.update({
    "fedup": {"eyebrows-left-down": 0.9, "eyebrows-right-down": 0.9, "mouth-compression": 0.7, "eye-left-slit": 0.35,
              "eye-right-slit": 0.35, "nose-left-elevation": 0.3, "nose-right-elevation": 0.3, "mouth-depression": 0.4},
    "shock": {"mouth-open": 0.55, "eye-left-opened-up": 1.0, "eye-right-opened-up": 1.0, "eyebrows-left-inner-up": 0.8,
              "eyebrows-right-inner-up": 0.8, "eyebrows-left-up": 0.7, "eyebrows-right-up": 0.7},
    "tempted": {"eye-left-opened-up": 0.5, "eye-right-opened-up": 0.5, "mouth-corner-puller": 0.25, "eyebrows-left-extern-up": 0.4,
                "eyebrows-right-extern-up": 0.4, "mouth-open": 0.1},
    "smug": {"mouth-corner-puller": 0.55, "eye-left-slit": 0.4, "eye-right-slit": 0.4, "eyebrows-left-extern-up": 0.2},
    "grin": {"mouth-corner-puller": 0.75, "eye-left-slit": 0.2, "eye-right-slit": 0.2, "eyebrows-left-extern-up": 0.3,
             "eyebrows-right-extern-up": 0.3},
    "effort": {"mouth-compression": 0.8, "eyebrows-left-down": 0.7, "eyebrows-right-down": 0.7, "eye-left-slit": 0.5,
               "eye-right-slit": 0.5, "nose-left-elevation": 0.4, "nose-right-elevation": 0.4},
    "dismay": {"eyebrows-left-inner-up": 1.0, "eyebrows-right-inner-up": 1.0, "mouth-depression": 0.8, "mouth-open": 0.15,
               "eye-left-opened-up": 0.3, "eye-right-opened-up": 0.3},
    "deadpan": {"eye-left-slit": 0.45, "eye-right-slit": 0.45, "mouth-compression": 0.35, "mouth-depression": 0.25},
    "calm": {"mouth-compression": 0.15, "eyebrows-left-inner-up": 0.15, "eyebrows-right-inner-up": 0.15},
})

YOU = dict(skin="young_african_male", hair="short02", hair_tint=(0.03, 0.025, 0.02), brows="eyebrow001", eyes="brown",
           macro={"universal-male-young-averagemuscle-averageweight": 0.8, "universal-male-old-averagemuscle-averageweight": 0.2,
                  "african-male-young": 0.8, "african-male-old": 0.2},
           outfit=[("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.28, 0.18, 0.1), 0.0),
                   ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.2, 0.22, 0.16), 0.004),
                   ("shirts01/clothes/toigo_fisherman_sweater", "toigo_fisherman_sweater", (0.17, 0.012, 0.014), 0.008)])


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
    return {"You": ch}
