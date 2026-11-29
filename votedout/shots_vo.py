"""Performance, crowd, props, lights and cameras for "They Voted Me Out" (see timeline.py).
Same structure as ../nobody3d/shots.py; poses from ../nobody3d/actor.py and poses_vo.py."""
import math, random
import bpy
from mathutils import Vector, Quaternion

import sets as S
import square as Q
import sets_vo as SV
import actor as A
import poses_vo as P
from actor import V, fwd, left, ease, lerp, key_xf, bone_world, look_at
from timeline import FPS, SHOTS, SHOT, END, f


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


def whip(t, k=220.0, c=16.0, m=0.6):
    if t <= 0:
        return 0.0
    w0 = math.sqrt(k / m); z = c / (2 * math.sqrt(k * m)); wd = w0 * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))


def hold(prop, a, side, loc=(0, 0.09, 0.02), rot=(0, 0, 0)):
    A.attach(prop, a.arm, f"mixamorig:{side}Hand", loc, tuple(math.radians(v) for v in rot))


# ============================================================================= layout
ST = Q.STAGE_H
STAGE_MARK = Vector((0.0, -1.0, ST))
MAYOR_MARK = Vector((Q.PODIUM.x, Q.PODIUM.y + 0.45, ST))
HERO_HOME = Vector((0.35, -5.05, 0.0))
MOTHER_HOME = Vector((0.95, -5.12, 0.0))
TOWN = SV.PLACES["town"][5]
ROAD = SV.PLACES["road"][5]
NIGHT = SV.PLACES["night"][5]
HILL = SV.PLACES["hill"][5]


def home_crowd(seed=11):
    r = random.Random(seed)
    rows = [(y, 0.0) for y in Q.GROUND_ROWS_Y]
    rows += [(Q.BLEACH_Y0 - (k - 1) * Q.BLEACH_DEPTH - Q.BLEACH_DEPTH / 2, k * Q.BLEACH_RISE) for k in range(1, Q.BLEACH_N + 1)]
    out = []
    for ri, (y, z) in enumerate(rows):
        for i in range(15):
            x = -7.0 + (i + 0.5 + 0.5 * (ri % 2)) * 14.0 / 15 + r.uniform(-0.15, 0.15)
            p = Vector((x, y + r.uniform(-0.12, 0.12), z))
            if min((p - HERO_HOME).length, (p - MOTHER_HOME).length) < 0.62:
                continue
            out.append((p, 180.0 + r.uniform(-18, 18), r.uniform(0.94, 1.06)))
    return out


def town_crowd(seed=5):
    """The voted-out, gathered in front of the party table, facing the road in (-Y)."""
    r = random.Random(seed)
    out = []
    for ring, (rad, n) in enumerate(((2.2, 7), (3.0, 10), (3.8, 12))):
        for i in range(n):
            a = math.radians(-70 + 140 * (i + 0.5 * (ring % 2)) / max(1, n - 1))
            p = TOWN + Vector((math.sin(a) * rad * 1.3, 1.0 + math.cos(a) * rad * 0.55 + ring * 0.25, 0.0))
            if abs(p.x - TOWN.x) < 0.9 and ring == 0:
                continue                      # keep a gap in the middle for him
            out.append((p, r.uniform(-25, 25) + math.degrees(math.atan2(p.x - TOWN.x, 4.0)) * 0.6, r.uniform(0.94, 1.06)))
    return out


# ============================================================================= the performance
def perform(rig):
    R = rig["sets"]
    me, mom, bk, wh, my = (rig[k] for k in ("hero", "mother", "baker", "whistler", "mayor"))
    want = rig["want"]
    views = {n: v for n, t0, t1, v in SHOTS}
    home = {n for n, v in views.items() if v == "home"}
    town = {n for n, v in views.items() if v == "town"}
    t_of = lambda fr: fr / FPS

    # ---------------------------------------------------------------- lighting per place, ground per place
    for name, t0, t1, v in SHOTS:
        SV.light_key(R["W"], f(t0), v)
        for tc in R["home"]["torches"]:
            tc["light"].data.energy = 0.0; tc["light"].data.keyframe_insert("energy", frame=f(t0))
    want(list(R["home"]["coll"].all_objects), home)
    want(list(R["town"]["coll"].all_objects), town)
    for p, g in R["grounds"].items():
        want([g], {n for n, v in views.items() if v == p})

    # ---------------------------------------------------------------- the mayor and his list
    for name in ("rule", "gather", "names", "raise", "baker", "whistler", "myname", "hands", "mother"):
        for fr in frames(name, 6 if name in ("names", "myname") else 10):
            u = U(name, fr)
            if name == "myname":
                look = (-14, 0) if u < 0.55 else (2, -6)          # reads, then looks up over the list at him
                my.pose(fr, MAYOR_MARK, 0, lambda a_, look=look: P.read_scroll(a_, 0, look))
                my.face(fr, calm=0.3 if u < 0.55 else 0.0, smug=0.0 if u < 0.55 else 0.9)
            elif name in ("names", "raise", "baker", "whistler"):
                my.pose(fr, MAYOR_MARK, 0, lambda a_: P.read_scroll(a_, 0))
                my.face(fr, calm=0.4)
            else:
                my.pose(fr, MAYOR_MARK, 0, lambda a_, fr=fr: A.stand(a_, look=(2, 3 * math.sin(t_of(fr) * 0.6)), arms="hips"))
                my.face(fr, smug=0.4)
    want(my.data["parts"], home)
    sc_ = rig["scroll"]; hold(sc_, my, "Right", loc=(0.17, 0.08, 0.05), rot=(0, 0, 90))
    want([o for o in sc_.children_recursive if o.type == "MESH"], {"names", "raise", "baker", "whistler", "myname"})

    # ---------------------------------------------------------------- me and my mother, front row
    for name in ("rule", "gather", "names", "raise", "baker", "whistler", "myname"):
        for fr in frames(name, 10):
            me.pose(fr, HERO_HOME, 180, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(6, 0)))
            me.face(fr, calm=0.4)
            vk = 0.0
            if name == "raise":
                vk = ease((U(name, fr) - 0.35) / 0.25)
            elif name in ("baker", "whistler"):
                vk = 1.0
            mom.pose(fr, MOTHER_HOME, 180, lambda a_, fr=fr, vk=vk: P.vote(a_, t_of(fr), ph=1.0, k=vk))
            mom.face(fr, calm=0.4)
    for fr in frames("myname", 4):
        u = U("myname", fr)
        me.pose(fr, HERO_HOME, 180, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(6, 0)))
        me.face(fr, shock=ease((u - 0.6) / 0.3))
    for fr in frames("hands", 3):                      # he turns round to face the crowd: every hand goes up
        u = U("hands", fr)
        yaw = 180 - 180 * ease(u / 0.35)
        me.pose(fr, HERO_HOME, yaw, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(8, 0)))
        me.face(fr, shock=0.8, worry=0.5)
    for fr in frames("hands", 4) + frames("mother", 3):
        name = "hands" if fr <= ends("hands")[1] else "mother"
        u = U(name, fr)
        vk = ease((u - 0.25) / 0.3) if name == "mother" else 0.0
        away = -35 * ease((u - 0.35) / 0.3) if name == "mother" else 0.0
        mom.pose(fr, MOTHER_HOME, 180, lambda a_, fr=fr, vk=vk, away=away: P.vote(a_, t_of(fr), ph=1.0, k=vk, away=away))
        mom.face(fr, sad=0.9 * vk, blink=1.0 if fr == F("mother", 0.8) else 0.0)
    for fr in frames("mother", 6):
        me.pose(fr, HERO_HOME, 140, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(0, 25)))
        me.face(fr, sad=1.0)
    want(mom.data["parts"], home)

    # ---------------------------------------------------------------- the baker, the whistler (last years)
    for fr in frames("baker", 4):
        bk.pose(fr, STAGE_MARK, 0, lambda a_: P.hold_out(a_, 0))
        bk.face(fr, sad=0.8, blink=1.0 if fr == F("baker", 0.6) else 0.0)
    want(bk.data["parts"], {"baker", "reunion", "everyone", "party"})
    burnt, fresh = rig["loaves"]
    hold(burnt, bk, "Right", loc=(0.1, 0.1, 0.05), rot=(0, 0, 90))
    want([burnt], {"baker"})
    for fr in frames("whistler", 3):
        wh.pose(fr, STAGE_MARK, -10, lambda a_, fr=fr: P.whistling(a_, t_of(fr)))
        wh.face(fr, whistle=1.0)
    want(wh.data["parts"], {"whistler", "reunion", "everyone", "party"})

    # ---------------------------------------------------------------- out the gate, through the night, over the hill
    bag = rig["bag"]; lant = rig["lantern"]
    hold(bag, me, "Right", loc=(0, 0.09, 0.0), rot=(90, 0, 0))
    hold(lant, me, "Left", loc=(0, 0.09, 0.0), rot=(90, 0, 0))
    want([o for o in bag.children_recursive if o.type == "MESH"], {"gate", "night", "morning"})
    want([o for o in lant.children_recursive if o.type == "MESH"], {"night"})
    L = next(o for o in lant.children if o.type == "LIGHT")
    for name, t0, t1, v in SHOTS:
        L.data.energy = 40.0 if name == "night" else 0.0; L.data.keyframe_insert("energy", frame=f(t0))

    def walk_out(name, origin, y0, y1, rate=1.0, stop_at=1.0, look=(-4, 0), face=None, step=2):
        a, b = ends(name)
        for fr in range(a, b + 1, step):
            u = U(name, fr)
            k = min(1.0, u / stop_at)
            p = origin + Vector((0.0, y0 + (y1 - y0) * k, 0.0))
            moving = u < stop_at
            me.pose(fr, p, 0, lambda a_, fr=fr, moving=moving: (A.walk(a_, t_of(fr), rate, look=look, carry=True) if moving
                                                               else _stand_carry(a_, (6, 0))))
            me.face(fr, **(face or {}))
    walk_out("gate", ROAD, 1.2, -1.6, 0.95, face={"sad": 0.7})
    walk_out("night", NIGHT, 1.0, -0.6, 0.9, face={"exhale": 0.3, "sad": 0.3})
    walk_out("morning", HILL, 1.6, 0.0, 0.85, stop_at=0.55, look=(6, 0), face={"calm": 0.4})
    for fr in frames("morning", 4):
        if U("morning", fr) > 0.6:
            me.face(fr, shock=0.3, calm=0.3)

    # ---------------------------------------------------------------- the other town
    T = TOWN
    for fr in frames("reunion", 3):
        bk.pose(fr, T + Vector((-0.55, 1.2, 0)), -12, lambda a_, fr=fr: P.wave(a_, t_of(fr), look=(4, 8)))
        bk.face(fr, laugh=0.8)
        wh.pose(fr, T + Vector((0.6, 1.35, 0)), 15, lambda a_, fr=fr: P.wave(a_, t_of(fr) + 0.4, look=(4, -8)))
        wh.face(fr, laugh=0.7)
        me.pose(fr, T + Vector((0.0, -1.3, 0)), 180, lambda a_, fr=fr: _stand_carry(a_, (4, 0)))
        me.face(fr, shock=0.4)
    for fr in frames("everyone", 4) + frames("party", 3) + frames("mom", 4):
        name = "everyone" if fr <= ends("everyone")[1] else ("party" if fr <= ends("party")[1] else "mom")
        bk.pose(fr, T + Vector((-0.75, 1.1, 0)), -20, lambda a_, fr=fr: A.cheer(a_, t_of(fr)) if name == "party" else P.arms_open(a_, t_of(fr)))
        bk.face(fr, laugh=1.0)
        wh.pose(fr, T + Vector((0.8, 1.2, 0)), 20, lambda a_, fr=fr: A.cheer(a_, t_of(fr), ph=1.0) if name == "party" else P.wave(a_, t_of(fr)))
        wh.face(fr, laugh=0.9)
    for fr in frames("everyone", 3):
        me.pose(fr, T + Vector((0.0, -0.4 + 0.6 * U("everyone", fr), 0)), 180,
                lambda a_, fr=fr: A.walk(a_, t_of(fr), 0.7, look=(4, 0)))
        me.face(fr, shock=0.2, calm=0.5)
    for fr in frames("party", 3):
        me.pose(fr, T + Vector((0.0, 0.3, 0)), 0, lambda a_, fr=fr: A.laugh(a_, t_of(fr)))
        me.face(fr, laugh=1.0)
    for fr in frames("mom", 4):
        u = U("mom", fr)
        me.pose(fr, T + Vector((0.0, 0.3, 0)), 0, lambda a_, fr=fr, u=u: A.idle(a_, t_of(fr), look=(2, 0)))
        me.face(fr, smug=0.4 + 0.6 * ease((u - 0.3) / 0.3), blink=1.0 if fr == F("mom", 0.85) else 0.0)
    want(me.data["parts"], set(views))
    want([fresh], set())

    # ---------------------------------------------------------------- the crowds (instanced variants)
    moods = {"rule": "idle", "gather": "idle", "names": "idle", "raise": "vote_up", "baker": "vote", "whistler": "vote",
             "myname": "idle", "hands": "vote_up", "mother": "vote", "reunion": "wave", "everyone": "wave",
             "party": "cheer", "mom": "cheer"}
    for vi, cv in enumerate(rig["crowd_variants"]):
        ph = vi * 0.83
        for name, mood in moods.items():
            a, b = ends(name)
            for fr in frames(name, 3 if mood != "idle" else 8):
                u = U(name, fr)
                tt = t_of(fr) + ph
                if mood == "vote_up":
                    lag = 0.25 + 0.3 * ((vi * 37) % 10) / 10.0          # hands go up one after another
                    k = ease((u - lag) / 0.2)
                    body = lambda a_, tt=tt, k=k: P.vote(a_, tt, ph=ph, k=k)
                elif mood == "vote":
                    body = lambda a_, tt=tt: P.vote(a_, tt, ph=ph, k=1.0)
                elif mood == "wave":
                    body = lambda a_, tt=tt: P.wave(a_, tt)
                elif mood == "cheer":
                    body = lambda a_, tt=tt: A.cheer(a_, tt, ph=ph)
                else:
                    body = lambda a_, tt=tt: A.idle(a_, tt, ph=ph)
                cv.pose(fr, (0, 0, 0), 0, body)
                cv.face(fr, **{"idle": {"calm": 0.3}, "vote_up": {"smug": 0.4}, "vote": {"smug": 0.5},
                               "wave": {"laugh": 0.6}, "cheer": {"laugh": 1.0}}[mood])
    want(rig["home_instances"], home - {"baker", "whistler"} | {"baker", "whistler"})
    want(rig["town_instances"], {"everyone", "party", "mom"})


def _stand_carry(a, look):
    A.stand(a, look=look)
    A.aim(a.arm, "RightArm", (-0.28, 0.04, -1)); A.aim(a.arm, "RightForeArm", (-0.22, 0.02, -1))
    A.aim(a.arm, "RightHand", (-0.15, 0.0, -1))
    A.fingers(a.arm, 1.0)


# ============================================================================= cameras
def head_of(actor, fr):
    bpy.context.scene.frame_set(fr)
    return bone_world(actor.arm, "mixamorig:Head").translation + Vector((0, 0, 0.06))


def cam_plan(rig):
    """name: fn(u, fr) -> (loc, target, lens, roll), fstop, shake"""
    me, mom, bk, wh, my = (rig[k] for k in ("hero", "mother", "baker", "whistler", "mayor"))
    mh = head_of(my, F("myname", 0.5)); bh = head_of(bk, F("baker", 0.5)); wh_ = head_of(wh, F("whistler", 0.5))
    hh = head_of(me, F("hands", 0.8)); moh = head_of(mom, F("mother", 0.5))
    T = TOWN

    def push(a, b, ta, tb, lens=40):
        return lambda u, fr: (lerp(a, b, ease(u)), lerp(ta, tb, ease(u)), lens, 0.0)

    def follow(actor, off_a, off_b, look_off=(0, 0, 0), lens=36):
        def fn(u, fr):
            h = head_of(actor, fr)
            return (h + lerp(off_a, off_b, ease(u)), h + Vector(look_off), lens, 0.0)
        return fn

    def hands_cam(u, fr):
        t = (fr - ends("hands")[0]) / FPS
        w = whip(t)
        return (hh + Vector((0.25, 0.55, 0.12)), lerp(V(0.2, -9.0, 2.0), V(0.0, -9.0, 2.6), w), 30 + 6 * w, 0.0)

    return {
        "rule": (push((5.5, -21.0, 10.5), (3.2, -16.2, 7.4), (0, 0.0, 1.2), (0, -0.8, 1.7), 36), None, 0.25),
        "gather": (push((-3.4, -3.3, 1.75), (-1.3, -3.4, 1.85), (-2.2, -9, 2.3), (-0.1, -9, 2.3), 40), 3.5, 0.2),
        "names": (push(mh + Vector((1.1, -2.6, -0.6)), mh + Vector((0.7, -1.8, -0.45)), mh - Vector((0, 0, 0.15)), mh - Vector((0, 0, 0.1)), 46), 2.8, 0.12),
        "raise": (push((2.0, -2.6, 2.6), (1.2, -3.0, 2.9), (0.5, -9.0, 2.2), (0.0, -9.0, 2.8), 30), 4.0, 0.2),
        "baker": (push((0.4, -4.4, 1.55), (0.25, -3.5, 1.6), bh - Vector((0, 0, 0.28)), bh - Vector((0, 0, 0.22)), 42), 2.8, 0.12),
        "whistler": (push((-0.5, -4.2, 1.6), (-0.3, -3.3, 1.75), wh_ - Vector((0, 0, 0.2)), wh_ - Vector((0, 0, 0.1)), 44), 2.8, 0.12),
        "myname": (push(mh + Vector((0.55, -1.5, -0.4)), mh + Vector((0.35, -1.05, -0.32)), mh, mh, 52), 2.8, 0.1),
        "hands": (hands_cam, 4.0, 0.25),
        "mother": (push(moh + Vector((0.55, 1.6, 0.0)), moh + Vector((0.45, 1.2, 0.0)), moh + Vector((-0.08, 0, 0.05)), moh + Vector((-0.08, 0, 0.08)), 38), 2.0, 0.08),
        "gate": (push(ROAD + Vector((0.5, 3.4, 1.35)), ROAD + Vector((0.4, 2.8, 1.4)), ROAD + Vector((0, -3.0, 1.1)), ROAD + Vector((0, -4.0, 1.2)), 32), None, 0.12),
        "night": (follow(me, Vector((1.6, -0.9, -0.25)), Vector((1.5, -0.5, -0.2)), (0, 0, -0.25), 32), None, 0.1),
        "morning": (push(HILL + Vector((0.2, 4.2, 1.6)), HILL + Vector((0.15, 2.5, 1.95)), HILL + Vector((0.0, -8.0, 0.6)), HILL + Vector((0.0, -14.0, -0.2)), 26), None, 0.08),
        "reunion": (push(T + Vector((0.45, -3.4, 1.65)), T + Vector((0.3, -2.6, 1.65)), T + Vector((0, 1.3, 1.45)), T + Vector((0, 1.3, 1.5)), 36), 4.0, 0.12),
        "everyone": (push(T + Vector((-2.2, -3.6, 1.9)), T + Vector((-1.2, -3.2, 1.8)), T + Vector((0, 1.0, 1.3)), T + Vector((0, 1.0, 1.4)), 30), None, 0.12),
        "party": (push(T + Vector((0.35, -2.2, 1.6)), T + Vector((0.25, -1.6, 1.62)), T + Vector((0, 0.3, 1.4)), T + Vector((0, 0.3, 1.45)), 34), 3.5, 0.2),
        "mom": (follow(me, Vector((0.25, -1.35, -0.02)), Vector((0.12, -0.75, 0.0)), (0, 0, -0.04), 50), 2.0, 0.06),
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
