"""The runner for "How A Man Can Train His Body To Run Like A Cheetah": a generic, athletic young
MakeHuman (CC0) man in a plain blue tee, dark running shorts and plain trainers, built with
../quicksand/human.py like the other shorts. The trainers use the shoes05 mesh with a plain procedural
material (its own texture carries a stripe pattern), so nothing on him carries a logo."""
import human
import cast                         # ../nobody3d: _move_to_cast()
import sets as S
import cast_rc                      # noqa: F401  (../rootcellar: adds the "hot" expression)

SYSC = "makehuman_system_assets/clothes/"
MACRO = {"universal-male-young-maxmuscle-minweight": 0.95, "universal-male-old-maxmuscle-minweight": 0.05,
         "african-male-young": 0.95, "african-male-old": 0.05}
human.EXPRESSIONS.setdefault("effort", {"eyebrows-left-down": 0.7, "eyebrows-right-down": 0.7, "eye-left-slit": 0.4,
                                        "eye-right-slit": 0.4, "mouth-open": 0.25, "mouth-retraction": 0.5,
                                        "nose-left-elevation": 0.3, "nose-right-elevation": 0.3, "neck-platysma": 0.6})
human.EXPRESSIONS.setdefault("puff", {"mouth-open": 0.4, "eyebrows-left-inner-up": 0.5, "eyebrows-right-inner-up": 0.5,
                                      "eye-left-slit": 0.3, "eye-right-slit": 0.3})


def trainer_material(name, upper=(0.85, 0.16, 0.01), sole=(0.92, 0.92, 0.9)):
    """Plain trainers: a coloured upper over a white sole (split by the undeformed height of the shoe)."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    is_sole = S._math(nt, "LESS_THAN", sep.outputs[2], 0.2)
    nt.links.new(S._mix(nt, is_sole, upper, sole), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    b.inputs["Sheen Weight"].default_value = 0.3
    return m


def runner():
    ch = cast._move_to_cast(human.build_human(
        exact_hide=True, name="Runner", skin="young_african_male", hair="short02", hair_tint=(0.04, 0.03, 0.03),
        brows="eyebrow006", eyes="brown", macro=MACRO,
        outfit=[(SYSC + "shoes05", "shoes05", None, 0.0),
                ("pants01/clothes/cortu_jeans_shorts", "cortu_jeans_shorts", (0.05, 0.05, 0.06), 0.004),
                ("shirts01/clothes/elvs_crude_t-shirt_male", "elvs_crude_t-shirt_male", (0.01, 0.07, 0.4), 0.008)]))
    tm = trainer_material("Runner_trainers")
    for o in ch["parts"]:
        if o.type == "MESH" and "shoes05" in o.name:
            o.data.materials.clear(); o.data.materials.append(tm)
    # keep the shin skin above the low trainers: hidden there, it opens a hole as the ankle flexes
    body = ch["body"]
    g = body.vertex_groups["hidden"]
    g.remove([v.index for v in body.data.vertices if 0.09 < v.co.z < 0.42])
    muscle_glow(ch)
    return ch


def muscle_glow(ch):
    """Glowing muscle fibres on the skin, in three channels keyed per shot: ch["glow"]["legs"] (thighs
    and calves), ["calf"] (calves and Achilles) and ["arms"]. Weights come from the rig's vertex groups."""
    body = ch["body"]
    me = body.data
    gid = {g.name: g.index for g in body.vertex_groups}
    chans = {"legs": ("UpLeg", "Leg"), "calf": ("Leg",), "arms": ("Arm", "ForeArm", "Shoulder")}
    atts = {k: me.attributes.new("glow_" + k, "FLOAT", "POINT") for k in chans}
    for v in me.vertices:
        w = {}
        for g in v.groups:
            nm = body.vertex_groups[g.group].name.replace("mixamorig:", "").replace("Left", "").replace("Right", "")
            w[nm] = w.get(nm, 0.0) + g.weight
        for k, bones in chans.items():
            atts[k].data[v.index].value = min(1.0, sum(w.get(b, 0.0) for b in bones))
    m = me.materials[0]
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 9.0; wave.inputs["Distortion"].default_value = 4.0
    nt.links.new(tc.outputs["Generated"], wave.inputs["Vector"])
    fib = S._math(nt, "ADD", 0.3, S._math(nt, "MULTIPLY", wave.outputs["Fac"], 1.0))
    total, socks = None, {}
    for k in chans:
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "glow_" + k
        v = nt.nodes.new("ShaderNodeValue"); v.name = v.label = "Glow_" + k; v.outputs[0].default_value = 0.0
        socks[k] = v.outputs[0]
        term = S._math(nt, "MULTIPLY", a.outputs["Fac"], v.outputs[0])
        total = term if total is None else S._math(nt, "ADD", total, term)
    nt.links.new(S._math(nt, "MULTIPLY", total, fib), b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (1.0, 0.3, 0.04, 1)
    ch["glow"] = socks
    ch["skin_mat"] = m
