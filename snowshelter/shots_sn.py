"""The build, the performance, props, callouts and cameras for "How A Pile Of Snow Becomes A Shelter".
Like ../doghouse/shots.py: the digging is cutter sizes keyed per shot; poses from poses_sn.py."""
import math, random
import bpy
from mathutils import Vector, Quaternion

import sets as S
import field as FD
import actor as A
import poses_sn as P
from actor import V, fwd, left, ease, lerp, key_xf, bone_world, look_at, yaw_to
from timeline import FPS, SHOTS, SHOT, END, f

M = FD.M


def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def U(name, fr):
    a, b = ends(name)
    return (fr - a) / max(1, b - a)


def frames(name, step):
    a, b = ends(name)
    out = list(range(a, b + 1, step))
    if out[-1] != b:
        out.append(b)
    return out


def constant(idb, paths=None):
    ad = idb.animation_data
    if not (ad and ad.action):
        return
    act = ad.action
    curves = list(act.fcurves) if hasattr(act, "fcurves") and act.fcurves else [
        fc for layer in getattr(act, "layers", []) for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in curves:
        if paths is None or any(p in fc.data_path for p in paths):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def key_scale(obj, fr, s):
    obj.scale = (s, s, s) if isinstance(s, (int, float)) else s; obj.keyframe_insert("scale", frame=fr)


# ============================================================================= the build
def perform(rig):
    R = rig["sets"]
    B = rig["builder"]
    want = rig["want"]
    views = {n: v for n, t0, t1, v in SHOTS}
    names = [n for n, *_ in SHOTS]
    ext = {n for n, v in views.items() if v == "ext"}
    cut = {n for n, v in views.items() if v == "cut"}
    last = f(END)
    t_of = lambda fr: fr / FPS

    def from_(name):
        return set(names[names.index(name):])

    # ---------------------------------------------------------------- the mound grows, then settles
    mo = R["mound"]
    key_scale(mo, 1, 0.35); key_scale(mo, ends("pile")[1], 0.35)
    a, b = ends("mound"); key_scale(mo, a, 0.35); key_scale(mo, b, 1.0)
    a, b = ends("wait"); key_scale(mo, a, 1.0); key_scale(mo, b, (1.0, 1.0, 0.97)); key_scale(mo, last, (1.0, 1.0, 0.97))
    want([mo], from_("pile"))
    # cutters: on from their step onward; the section only in the cutaways
    mods = R["mods"]
    for name, t0, t1, v in SHOTS:
        fr = f(t0)
        for key, on in (("cav", name in from_("hollow") or name == "outside"), ("tun", name in from_("tunnel")),
                        ("vent", name in from_("vent")), ("sec", v == "cut")):
            mods[key].show_render = on; mods[key].keyframe_insert("show_render", frame=fr)
            mods[key].show_viewport = on; mods[key].keyframe_insert("show_viewport", frame=fr)
    bench = R["bench"]
    bm_sec = bench.modifiers["section"]
    for name, t0, t1, v in SHOTS:
        bm_sec.show_render = v == "cut"; bm_sec.keyframe_insert("show_render", frame=f(t0))
    constant(mo, ["show_render", "show_viewport"]); constant(bench, ["show_render"])
    tun = R["tun"]
    a, b = ends("tunnel")
    for fr, sy in ((1, 0.05), (a, 0.05), (F("tunnel", 0.9), 1.0), (last, 1.0)):
        key_scale(tun, fr, (1.0, sy, 1.0))
    cav = R["cav"]
    for fr, s in ((1, 0.3), (ends("hollow")[0], 0.72), (ends("hollow")[1], 0.93), (F("hit", 0.55), 1.0), (last, 1.0)):
        key_scale(cav, fr, s)
    for fr, s in ((1, (1, 1, 0.02)), (ends("bench")[0], (1, 1, 0.02)), (F("bench", 0.6), (1, 1, 1.0)), (last, (1, 1, 1.0))):
        key_scale(bench, fr, s)
    want([bench], from_("bench") - {"outside"})
    want([R["haze"]], {"bench"})
    vent = R["vent"]
    for fr, s in ((1, (1, 1, 0.001)), (F("vent", 0.45), (1, 1, 0.001)), (F("vent", 0.6), (1, 1, 1.0)), (last, (1, 1, 1.0))):
        key_scale(vent, fr, s)

    # ---------------------------------------------------------------- the sticks go in one by one
    sticks = R["sticks"]
    near = sorted(sticks, key=lambda s: (s[1] - Vector((2.0, -0.6, 1.0))).length)
    a, b = ends("sticks")
    order = {id(s[0]): k for k, s in enumerate(near)}
    for st, surf, n in sticks:
        k = order[id(st)]
        appear = a + int((b - a) * 0.9 * k / len(sticks))
        out = surf + n * 0.31
        for fr, d, s in ((1, 0.3, 0.0), (appear - 1, 0.3, 0.0), (appear, 0.3, 1.0), (appear + 5, 0.0, 1.0), (last, 0.0, 1.0)):
            st.location = (surf - n * FD.WALL) + n * 0.26 + n * d      # inner end pokes 5 cm into the cave
            st.keyframe_insert("location", frame=fr); key_scale(st, fr, s if s else 0.001)
        want([st], from_("sticks") - ({n_ for n_ in cut} if surf.x < -0.5 else set()))

    # ---------------------------------------------------------------- the spade: dug in, then leaning on the mound
    sp = R["props"]["spade"]
    lean_lo, lean_hi = Vector((2.25, 0.2, 0.0)), Vector((2.0, 0.5, 1.05))
    P.tool_at(sp, 1, lean_lo, lean_hi, *P.SPADE)
    want([o for o in sp.children_recursive if o.type == "MESH"], {"pile", "mound", "wait", "sticks", "tunnel", "outside"})

    # ---------------------------------------------------------------- the builder
    stand_at = Vector((2.0, -0.2, 0.0))
    yaw_m = yaw_to(stand_at, M)
    for fr in frames("storm", 3):
        u = U("storm", fr)
        p = Vector((1.6 - 0.5 * u, -2.6 + 0.9 * u, 0.0))
        B.pose(fr, p, -30 + 25 * u, lambda a_, fr=fr, u=u: P.cold(a_, t_of(fr), look=(4, -30 + 60 * u)))
        B.face(fr, cold=1.0)
    # pile + mound: shovelling, the blade biting at the mound's foot and throwing onto it
    for name in ("pile", "mound"):
        a, b = ends(name)
        for k, fr in enumerate(range(a, b + 1, 6)):
            down = k % 2 == 0
            base = stand_at + Vector((0, 0, 0))
            blade = (stand_at + (M - stand_at).normalized() * 0.75) + Vector((0, 0, 0.02 if down else 0.55))
            handle = blade + Vector((0.32, -0.25, 0.85)) if down else blade + Vector((0.42, -0.1, 0.55))

            def body(a_, down=down, blade=blade, handle=handle):
                P.dig(a_, down, blade, handle)
            B.pose(fr, base, yaw_m, body)
            P.tool_at(sp, fr, blade, handle, *P.SPADE)
            B.face(fr, strain=0.7 if down else 0.3)
    P.tool_at(sp, ends("mound")[1] + 1, lean_lo, lean_hi, *P.SPADE)
    # wait: on the stump, arms crossed, cold
    stump_top = Vector((2.4, -0.2, 0.47))
    for fr in frames("wait", 6):
        B.pose(fr, stump_top + Vector((0, 0, 0.02)), yaw_to(stump_top, M + Vector((0, -1.5, 0))),
               lambda a_, fr=fr: P.sit(a_, t_of(fr), "crossed", look=(-4, 6 * math.sin(t_of(fr)))), seated=True)
        B.face(fr, cold=0.8, blink=1.0 if fr == F("wait", 0.6) else 0.0)
    # sticks: walks along pushing the sticks in
    a, b = ends("sticks")
    for fr in range(a, b + 1, 2):
        k = min(len(near) - 1, int((fr - a) / max(1, (b - a) * 0.9) * len(near)))
        st, surf, n = near[k]
        stand = surf + Vector((n.x, n.y, 0)).normalized() * 0.55; stand.z = 0.0
        tgt = surf + n * (0.31 + 0.3 * max(0.0, 1 - ((fr - a) % 9) / 6.0))
        B.pose(fr, stand, yaw_to(stand, Vector((M.x, M.y, 0))), lambda a_, tgt=tgt: P.push_stick(a_, tgt))
        B.face(fr, strain=0.3)
    # tunnel: kneeling at the entrance face, clawing snow out
    mouth = Vector((0.0, M.y - FD.RY - 0.75, 0.0))
    for k, fr in enumerate(frames("tunnel", 4)):
        u = U("tunnel", fr)
        hips = Vector((0.0, mouth.y + 0.55 * u, 0.55))
        face_y = M.y - FD.RY + 0.1 + 0.9 * u
        sw = 0.12 * math.sin(k * 1.7)
        B.pose(fr, hips, 180, lambda a_, face_y=face_y, sw=sw: P.kneel(a_, 0, (0.18, face_y, 0.35 + sw), (-0.18, face_y - 0.05, 0.45 - sw)), seated=True)
        B.face(fr, strain=0.6)
    # hollow / hit / walls: inside, scraping the walls back to the sticks
    in_hips = Vector((0.25, M.y - 0.35, 0.55))
    for k, fr in enumerate(frames("hollow", 3) + frames("hit", 3)):
        name = "hollow" if fr <= ends("hollow")[1] else "hit"
        tip = ROOF_TIP(sticks)
        if name == "hit":
            u = U("hit", fr)
            hl = tip + Vector((0.12, -0.12, -0.2 - 0.08 * math.sin(fr * 0.5) * (u < 0.55)))
            hr = tip + Vector((0.2, -0.2, -0.4))
        else:
            sw = math.sin(k * 1.3)
            hl = M + Vector((0.6 + 0.2 * sw, 0.7, 0.9 + 0.3 * sw))
            hr = M + Vector((0.9, 0.3 - 0.2 * sw, 0.7))
        hp = in_hips if name == "hollow" else Vector((tip.x + 0.6, tip.y - 0.6, 0.55))
        B.pose(fr, hp, 180 + (35 if name == "hollow" else -20), lambda a_, hl=hl, hr=hr: P.kneel(a_, 0, hl, hr, look=(10, 0)), seated=True)
        B.face(fr, **({"strain": 0.6} if name == "hollow" or U("hit", fr) < 0.55 else {"shock": 0.4, "smug": 0.4}))
    for fr in frames("walls", 6):
        B.pose(fr, in_hips, 180 + 20 * math.sin(t_of(fr) * 0.8), lambda a_: P.kneel(a_, 0, in_hips + Vector((0.3, 0.2, -0.45)), in_hips + Vector((-0.2, 0.2, -0.45)), look=(18, 0)), seated=True)
        B.face(fr, smug=0.8)
    # bench: patting the bench into shape from the trench
    for k, fr in enumerate(frames("bench", 4)):
        top = FD.BENCH_H * min(1.0, U("bench", fr) / 0.6)
        pat = 0.05 * abs(math.sin(k * 1.9))
        B.pose(fr, Vector((0.35, M.y - 0.75, 0.55)), 180,
               lambda a_, top=top, pat=pat: P.kneel(a_, 0, M + Vector((0.6, 0.15, top + pat)), M + Vector((0.1, 0.1, top + 0.05 - pat))), seated=True)
        B.face(fr, strain=0.4)
    # vent: kneeling on the bench edge, pushing a stick up through the roof
    pole = rig["vent_stick"]
    for fr in frames("vent", 3):
        u = U("vent", fr)
        reach = M + Vector((0.1, 0.25, 1.2 + 0.4 * ease(u / 0.6)))
        B.pose(fr, Vector((0.35, M.y - 0.45, 0.55)), 180,
               lambda a_, reach=reach: P.kneel(a_, 0, reach + Vector((0.0, 0.0, -0.25)), reach, look=(40, 0)), seated=True)
        B.face(fr, strain=0.5 if u < 0.6 else 0.0, smug=0.0 if u < 0.6 else 0.6)
        pole.location = reach + Vector((0, 0, -0.35)); pole.keyframe_insert("location", frame=fr)
    want([pole], {"vent"})
    # door: dragging the pack into the entrance from inside
    pack = R["props"]["pack"]
    a, b = ends("door")
    key_xf(pack, 1, loc=(2.0, -1.0, 0.0), rot=(0, 0, 0.3)); key_xf(pack, a - 1, loc=(2.0, -1.0, 0.0), rot=(0, 0, 0.3))
    for fr in frames("door", 3):
        u = ease(U("door", fr) / 0.7)
        pp = Vector((0.0, M.y - FD.RY - 0.25 + 0.45 * u, 0.0))
        key_xf(pack, fr, loc=pp, rot=(0, 0, 0))
        B.pose(fr, Vector((0.25, M.y - 0.55, 0.55)), 0,
               lambda a_, pp=pp: P.kneel(a_, 0, pp + Vector((0.12, 0.1, 0.5)), pp + Vector((-0.12, 0.1, 0.5)), look=(-15, 0)), seated=True)
        B.face(fr, strain=0.5)
    want([o for o in pack.children_recursive if o.type == "MESH"], {"wait", "door", "inside", "candle", "melt"})
    want([o for o in R["props"]["stump"].children_recursive if o.type == "MESH"], {"wait"})
    # inside / candle / melt: on the bench
    lie_hips = Vector((0.35, M.y + 0.45, FD.BENCH_H + 0.12))
    for fr in frames("outside", 8) + frames("inside", 6):
        B.pose(fr, lie_hips, -90, lambda a_: P.lie(a_, FD.BENCH_H, "head", look=(0, -10)), seated=True, pitch=-90)
        B.face(fr, smug=0.7, calm=0.4)
    for fr in frames("candle", 4):
        u = U("candle", fr)
        B.pose(fr, Vector((0.2, M.y + 0.15, FD.BENCH_H + 0.05)), 180,
               lambda a_, u=u: _sit_candle(a_, u), seated=True)
        B.face(fr, smug=0.5 + 0.5 * ease((u - 0.4) / 0.3))
    for fr in frames("melt", 3):
        u = U("melt", fr)
        flinch = ease((u - 0.62) / 0.06)
        B.pose(fr, lie_hips, -90, lambda a_, flinch=flinch: P.lie(a_, FD.BENCH_H, "belly", look=(20 * flinch, -25 * flinch)), seated=True, pitch=-90)
        B.face(fr, **({"calm": 0.6} if u < 0.62 else {"shock": 1.0, "blink": 1.0 if u < 0.7 else 0.0}))
    want(B.data["parts"], set(names) - {"outside"})

    # ---------------------------------------------------------------- candle, drip, callouts, snowfall
    fl, L = R["props"]["flame"], R["props"]["candle_light"]
    cpos = M + Vector((0.95, 0.55, FD.BENCH_H + 0.21))
    fl.location = cpos; L.location = cpos + Vector((0, 0, 0.04))
    lit = F("candle", 0.45)
    for fr, e, s in ((1, 0.0, 0.001), (lit - 1, 0.0, 0.001), (lit, 6.0, 1.0), (last, 6.0, 1.0)):
        L.data.energy = e; L.data.keyframe_insert("energy", frame=fr); key_scale(fl, fr, (s, s, s * 2.2))
    constant(L.data)
    want([o for o in R["props"]["candle"].children_recursive if o.type == "MESH"], {"candle", "melt"})
    want([fl], {"candle", "melt"})
    dr = R["props"]["drip"]
    bpy.context.scene.frame_set(F("melt", 0.6))
    face = bone_world(B.arm, "mixamorig:Head").translation + Vector((0, 0, 0.1))
    roof_z = M.z + FD.RZ - FD.WALL - 0.15
    for fr, z, s in ((1, roof_z, 0.001), (F("melt", 0.25), roof_z, 0.001), (F("melt", 0.5), roof_z - 0.02, 1.0),
                     (F("melt", 0.62), face.z, 1.0), (F("melt", 0.64), face.z, 0.001)):
        key_xf(dr, fr, loc=(face.x, face.y, z), scale=s)
    want([dr], {"melt"})
    C = R["callouts"]
    for key, shots in (("2m", {"mound"}), ("2h", {"wait"}), ("30", {"sticks"}), ("-20", {"outside"}), ("0", {"inside"})):
        want(C[key], shots)
    want([R["snowfall"]], ext)


def ROOF_TIP(sticks):
    """The stick tip the 'hit' shot finds: a mid-height one on the visible (+X) side."""
    best = min(sticks, key=lambda s: abs(s[2].z - 0.5) + abs(s[2].x - 0.2) + (5 if s[2].y < 0.5 else 0))   # back wall
    st, surf, n = best
    return surf - n * FD.WALL


def _sit_candle(a, u):
    P.sit(a, 0, "hands", look=(-20, 30), feet=0.4)
    c = FD.M + Vector((0.95, 0.55, FD.BENCH_H + 0.2))
    reach = ease(u / 0.4) * (1 - ease((u - 0.6) / 0.3))
    a.hand("Right", a.W(0.25, -0.16, a.hips_w.z + 0.1).lerp(c + Vector((-0.06, -0.05, 0.02)), reach), pole=(-1.0, 0.2, -1.0))
    A.fingers(a.arm, 0.9)


# ============================================================================= cameras
def head_of(actor, fr):
    bpy.context.scene.frame_set(fr)
    return bone_world(actor.arm, "mixamorig:Head").translation + Vector((0, 0, 0.05))


def cam_plan(rig):
    B = rig["builder"]
    tip = ROOF_TIP(rig["sets"]["sticks"])
    mh = head_of(B, F("melt", 0.5))

    def push(a, b, ta, tb, lens=32):
        return lambda u, fr: (lerp(a, b, ease(u)), lerp(ta, tb, ease(u)), lens, 0.0)

    def follow(off_a, off_b, look_off=(0, 0, 0), lens=34):
        def fn(u, fr):
            h = head_of(B, fr)
            return (h + lerp(off_a, off_b, ease(u)), h + Vector(look_off), lens, 0.0)
        return fn
    Mz = M
    return {
        "storm": (follow(Vector((0.2, -4.4, 0.1)), Vector((0.1, -2.8, 0.0)), (0, 0, -0.3), 34), 4.0, 0.3),
        "pile": (push((5.6, -0.5, 1.55), (5.1, -0.4, 1.5), (1.1, 0.6, 0.75), (1.1, 0.7, 0.8), 28), None, 0.2),
        "mound": (push((6.4, -0.7, 2.0), (5.8, -0.6, 1.95), (0.9, 0.9, 1.05), (0.9, 0.95, 1.1), 26), None, 0.2),
        "wait": (push((-1.6, -5.0, 1.45), (-1.3, -4.4, 1.5), (1.3, 0.2, 0.9), (1.4, 0.3, 0.9), 30), None, 0.15),
        "sticks": (push((3.4, -2.6, 1.8), (3.0, -2.2, 1.75), Mz + Vector((0.8, -0.4, 1.0)), Mz + Vector((0.7, -0.3, 1.1)), 32), 4.0, 0.15),
        "tunnel": (push((-1.0, -3.6, 1.05), (-0.7, -3.0, 0.95), (0.0, -0.55, 0.5), (0.0, -0.4, 0.5), 30), 4.0, 0.15),
        "hollow": (push((-3.8, Mz.y - 1.7, 1.35), (-3.4, Mz.y - 1.4, 1.3), (0.35, Mz.y, 0.85), (0.4, Mz.y + 0.1, 0.85), 26), None, 0.15),
        "hit": (lambda u, fr: (lerp(tip + Vector((-0.55, -1.15, 0.2)), tip + Vector((-0.45, -0.9, 0.15)), ease(u)), tip, 30, 0.0), 2.8, 0.08),
        "walls": (push((-4.4, Mz.y - 0.6, 1.55), (-4.1, Mz.y - 0.4, 1.5), (0.4, Mz.y + 0.2, 0.9), (0.4, Mz.y + 0.2, 0.95), 24), None, 0.08),
        "bench": (push((-3.5, Mz.y - 1.9, 1.15), (-3.1, Mz.y - 1.6, 1.05), (0.45, Mz.y + 0.3, 0.45), (0.45, Mz.y + 0.35, 0.45), 28), 4.0, 0.08),
        "vent": (push((-3.3, Mz.y - 1.3, 0.85), (-3.0, Mz.y - 1.1, 0.8), (0.2, Mz.y + 0.15, 1.4), (0.2, Mz.y + 0.2, 1.6), 26), None, 0.08),
        "door": (push((-3.1, Mz.y - 2.5, 0.95), (-2.8, Mz.y - 2.3, 0.9), (0.0, Mz.y - 1.2, 0.45), (0.0, Mz.y - 1.1, 0.45), 28), 4.0, 0.08),
        "outside": (push((2.6, -7.8, 2.3), (2.1, -6.8, 1.9), Mz + Vector((0, 0, 1.3)), Mz + Vector((0, 0, 1.2)), 28), None, 0.3),
        "inside": (push((-3.2, Mz.y - 1.7, 1.65), (-2.8, Mz.y - 1.3, 1.45), (0.4, Mz.y + 0.45, 0.8), (0.45, Mz.y + 0.45, 0.75), 28), 4.0, 0.06),
        "candle": (push((-2.3, Mz.y - 1.0, 1.15), (-2.0, Mz.y - 0.8, 1.1), (0.65, Mz.y + 0.45, 0.75), (0.7, Mz.y + 0.5, 0.7), 32), 3.0, 0.06),
        "melt": (push(mh + Vector((-0.25, -0.95, 0.62)), mh + Vector((-0.2, -0.75, 0.5)), mh + Vector((0, 0, 0.18)), mh + Vector((0, 0, 0.05)), 30), 2.8, 0.05),
    }


def cameras(rig):
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    for name, t0, t1, v in SHOTS:
        fn, fstop, shake = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.02; cd.clip_end = 3000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        tgt = bpy.data.objects.new("Tgt_" + name, None); coll.objects.link(tgt)
        r = random.Random(hash(name) % 1000)
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            loc, g, lens, roll = fn(u, fr)
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + ph[0]) + 0.5 * math.sin(t * 5.3 + ph[1]),
                          math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 4.1 + ph[3]),
                          math.sin(t * 2.6 + ph[4]) + 0.5 * math.sin(t * 6.2 + ph[5]))) * 0.006 * shake
            cam.location = Vector(loc) + jit; cam.keyframe_insert("location", frame=fr)
            tgt.location = Vector(g); tgt.keyframe_insert("location", frame=fr)
            cam.rotation_euler = look_at(cam.location, g, roll); cam.keyframe_insert("rotation_euler", frame=fr)
            cd.lens = lens; cd.keyframe_insert("lens", frame=fr)
        if fstop:
            cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam
