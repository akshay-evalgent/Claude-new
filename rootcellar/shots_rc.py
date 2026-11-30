"""The build, the performance, props, air, callouts and cameras for "How A Hole In Your Yard Becomes A
Fridge". Like ../snowshelter/shots_sn.py: the digging is cutter sizes keyed per shot, the lining rises
behind a mask cutter, poses come from poses_rc.py.

The first shot ("hook") shows the finished cellar; the build then starts from bare lawn, so every
build channel is keyed with explicit interpolation: constant jumps at cuts, eases inside a step."""
import math, random
import bpy
from mathutils import Vector

import sets as S
import yard as Y
import actor as A
import poses_rc as P
from actor import fwd, left, ease, lerp, key_xf, bone_world, look_at, yaw_to
from timeline import FPS, SHOTS, SHOT, END, f

FLOOR = Y.FLOOR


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


def fcurves(idb):
    ad = idb.animation_data
    if not (ad and ad.action):
        return []
    act = ad.action
    if hasattr(act, "fcurves") and act.fcurves:
        return list(act.fcurves)
    return [fc for layer in getattr(act, "layers", []) for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


def constant(idb, paths=None):
    for fc in fcurves(idb):
        if paths is None or any(p in fc.data_path for p in paths):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def track(owner, path, keys, index=-1, idb=None):
    """keys: [(frame, value, interp)]; interp ('CONSTANT', 'LINEAR', 'BEZIER') applies from that key on.
    idb: the ID that owns the animation (for node sockets: the node tree)."""
    for fr, val, _ in keys:
        if index >= 0:
            getattr(owner, path)[index] = val
        else:
            setattr(owner, path, val)
        owner.keyframe_insert(path, index=index, frame=fr)
    want = {fr: it for fr, _, it in keys}
    for fc in fcurves(idb or owner):
        if fc.data_path.endswith(path) and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                it = want.get(int(round(kp.co.x)))
                if it:
                    kp.interpolation = it


def key_scale(obj, fr, s):
    obj.scale = (s, s, s) if isinstance(s, (int, float)) else s
    obj.keyframe_insert("scale", frame=fr)


# ============================================================================= the build
def perform(rig):
    R = rig["sets"]
    B = rig["builder"]
    want = rig["want"]
    views = {n: v for n, t0, t1, v in SHOTS}
    names = [n for n, *_ in SHOTS]
    cut = {n for n, v in views.items() if v == "cut"}
    last = f(END)
    t_of = lambda fr: fr / FPS
    st = lambda name: ends(name)[0]

    def from_(name):
        return set(names[names.index(name):]) | {"hook"}

    # ---------------------------------------------------------------- the cutaway: section on in "cut" shots
    for name, t0, t1, v in SHOTS:
        fr = f(t0)
        mods = [R["mods"]["sec"]] + [m for _, m in R["wall_mods"]] + [o.modifiers["section"] for o in R["frame"] + [R["cover"]]]
        for m in mods:
            m.show_render = v == "cut"; m.keyframe_insert("show_render", frame=fr)
            m.show_viewport = v == "cut"; m.keyframe_insert("show_viewport", frame=fr)
        for lg in R["logs"]:
            lg.scale.y = R["log_len"]["cut" if v == "cut" else "full"]; lg.keyframe_insert("scale", index=1, frame=fr)
        pit_on = name not in ("yard",)
        R["mods"]["pit"].show_render = pit_on; R["mods"]["pit"].keyframe_insert("show_render", frame=fr)
        R["mods"]["pit"].show_viewport = pit_on; R["mods"]["pit"].keyframe_insert("show_viewport", frame=fr)
        stairs_on = name in from_("stone")
        R["mods"]["stairs"].show_render = stairs_on; R["mods"]["stairs"].keyframe_insert("show_render", frame=fr)
        R["mods"]["stairs"].show_viewport = stairs_on; R["mods"]["stairs"].keyframe_insert("show_viewport", frame=fr)
        cm = R["cover"].modifiers["stairs"]
        cm.show_render = stairs_on; cm.keyframe_insert("show_render", frame=fr)
    for o in [R["block"], R["cover"]] + R["walls"] + R["frame"]:
        constant(o, ["show_render", "show_viewport"])
    for lg in R["logs"]:
        constant(lg, ["scale"])

    # ---------------------------------------------------------------- dig: the pit deepens
    pit = R["pit"]
    a, b = ends("dig")
    track(pit, "scale", [(1, 1.0, "CONSTANT"), (st("yard"), 0.02, "CONSTANT"), (a, 0.06, "LINEAR"), (b, 1.0, "CONSTANT")], index=2)
    depth_at = lambda fr: Y.DEPTH * (0.06 + 0.94 * min(1.0, max(0.0, (fr - a) / (b - a)))) if fr >= a else 0.06 * Y.DEPTH

    # ---------------------------------------------------------------- stone lining rises course by course
    mask = R["mask"]
    a, b = ends("stone")
    keys = [(1, 0.0, "CONSTANT"), (st("yard"), FLOOR, "CONSTANT")]
    courses = 9
    for k in range(courses + 1):
        keys.append((a + int((b - a) * 0.92 * k / courses), FLOOR + Y.DEPTH * k / courses, "CONSTANT"))
    track(mask, "location", keys, index=2)
    want(R["walls"], from_("stone"))
    want(R["frame"], from_("logs") - {"logs"})

    # ---------------------------------------------------------------- logs drop in, one by one
    a, b = ends("logs")
    for i, lg in enumerate(R["logs"]):
        x, y, z = lg.location
        land = a + 2 + int((b - a - 6) * i / len(R["logs"]))
        track(lg, "location", [(1, z, "CONSTANT"), (a, z + 0.7, "CONSTANT"), (land - 3, z + 0.7, "LINEAR"), (land, z, "CONSTANT")], index=2)
        for ix in (0, 2):     # unseen until it starts to fall
            track(lg, "scale", [(1, 1.0, "CONSTANT"), (a, 0.001, "CONSTANT"), (land - 3, 1.0, "CONSTANT")], index=ix)
    want(R["logs"], from_("logs"))

    # ---------------------------------------------------------------- soil heaped on the roof
    cov = R["cover"]
    a, b = ends("bury")
    track(cov, "scale", [(1, 1.0, "CONSTANT"), (a, 0.05, "BEZIER"), (F("bury", 0.85), 1.0, "CONSTANT")], index=2)
    want([cov], from_("bury"))

    # ---------------------------------------------------------------- pipes slide down through the roof
    for key in ("intake", "exhaust"):
        root = R["pipes"][key]["root"]
        z0 = root.location.z
        a, b = ends("pipes")
        delay = 0 if key == "intake" else 6
        track(root, "location", [(1, z0, "CONSTANT"), (a, z0 + 1.4, "BEZIER"), (a + 10 + delay, z0, "CONSTANT")], index=2)
        want(R["pipes"][key]["parts"], from_("pipes"))

    # ---------------------------------------------------------------- shelves, then food pops in
    a, b = ends("shelves")
    sh = R["shelves"]
    for i, o in enumerate(sh):
        pop = a + int(8 * i / len(sh))
        _pop(o, a, pop)
    want(sh, from_("shelves"))
    Fd = R["food"]
    groups = [[c for c in Fd["crates"]], Fd["baskets"], Fd["cabbages"], Fd["jars"], [Fd["lantern"]]]
    items = []
    for grp in groups:
        items += grp
    for i, o in enumerate(items):
        _pop(o, a, a + 10 + int((b - a - 16) * i / len(items)))
    for p, k in Fd["potatoes"]:
        _pop(p, a, a + 10 + int((b - a - 16) * (0.05 + 0.08 * k)))
    for c in Fd["carrots"]:
        _pop(c, a, a + 10 + int((b - a - 16) * 0.25))
    food_objs = [o for o in items if o.type == "MESH"] + [p for p, _ in Fd["potatoes"]]
    food_objs += [ch for o in items + Fd["carrots"] for ch in o.children_recursive if ch.type == "MESH"]
    want(food_objs, from_("shelves"))
    ab = Fd["apple_basket"]
    want([ch for ch in ab.children_recursive if ch.type == "MESH"], from_("shelves"))
    _pop(ab, a, a + 10 + int((b - a - 16) * 0.9))
    # lantern light
    L = Fd["lantern_light"]
    lit = {"hook", "shelves", "cool", "months", "apples", "sprout", "hot"}
    for name, t0, t1, v in SHOTS:
        L.data.energy = 6.0 if name in lit else 0.0
        L.data.keyframe_insert("energy", frame=f(t0))
    constant(L.data)
    # the fill light through the open section (cutaways only), the sun's season
    Fl = R["fill"]
    for name, t0, t1, v in SHOTS:
        Fl.data.energy = (260.0 if name in from_("logs") else 120.0) if v == "cut" else 0.0
        Fl.data.keyframe_insert("energy", frame=f(t0))
    constant(Fl.data)

    # ---------------------------------------------------------------- seasons
    flip = F("seasons", 0.42)
    Y.set_season(R, 1, "summer")
    Y.set_season(R, flip, "winter")
    Y.set_season(R, st("stone"), "summer")
    for idb in [R["W"]["world"].node_tree, R["W"]["sun"].data] + [m.node_tree for m in R["ground_mats"]]:
        constant(idb)
    sf = R["snowfall"]
    track(sf, "hide_render", [(1, True, "CONSTANT"), (flip, False, "CONSTANT"), (st("stone"), True, "CONSTANT")])

    # ---------------------------------------------------------------- the spade
    sp = R["props"]["spade"]
    sp_parts = [o for o in sp.children_recursive if o.type == "MESH"]
    want(sp_parts, {"yard", "dig", "bury"})

    # ---------------------------------------------------------------- the builder
    # hook: the finished cellar, arms crossed, pleased
    for fr in frames("hook", 4):
        B.pose(fr, Vector((0.3, 0.3, FLOOR)), 8, lambda a_, fr=fr: P.arms_crossed(a_, look=(2, -4 + 6 * math.sin(t_of(fr)))))
        B.face(fr, smug=0.8)
    # yard: on the lawn, the spade bites into the grass
    here = Vector((0.15, -0.55, 0.0))
    a, b = ends("yard")
    for k, fr in enumerate(frames("yard", 3)):
        u = U("yard", fr)
        push = ease((u - 0.25) / 0.35)
        blade = Vector((-0.2, -0.95, 0.05 - 0.22 * push))
        handle = blade + Vector((0.1, 0.25, 1.0))
        B.pose(fr, here, yaw_to(here, Vector((-0.2, -0.95, 0))) + 15, lambda a_, blade=blade, handle=handle, push=push: _stab(a_, blade, handle, push))
        P.tool_at(sp, fr, blade, handle, *P.SPADE)
        B.face(fr, strain=0.5 * push, smug=0.4 * (1 - push))
    # dig: in the pit, shovelling, sinking with the floor
    a, b = ends("dig")
    for k, fr in enumerate(range(a, b + 1, 5)):
        down = k % 2 == 0
        fz = -depth_at(fr)
        base = Vector((0.25, 0.35, fz))
        blade = Vector((-0.35, 0.7, fz + (0.02 if down else 0.6)))
        handle = blade + (Vector((0.35, -0.3, 0.85)) if down else Vector((0.45, -0.15, 0.5)))
        B.pose(fr, base, yaw_to(base, Vector((-0.35, 0.7, 0))), lambda a_, down=down, blade=blade, handle=handle: P.dig(a_, down, blade, handle))
        P.tool_at(sp, fr, blade, handle, *P.SPADE)
        B.face(fr, strain=0.8 if down else 0.4)
    if (b - a) % 5:
        fr = b; fz = -Y.DEPTH; base = Vector((0.25, 0.35, fz))
        blade = Vector((-0.35, 0.7, fz + 0.6)); handle = blade + Vector((0.45, -0.15, 0.5))
        B.pose(fr, base, yaw_to(base, Vector((-0.35, 0.7, 0))), lambda a_: P.dig(a_, False, blade, handle))
        P.tool_at(sp, fr, blade, handle, *P.SPADE)
    # ten / seasons: at the bottom, wiping his brow, then calm, looking up
    for fr in frames("ten", 3) + frames("seasons", 3):
        if fr <= ends("ten")[1]:
            u = U("ten", fr)
            k = ease(u / 0.25) * (1 - ease((u - 0.65) / 0.25))
            B.pose(fr, Vector((0.2, 0.35, FLOOR)), 0, lambda a_, fr=fr, k=k: P.wipe(a_, t_of(fr), k))
            B.face(fr, **({"exhale": 0.8} if 0.3 < u < 0.6 else {"calm": 0.8}))
        else:
            B.pose(fr, Vector((0.2, 0.35, FLOOR)), 0, lambda a_: P.hips(a_, look=(28, 0)))
            B.face(fr, calm=0.6, smug=0.4)
    # stone: lifting stones from a pile and setting them on the left wall
    stone = R["props"]["stone"]
    a, b = ends("stone")
    pile = Vector((-0.35, 1.05, FLOOR + 0.12))
    base = Vector((-0.35, 0.3, FLOOR))
    period = 20
    for fr in range(a, b + 1, 2):
        u = U("stone", fr)
        h = FLOOR + Y.DEPTH * min(1.0, 0.92 * u + 0.05)
        cyc = ((fr - a) % period) / period
        tgt = Vector((-Y.IN_X - 0.1, 0.25 + 0.15 * math.sin(fr * 0.31), min(h + 0.02, -0.15)))
        lift = pile.lerp(Vector((-0.6, 0.45, FLOOR + 1.25)), ease(cyc / 0.45))
        pos = lift.lerp(tgt, ease((cyc - 0.45) / 0.4)) if cyc > 0.45 else lift
        stone.location = pos; stone.rotation_euler = (0, 0, math.radians(90)); stone.keyframe_insert("location", frame=fr)
        stone.keyframe_insert("rotation_euler", frame=fr)
        lean = 35 * (1 - ease(cyc / 0.35)) + 10
        B.pose(fr, base, yaw_to(base, Vector((-1.0, 0.65, 0))), lambda a_, pos=pos, lean=lean: P.hold(a_, pos, 0.15, lean=lean, look=(-12, 0), along=Vector((0, 1, 0))))
        B.face(fr, strain=0.7 * (cyc < 0.45))
    want([stone], {"stone"})
    # logs: standing on the lawn beside the pit, hands on hips
    for fr in frames("logs", 4):
        B.pose(fr, Vector((-1.8, -0.95, 0.0)), 50, lambda a_: P.hips(a_, look=(-25, 0)))
        B.face(fr, smug=0.6)
    # bury: shovelling soil onto the roof from the lawn
    a, b = ends("bury")
    stand = Vector((-2.45, 0.55, 0.0))
    for k, fr in enumerate(frames("bury", 5)):
        down = k % 2 == 0
        blade = Vector((-2.05, 0.2, 0.03 if down else 0.6))
        handle = blade + (Vector((-0.32, 0.25, 0.85)) if down else Vector((-0.45, 0.15, 0.5)))
        B.pose(fr, stand, yaw_to(stand, Vector((0, 0, 0))), lambda a_, down=down, blade=blade, handle=handle: P.dig(a_, down, blade, handle))
        P.tool_at(sp, fr, blade, handle, *P.SPADE)
        B.face(fr, strain=0.7 if down else 0.3)
    # pipes / rise: in the room, watching the air
    for fr in frames("pipes", 4):
        u = U("pipes", fr)
        B.pose(fr, Vector((0.45, 0.45, FLOOR)), -25, lambda a_, u=u: P.watch(a_, look=(-10 + 30 * (1 - ease(u / 0.5)), -35)))
        B.face(fr, calm=0.6)
    for fr in frames("rise", 4):
        u = U("rise", fr)
        B.pose(fr, Vector((0.25, 0.35, FLOOR)), 10, lambda a_, u=u: P.watch(a_, look=(10 + 30 * ease(u), 20)))
        B.face(fr, calm=0.5, smug=0.3)
    # floor: kneeling, palm on the bare earth
    for k, fr in enumerate(frames("floor", 3)):
        pat = 0.03 * abs(math.sin(k * 0.9)) * (k < 12)
        B.pose(fr, Vector((0.05, 0.3, FLOOR + 0.36)), 15, lambda a_, pat=pat: P.touch_floor(a_, FLOOR, pat), seated=True)
        B.face(fr, calm=0.6)
    # shelves: hands on hips by the door, watching them fill
    for fr in frames("shelves", 4):
        B.pose(fr, Vector((0.72, 0.15, FLOOR)), 150, lambda a_: P.hips(a_, look=(5, 10)))
        B.face(fr, smug=0.7)
    # hot: outside in the sun, wiping his brow
    for fr in frames("hot", 3):
        u = U("hot", fr)
        k = ease(u / 0.2)
        B.pose(fr, Vector((-0.45, -2.75, 0.0)), 15, lambda a_, fr=fr, k=k: P.wipe(a_, t_of(fr), k))
        B.face(fr, hot=1.0)
    # cool: inside, arms crossed, pleased
    for fr in frames("cool", 3):
        B.pose(fr, Vector((0.3, 0.3, FLOOR)), -8, lambda a_, fr=fr: P.arms_crossed(a_, look=(0, 4 * math.sin(t_of(fr) * 2))))
        B.face(fr, smug=0.9, calm=0.3)
    # apples: carries the apple basket over and sets it beside the potatoes
    a, b = ends("apples")
    start, dest = Vector(ab.location), Vector((0.42, 1.12, FLOOR))
    stand = Vector((0.8, 0.7, FLOOR))
    yaw_ap = yaw_to(stand, dest)
    for fr in frames("apples", 2):
        u = U("apples", fr)
        up = stand + fwd(yaw_ap) * 0.4 + Vector((0, 0, 0.85))
        if u < 0.3:
            pos = start.lerp(up, ease(u / 0.3))
        else:
            pos = up.lerp(dest, ease((u - 0.3) / 0.35))
        key_xf(ab, fr, loc=pos)
        lean = 12 + 30 * ease((u - 0.3) / 0.35) if u < 0.75 else 42 - 30 * ease((u - 0.75) / 0.2)
        grip = pos + Vector((0, 0, 0.07))
        if u < 0.75:
            B.pose(fr, stand, yaw_ap, lambda a_, grip=grip, lean=lean: P.hold(a_, grip, 0.2, lean=lean, look=(-25, 0)))
        else:
            B.pose(fr, stand, yaw_ap, lambda a_, u=u: P.hips(a_, look=(-30, 0)))
        B.face(fr, strain=0.4 if u < 0.7 else 0.0, smug=0.0 if u < 0.7 else 0.6)
    key_xf(ab, 1, loc=start); key_xf(ab, a - 1, loc=start)
    # sprout: no actor in the close-up
    want(B.data["parts"], set(names) - {"months", "sprout"})

    # ---------------------------------------------------------------- sprouts grow on the potatoes
    a, b = ends("sprout")
    rnd = random.Random(8)
    for s_ in Fd["sprouts"]:
        g0 = a + int((b - a) * rnd.uniform(0.0, 0.35))
        g1 = g0 + int((b - a) * rnd.uniform(0.35, 0.55))
        d = Vector(s_["dir"])
        base = s_.location.copy() - d * 0.0
        L_ = rnd.uniform(1.0, 2.2)
        for fr, k in ((1, 0.001), (g0, 0.001), (g1, 1.0), (last, 1.0)):
            s_.scale = (0.6 + 0.4 * k, 0.6 + 0.4 * k, max(0.001, k * L_))
            s_.location = base + d * 0.025 * k * L_
            s_.keyframe_insert("scale", frame=fr); s_.keyframe_insert("location", frame=fr)
    want(Fd["sprouts"], {"sprout"})

    # ---------------------------------------------------------------- air: cold in low, warm out high
    air(R, want)

    # ---------------------------------------------------------------- props, callouts
    bar = R["props"]["bar"]
    a, b = ends("dig")
    for fr in range(a, b + 1, 2):
        key_xf(bar, fr, loc=(-1.62, Y.SEC_Y - 0.03, 0.0), scale=(1, 1, max(0.01, depth_at(fr))))
    a, b = ends("bury")
    for fr in range(a, b + 1, 2):
        key_xf(bar, fr, loc=(-0.95, Y.SEC_Y - 0.03, Y.LOG_R * 2 + 0.5 * ease(U("bury", fr) / 0.85)),
               scale=(1, 1, max(0.01, 0.5 * ease(U("bury", fr) / 0.85))))
    want(list(bar.children), {"dig", "bury"})
    want([R["props"]["damp"]], set())
    C = R["callouts"]
    for key, shots in (("2.5", {"dig"}), ("10", {"ten", "seasons"}), ("0.5", {"bury"}), ("35", {"hot"}),
                       ("10b", {"cool"}), ("months", {"months"}), ("eth", {"apples", "sprout"})):
        want(C[key], shots)
    for o in C["30"]:
        track(o, "hide_render", [(1, True, "CONSTANT"), (st("seasons"), False, "CONSTANT"), (flip, True, "CONSTANT")])
    for o in C["-10"]:
        track(o, "hide_render", [(1, True, "CONSTANT"), (flip, False, "CONSTANT"), (st("stone"), True, "CONSTANT")])
    rig["season_callouts"] = C["30"] + C["-10"]
    # callouts pop in a few frames after their shot starts
    for key, name in (("2.5", "dig"), ("10", "ten"), ("0.5", "bury"), ("35", "hot"), ("10b", "cool"), ("months", "months"), ("eth", "apples")):
        p0 = F(name, 0.15 if key != "eth" else 0.65)
        for o in C[key]:
            s = tuple(o.scale)
            for fr, k in ((1, 0.001), (p0, 0.001), (p0 + 4, 1.12), (p0 + 7, 1.0)):
                o.scale = tuple(x * k for x in s); o.keyframe_insert("scale", frame=fr)
            o.scale = s


def _pop(o, a, pop):
    """Hidden-by-scale from a (and before, except in the hook), popping to full size at `pop`."""
    s = tuple(o.scale)
    hook_end = ends("hook")[1]
    o.scale = s; o.keyframe_insert("scale", frame=1)
    o.scale = tuple(x * 0.001 for x in s); o.keyframe_insert("scale", frame=hook_end + 1)
    o.keyframe_insert("scale", frame=pop)
    o.scale = tuple(x * 1.15 for x in s); o.keyframe_insert("scale", frame=pop + 4)
    o.scale = s; o.keyframe_insert("scale", frame=pop + 7)
    for fc in fcurves(o):
        if fc.data_path == "scale":
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in (1, hook_end + 1):
                    kp.interpolation = "CONSTANT"


def _stab(a, blade, handle, push):
    """Standing over the spade, both hands on the handle, a foot on the blade's shoulder."""
    P.dig(a, False, blade, handle)
    A.spine(a.arm, 8 + 10 * push, 0, 0)
    A.head(a.arm, -25, 0, 0)


def air(R, want):
    """Motes on paths, keyed per frame: cold (blue) falls in through the intake and spreads along the
    floor; warm (orange) rises to the ceiling, up the exhaust and out into the sky."""
    ia, ea = Y.INTAKE, Y.EXHAUST
    pipes = R["pipes"]
    top_i = pipes["intake"]["z1"]; top_e = pipes["exhaust"]["z1"]
    cold_path = [Vector((ia.x - 0.25, ia.y, top_i + 0.9)), Vector((ia.x, ia.y, top_i + 0.25)), Vector((ia.x, ia.y, FLOOR + 0.3)),
                 Vector((ia.x + 0.3, ia.y + 0.2, FLOOR + 0.1)), Vector((0.75, 0.6, FLOOR + 0.12))]
    warm_path = [Vector((-0.2, 0.5, FLOOR + 0.9)), Vector((0.3, 0.8, -0.9)), Vector((ea.x - 0.05, ea.y - 0.05, -0.1)),
                 Vector((ea.x, ea.y, top_e - 0.05)), Vector((ea.x + 0.15, ea.y, top_e + 0.35)), Vector((ea.x + 0.5, ea.y, top_e + 1.6))]

    def along(path, p, jit):
        segs = [(path[i], path[i + 1]) for i in range(len(path) - 1)]
        lens = [(b - a).length for a, b in segs]
        d = p * sum(lens)
        for (a, b), L in zip(segs, lens):
            if d <= L:
                return a.lerp(b, d / L) + jit
            d -= L
        return path[-1] + jit

    def run(motes, path, shots, rate, inside):
        r = random.Random(len(path))
        jit = [Vector((r.uniform(-0.12, 0.12), r.uniform(-0.12, 0.12), r.uniform(-0.05, 0.05))) for _ in motes]
        for name in shots:
            for fr in frames(name, 1):
                for i, m in enumerate(motes):
                    p = (fr / FPS * rate + i / len(motes)) % 1.0
                    pos = along(path, p, jit[i] * (0.3 if inside(p) else 1.0))
                    sc = 0.001 if inside(p) else min(1.0, p * 12, (1 - p) * 8)
                    key_xf(m, fr, loc=pos, scale=max(0.001, sc))
        want(motes, set(shots))
    lens_c = [(cold_path[i + 1] - cold_path[i]).length for i in range(len(cold_path) - 1)]
    tot = sum(lens_c)
    c_in = lens_c[0] / tot, (lens_c[0] + lens_c[1]) / tot
    run(R["air"]["cold"], cold_path, ["pipes", "rise"], 0.32, lambda p: c_in[0] < p < c_in[1])
    lens_w = [(warm_path[i + 1] - warm_path[i]).length for i in range(len(warm_path) - 1)]
    totw = sum(lens_w)
    w_in = (lens_w[0] + lens_w[1]) / totw, (lens_w[0] + lens_w[1] + lens_w[2]) / totw
    run(R["air"]["warm"], warm_path, ["rise"], 0.3, lambda p: w_in[0] + 0.02 < p < w_in[1])
    # ethylene: from the apples to the potatoes
    eth = R["air"]["eth"]
    r = random.Random(3)
    for i, m in enumerate(eth):
        ph = r.uniform(0, 1)
        for name in ("apples", "sprout"):
            a, b = ends(name)
            for fr in frames(name, 1):
                if name == "apples" and U("apples", fr) < 0.6:
                    key_xf(m, fr, loc=(0.42, 1.12, FLOOR + 0.1), scale=0.001)
                    continue
                p = (fr / FPS * 0.35 + ph) % 1.0
                src = Vector((0.42 + r.uniform(-0.05, 0.05) * 0, 1.12, FLOOR + 0.14))
                dst = Vector((-0.12 + 0.2 * math.sin(i * 1.7), 1.15 + 0.06 * math.cos(i), FLOOR + 0.26))
                pos = src.lerp(dst, p) + Vector((0, 0, 0.12 * math.sin(p * math.pi) + 0.02 * math.sin(fr * 0.2 + i)))
                key_xf(m, fr, loc=pos, scale=min(1.0, p * 8, (1 - p) * 6) + 0.001)
    want(eth, {"apples", "sprout"})


# ============================================================================= cameras
def head_of(actor, fr):
    bpy.context.scene.frame_set(fr)
    return bone_world(actor.arm, "mixamorig:Head").translation + Vector((0, 0, 0.05))


def cam_plan(rig):
    B = rig["builder"]
    sy = Y.SEC_Y

    def push(a, b, ta, tb, lens=26):
        return lambda u, fr: (lerp(a, b, ease(u)), lerp(ta, tb, ease(u)), lens, 0.0)

    return {
        "hook": (push((0.25, -7.4, -0.5), (0.2, -6.3, -0.75), (0.15, 0.6, -1.25), (0.15, 0.6, -1.35), 24), None, 0.15),
        "yard": (push((2.1, -4.9, 0.85), (1.8, -4.4, 0.75), (0.0, -0.7, 0.75), (-0.05, -0.75, 0.65), 28), 4.0, 0.25),
        "dig": (push((-0.1, -6.0, -0.2), (-0.2, -6.9, -0.6), (-0.3, 0.4, -0.5), (-0.3, 0.4, -1.1), 24), None, 0.15),
        "ten": (push((0.1, -5.6, 0.8), (0.1, -5.2, -1.2), (0.05, 0.5, 0.2), (0.05, 0.5, -1.6), 24), None, 0.12),
        "seasons": (push((0.0, -8.6, -0.3), (0.0, -8.9, -0.35), (0.0, 0.5, -0.4), (0.0, 0.5, -0.45), 24), None, 0.08),
        "stone": (push((-0.55, -4.3, -1.0), (-0.45, -3.9, -1.0), (-0.65, 0.5, -1.35), (-0.6, 0.5, -1.2), 26), None, 0.1),
        "logs": (push((0.9, -4.4, 3.6), (0.8, -4.0, 3.3), (-0.3, 0.2, -1.2), (-0.3, 0.2, -1.0), 24), None, 0.15),
        "bury": (push((-1.4, -5.4, 0.95), (-1.35, -5.0, 0.85), (-1.25, 0.3, -0.05), (-1.25, 0.3, 0.05), 26), None, 0.12),
        "pipes": (push((-0.3, -5.6, -0.1), (-0.3, -5.3, -0.5), (-0.3, 0.4, -0.3), (-0.3, 0.4, -1.4), 24), None, 0.1),
        "rise": (push((0.3, -5.4, -1.3), (0.35, -5.8, 0.4), (0.3, 0.5, -1.4), (0.4, 0.6, 0.6), 24), None, 0.1),
        "floor": (push((0.25, -2.6, FLOOR + 0.42), (0.2, -2.2, FLOOR + 0.38), (0.0, 0.8, FLOOR + 0.3), (0.0, 0.8, FLOOR + 0.28), 26), 3.2, 0.06),
        "shelves": (push((-0.15, -3.9, -1.2), (-0.15, -3.6, -1.3), (-0.2, 1.1, -1.55), (-0.2, 1.1, -1.6), 26), None, 0.08),
        "hot": (push((0.7, -6.4, 1.35), (0.5, -5.9, 1.35), (-0.3, -2.2, 1.35), (-0.35, -2.3, 1.4), 30), 4.0, 0.2),
        "cool": (push((0.15, -4.4, -1.0), (0.15, -4.0, -1.15), (0.1, 0.6, -1.45), (0.1, 0.6, -1.5), 26), None, 0.06),
        "months": (push((-0.35, -2.1, -1.3), (-0.05, -1.75, -1.4), (-0.3, 1.2, -1.6), (-0.15, 1.2, -1.65), 26), 4.0, 0.05),
        "apples": (push((-0.55, -1.9, -1.35), (-0.5, -1.6, -1.45), (0.35, 1.0, -2.05), (0.35, 1.05, -2.1), 26), 4.0, 0.06),
        "sprout": (push((-0.06, 0.4, -1.8), (-0.1, 0.6, -1.92), (-0.12, 1.18, -2.33), (-0.12, 1.18, -2.33), 32), 2.8, 0.04),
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
