"""The cast: you (a grey jumper, slippers, and later a blindfold), and the neighbours, every one of them
blindfolded by the end: the lady from across the street at your door, the mail carrier, a jogger and
the man mowing his lawn. Blindfolds are cloth bands fitted round each head at eye level."""
import math, random
import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix

import sets as S
import human
import geo as G

human.EXPRESSIONS.update({
    "scared": {"eyebrows-left-inner-up": 1.0, "eyebrows-right-inner-up": 1.0, "eye-left-opened-up": 0.8, "eye-right-opened-up": 0.8,
               "mouth-open": 0.22, "mouth-depression": 0.3},
    "squeeze": {"eye-left-closure": 1.0, "eye-right-closure": 1.0, "eyebrows-left-down": 0.8, "eyebrows-right-down": 0.8,
                "nose-left-elevation": 0.5, "nose-right-elevation": 0.5, "mouth-compression": 0.6},
    "wince_l": {"eye-left-closure": 1.0, "eyebrows-left-down": 0.9, "nose-left-elevation": 0.5, "mouth-left-pull-up": 0.4,
                "mouth-compression": 0.4, "eyebrows-right-inner-up": 0.6},
    "wince_r": {"eye-right-closure": 1.0, "eyebrows-right-down": 0.9, "nose-right-elevation": 0.5, "mouth-right-pull-up": 0.4,
                "mouth-compression": 0.4, "eyebrows-left-inner-up": 0.6},
    "calm": {"mouth-compression": 0.15, "eyebrows-left-inner-up": 0.15, "eyebrows-right-inner-up": 0.15},
    "dread": {"eyebrows-left-inner-up": 0.9, "eyebrows-right-inner-up": 0.9, "mouth-compression": 0.5, "eye-left-opened-up": 0.4,
              "eye-right-opened-up": 0.4},
})

SYSC = "makehuman_system_assets/clothes/"
YOU = dict(skin="young_asian_male", hair="short04", hair_tint=(0.05, 0.04, 0.035), brows="eyebrow003", eyes="brown",
           macro={"universal-male-young-averagemuscle-averageweight": 0.8, "universal-male-old-averagemuscle-averageweight": 0.2,
                  "asian-male-young": 0.8, "asian-male-old": 0.2},
           outfit=[("shoes01/clothes/toigo_mj_cloth_shoes", "toigo_mj_cloth_shoes", (0.22, 0.2, 0.19), 0.0),
                   ("pants01/clothes/toigo_wool_pants", "toigo_wool_pants", (0.24, 0.24, 0.27), 0.004),
                   ("shirts01/clothes/toigo_fisherman_sweater", "toigo_fisherman_sweater", (0.6, 0.57, 0.52), 0.008)])
LADY = dict(skin="old_caucasian_female", hair="bob01", hair_tint=(0.62, 0.6, 0.58), hair_recolor=True, brows="eyebrow009", eyes="blue",
            macro={"universal-female-old-averagemuscle-averageweight": 1.0, "caucasian-female-old": 1.0},
            outfit=[("shoes01/clothes/toigo_flats", "toigo_flats", (0.3, 0.14, 0.17), 0.0),
                    (SYSC + "female_elegantsuit01", "female_elegantsuit01", (0.6, 0.48, 0.68), 0.013)])
MAIL = dict(skin="middleage_african_male", hair="short02", hair_tint=(0.04, 0.035, 0.03), brows="eyebrow001", eyes="brown",
            macro={"universal-male-young-averagemuscle-averageweight": 0.4, "universal-male-old-averagemuscle-averageweight": 0.6,
                   "african-male-young": 0.4, "african-male-old": 0.6},
            outfit=[("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.07, 0.06, 0.05), 0.0),
                    (SYSC + "male_worksuit01", "male_worksuit01", (0.4, 0.5, 0.66), 0.004),
                    ("hats01/clothes/jujube_newsboy_cap", "jujube_newsboy_cap", (0.1, 0.13, 0.26), 0.006)])
JOG = dict(skin="young_caucasian_female", hair="ponytail01", hair_tint=(0.5, 0.33, 0.16), brows="eyebrow001", eyes="green",
           macro={"universal-female-young-averagemuscle-averageweight": 1.0, "caucasian-female-young": 1.0},
           outfit=[("shoes01/clothes/toigo_mj_cloth_shoes", "toigo_mj_cloth_shoes", (0.9, 0.9, 0.9), 0.0),
                   (SYSC + "female_sportsuit01", "female_sportsuit01", (0.85, 0.32, 0.28), 0.004)])
MOW = dict(skin="middleage_caucasian_male", hair="short01", hair_tint=(0.25, 0.18, 0.12), brows="eyebrow006", eyes="blue",
           macro={"universal-male-young-averagemuscle-averageweight": 0.3, "universal-male-old-averagemuscle-averageweight": 0.7,
                  "caucasian-male-young": 0.3, "caucasian-male-old": 0.7},
           outfit=[("shoes01/clothes/toigo_ankle_boots_male", "toigo_ankle_boots_male", (0.3, 0.2, 0.12), 0.0),
                   ("pants01/clothes/cortu_jeans_shorts", "cortu_jeans_shorts", (0.3, 0.42, 0.62), 0.004),
                   ("shirts01/clothes/namuhekam_male_polo_shirt", "namuhekam_male_polo_shirt", (0.2, 0.5, 0.3), 0.008)])
BLINDFOLD_COL = {"You": (0.02, 0.02, 0.025), "Lady": (0.24, 0.03, 0.12), "Mail": (0.03, 0.05, 0.12),
                 "Jogger": (0.02, 0.02, 0.02), "Mower": (0.55, 0.04, 0.03)}


def cloth(name, col):
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 120.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    nt.links.new(S._mix(nt, S._math(nt, "MULTIPLY", w.outputs["Fac"], 0.25), col, tuple(c * 0.6 for c in col)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    b.inputs["Sheen Weight"].default_value = 0.6
    return m


def _parent_keep(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def blindfold(ch, name, col, press=0.018):
    """A cloth band round the head at eye level (over the hair), knotted at the back with two tails.
    Hangs from an empty (the 'slip' pivot) parented to the head bone. Returns (pivot, band)."""
    bpy.context.view_layer.update()
    eyes = ch["eyes"]
    ev = np.array([tuple(eyes.matrix_world @ v.co) for v in eyes.data.vertices])
    E = Vector(ev.mean(axis=0))
    arm = ch["arm"]
    hb = arm.matrix_world @ arm.data.bones["mixamorig:Head"].head_local
    C = Vector((hb.x, E.y + 0.07, E.z))                     # band centre: behind the eyes
    nb = 48
    from mathutils.bvhtree import BVHTree

    def bvh(o):
        mw = o.matrix_world
        return BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])

    tb = bvh(ch["body"])
    th = bvh(ch["hair"]) if ch["hair"] is not None else None
    skin, hair = [], []
    for k in range(nb):
        a = -math.pi + 2 * math.pi * (k + 0.5) / nb
        d = Vector((math.cos(a), math.sin(a), 0))
        rs, rh = [], []
        for dz in (-0.012, 0.0, 0.012, 0.024, 0.036, 0.048):
            o = Vector((C.x, C.y, E.z + dz))
            hit = tb.ray_cast(o, d, 0.25)                    # from inside: the skull, not the ears
            if hit[0] is not None and dz < 0.03:
                rs.append(hit[3])
            if th is not None:
                hh = th.ray_cast(o + d * 0.25, -d, 0.25)     # from outside: the outer layer of hair
                if hh[0] is not None:
                    rh.append(0.25 - hh[3])
        skin.append(max(rs) if rs else 0.0)
        hair.append(max(rh) if rh else 0.0)
    have = [k for k in range(nb) if skin[k] > 0]
    for k in range(nb):                                      # rays that went through an eye socket
        if skin[k] == 0 and have:
            a_ = max([h for h in have if h < k] or [have[-1] - nb])
            b_ = min([h for h in have if h > k] or [have[0] + nb])
            t = (k - a_) / (b_ - a_)
            skin[k] = skin[a_ % nb] * (1 - t) + skin[b_ % nb] * t
    rad = []
    for k in range(nb):
        a = -math.pi + 2 * math.pi * (k + 0.5) / nb
        back = max(0.0, math.sin(a))                         # 0 at the face, 1 at the back of the head
        lim = skin[k] + 0.003 + press * back                 # the band presses the hair down
        rad.append(max(skin[k] + 0.003, min(hair[k] + 0.001, lim)))
    need = [skin[k] + 0.0025 for k in range(nb)]
    for _ in range(3):                                       # smooth, never into the skin
        sm = [(rad[i - 1] + 2 * rad[i] + rad[(i + 1) % nb]) / 4 for i in range(nb)]
        rad = [max(sm[i], need[i]) for i in range(nb)]
    if __import__('os').environ.get('BF_DEBUG'):
        for k in range(0, nb, 2):
            print('bin %2d a %4.0f skin %.3f hair %.3f rad %.3f' % (k, math.degrees(-math.pi + 2 * math.pi * (k + 0.5) / nb), skin[k], hair[k], rad[k]))
    bm = bmesh.new()
    rows = []                                                # bottom, middle, top: edges tuck in like cloth
    rnd = random.Random(len(name))
    for k in range(nb):
        a = -math.pi + 2 * math.pi * (k + 0.5) / nb
        d = Vector((math.cos(a), math.sin(a), 0))
        back = max(0.0, d.y)                                 # rides a little higher at the back
        zc = E.z + 0.004 + 0.01 * back
        wob = 0.0012 * math.sin(5 * a + rnd.random() * 6)
        ring = []
        for dz, dr in ((-0.026, -0.0035), (0.0, 0.0), (0.026, -0.0045)):
            p = Vector((C.x, C.y, 0)) + d * (rad[k] + dr + wob)
            ring.append(bm.verts.new((p.x, p.y, zc + dz + 0.002 * math.sin(3 * a))))
        rows.append(ring)
    for k in range(nb):
        a, b = rows[k], rows[(k + 1) % nb]
        for j in range(2):
            f = bm.faces.new((a[j], b[j], b[j + 1], a[j + 1])); f.smooth = True
    # knot and tails at the back (+Y)
    kb = Vector((C.x, C.y + rad[int(nb * 0.75) % nb] + 0.005, E.z + 0.024))
    G.add_sphere(bm, kb, 0.012, 0, 10, 6, (1.3, 0.7, 1.0))
    for sx in (-1, 1):
        a0 = kb + Vector((0.008 * sx, 0.005, -0.01))
        a1 = kb + Vector((0.03 * sx, 0.03, -0.12))
        v = [bm.verts.new(a0 + Vector((-0.012, 0, 0))), bm.verts.new(a0 + Vector((0.012, 0, 0))),
             bm.verts.new(a1 + Vector((0.014, 0, 0))), bm.verts.new(a1 + Vector((-0.014, 0, 0)))]
        bm.faces.new(v)
    band = G.mesh_obj(name + "_blindfold", bm, [cloth(name + "_blindfold_cloth", col)], S.collection("Cast"))
    sol = band.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.003; sol.offset = 1.0
    piv = bpy.data.objects.new(name + "_blindpivot", None); S.link(piv, S.collection("Cast"))
    piv.location = C
    _parent_keep(piv, arm, "mixamorig:Head")
    band.parent = piv
    band.matrix_parent_inverse = piv.matrix_world.inverted()
    ch["parts"].append(band)
    return piv, band


def build():
    out = {}
    for key, spec in (("You", YOU), ("Lady", LADY), ("Mail", MAIL), ("Jogger", JOG), ("Mower", MOW)):
        sp = dict(spec)
        outfit = sp.pop("outfit")
        ch = human.build_human(exact_hide=True, name=key, outfit=outfit, **sp)
        piv, band = blindfold(ch, key, BLINDFOLD_COL[key], 0.05 if key == "Lady" else 0.024)
        ch["blind_pivot"], ch["blindfold"] = piv, band
        coll = S.collection("Cast")
        for o in ch["parts"] + [ch["arm"]]:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
        out[key] = ch
    return out
