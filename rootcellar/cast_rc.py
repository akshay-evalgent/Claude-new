"""The builder for "How A Hole In Your Yard Becomes A Fridge": the same generic MakeHuman (CC0) worker in
navy overalls as ../snowshelter (cast_sn.builder()), plus a "hot" expression for the 35°C beat."""
import human
import cast_sn

human.EXPRESSIONS.setdefault("hot", {"mouth-open": 0.22, "eye-left-slit": 0.55, "eye-right-slit": 0.55,
                                     "eyebrows-left-inner-up": 0.6, "eyebrows-right-inner-up": 0.6,
                                     "mouth-depression": 0.3, "neck-platysma": 0.3})


def builder():
    return cast_sn.builder()
