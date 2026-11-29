"""The cast of "The Falling Elevator": one generic office worker (MakeHuman CC0 data), built with
../quicksand/human.py like the other shorts' casts."""
import bpy

import human
import sets as S
import people                      # ../pool: mix()

SYSC = "makehuman_system_assets/clothes/"


def worker():
    """Grey suit, white shirt, the commute face."""
    ch = human.build_human(exact_hide=True, name="Worker", skin="young_caucasian_male2", hair="short04",
                           hair_tint=(0.18, 0.11, 0.06), brows="eyebrow006", eyes="brown",
                           macro=people.mix(0.65, 0.35),
                           outfit=[(SYSC + "shoes02", "shoes02", None, 0.0),
                                   (SYSC + "male_casualsuit01", "male_casualsuit01", None, 0.004)])
    cast = S.collection("Cast")
    for o in ch["parts"] + [ch["arm"]]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        cast.objects.link(o)
    return ch
