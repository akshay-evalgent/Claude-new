"""The builder for "How A Pile Of Snow Becomes A Shelter": a generic MakeHuman (CC0) worker in navy
overalls and boots, built with ../quicksand/human.py like the other shorts."""
import human
import cast                         # ../nobody3d: _move_to_cast()
import people                       # ../pool: mix()

SYSC = "makehuman_system_assets/clothes/"
human.EXPRESSIONS.setdefault("cold", {"mouth-compression": 0.6, "mouth-retraction": 0.5, "eye-left-slit": 0.45,
                                      "eye-right-slit": 0.45, "eyebrows-left-down": 0.4, "eyebrows-right-down": 0.4,
                                      "nose-left-elevation": 0.3, "nose-right-elevation": 0.3})


def builder():
    return cast._move_to_cast(human.build_human(
        exact_hide=True, name="Builder", skin="middleage_african_male", hair="short02", hair_tint=(0.05, 0.04, 0.04),
        brows="eyebrow006", eyes="brown", macro=people.mix(0.6, 0.4, muscle="maxmuscle"),
        outfit=[("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.12, 0.1, 0.08), 0.0),
                (SYSC + "male_worksuit01", "male_worksuit01", (0.1, 0.2, 0.45), 0.004)]))
