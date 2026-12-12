"""The cast: you, in a check shirt, jeans and work boots (and later a red bike helmet). Built with the
MakeHuman character builder shared from ../quicksand."""
import bpy

import sets as S
import human

human.EXPRESSIONS.update({
    "scared": {"eyebrows-left-inner-up": 1.0, "eyebrows-right-inner-up": 1.0, "eye-left-opened-up": 0.8, "eye-right-opened-up": 0.8,
               "mouth-open": 0.22, "mouth-depression": 0.3},
    "squeeze": {"eye-left-closure": 1.0, "eye-right-closure": 1.0, "eyebrows-left-down": 0.8, "eyebrows-right-down": 0.8,
                "nose-left-elevation": 0.5, "nose-right-elevation": 0.5, "mouth-compression": 0.6},
    "calm": {"mouth-compression": 0.15, "eyebrows-left-inner-up": 0.15, "eyebrows-right-inner-up": 0.15},
    "dread": {"eyebrows-left-inner-up": 0.9, "eyebrows-right-inner-up": 0.9, "mouth-compression": 0.5, "eye-left-opened-up": 0.4,
              "eye-right-opened-up": 0.4},
    "gape": {"mouth-open": 0.75, "eye-left-opened-up": 1.0, "eye-right-opened-up": 1.0, "eyebrows-left-inner-up": 0.7,
             "eyebrows-right-inner-up": 0.7, "eyebrows-left-up": 0.6, "eyebrows-right-up": 0.6},
    "grin": {"mouth-corner-puller": 0.7, "eye-left-slit": 0.2, "eye-right-slit": 0.2, "eyebrows-left-extern-up": 0.3,
             "eyebrows-right-extern-up": 0.3},
    "effort": {"mouth-compression": 0.8, "eyebrows-left-down": 0.7, "eyebrows-right-down": 0.7, "eye-left-slit": 0.5,
               "eye-right-slit": 0.5, "nose-left-elevation": 0.4, "nose-right-elevation": 0.4},
    "deadpan": {"eye-left-slit": 0.45, "eye-right-slit": 0.45, "mouth-compression": 0.35, "mouth-depression": 0.25},
})

SYSC = "makehuman_system_assets/clothes/"
YOU = dict(skin="middleage_caucasian_male", hair="short02", hair_tint=(0.2, 0.13, 0.08), brows="eyebrow006", eyes="brown",
           macro={"universal-male-young-averagemuscle-averageweight": 0.55, "universal-male-old-averagemuscle-averageweight": 0.45,
                  "caucasian-male-young": 0.55, "caucasian-male-old": 0.45},
           outfit=[("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.32, 0.21, 0.12), 0.0),
                   (SYSC + "male_casualsuit03", "male_casualsuit03", None, 0.006)])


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
