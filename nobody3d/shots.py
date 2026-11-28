"""Performance, crowd, props, cameras and visibility for "They Named Me Nobody" (see timeline.py).
Poses come from actor.py (IK hands/feet on world targets, ../quicksand/anim.py underneath); faces are the
MakeHuman expression shape keys (plus 'laugh' and 'yell' added in cast.py)."""
import math, random
import bpy
from mathutils import Vector, Quaternion

import sets as S
import square as Q
import actor as A
from actor import V, fwd, left, ease, lerp, key_xf, bone_world, look_at
from timeline import FPS, SHOTS, SHOT, END, f


# ============================================================================= timing (as doghouse/shots.py)
def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def frames(name, step, u0=0.0, u1=1.0):
    a, b = ends(name)
    a2, b2 = a + int((b - a) * u0), a + int((b - a) * u1)
    out = list(range(a2, b2 + 1, step))
    if out[-1] != b2:
        out.append(b2)
    return out


def whip(t, k=220.0, c=16.0, m=0.6):
    """Underdamped spring 0 -> 1 (same constants as the Remotion WHIP preset): snaps, overshoots, settles."""
    if t <= 0:
        return 0.0
    w0 = math.sqrt(k / m); z = c / (2 * math.sqrt(k * m)); wd = w0 * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))


# ============================================================================= layout
STAGE = Q.STAGE_H
HERO_MARK = Vector((0.0, -1.1, STAGE))        # centre stage, front
FRIEND_MARK = Vector((-1.35, -0.85, STAGE))
SISTER_MARK = Vector((1.35, -0.85, STAGE))
MAYOR_MARK = Vector((Q.PODIUM.x, Q.PODIUM.y + 0.45, STAGE))
YELLER_MARK = Vector((3.2, Q.BLEACH_Y0 - 4 * Q.BLEACH_DEPTH - 0.45, 5 * Q.BLEACH_RISE))
GUARD_MARKS = (Vector((-0.45, -3.95, 0.0)), Vector((0.42, -3.7, 0.0)))
CROWD_YAW = 180.0                             # faces +Y, toward the stage


def floor_z(p):
    """Height of the walkable surface (ground, steps, stage) under a world point."""
    x, y = p.x, p.y
    if abs(x) <= Q.STAGE_W / 2 and Q.FRONT <= y <= -Q.FRONT:
        return STAGE
    if abs(x) <= 0.75 and Q.FRONT - Q.STEP_N * Q.STEP_RUN <= y < Q.FRONT:
        k = int((y - (Q.FRONT - Q.STEP_N * Q.STEP_RUN)) / Q.STEP_RUN)
        return (k + 1) * STAGE / Q.STEP_N
    return 0.0


def crowd_positions(seed=11):
    r = random.Random(seed)
    rows = [(y, 0.0) for y in Q.GROUND_ROWS_Y]
    rows += [(Q.BLEACH_Y0 - (k - 1) * Q.BLEACH_DEPTH - Q.BLEACH_DEPTH / 2, k * Q.BLEACH_RISE) for k in range(1, Q.BLEACH_N + 1)]
    out = []
    for ri, (y, z) in enumerate(rows):
        n = 15
        for i in range(n):
            x = -7.0 + (i + 0.5 + 0.5 * (ri % 2)) * 14.0 / n + r.uniform(-0.15, 0.15)
            if (Vector((x, y, z)) - YELLER_MARK).length < 0.6:
                continue
            out.append((Vector((x, y + r.uniform(-0.12, 0.12), z)), CROWD_YAW + r.uniform(-18, 18), r.uniform(0.94, 1.06)))
    return out


# ============================================================================= props
def hold(prop, a, side, loc=(0, 0.09, 0.02), rot=(0, 0, 0)):
    A.attach(prop, a.arm, f"mixamorig:{side}Hand", loc, tuple(math.radians(v) for v in rot))


# ============================================================================= the performance
def perform(rig):
    R = rig["sets"]
    hk, ha, fr_, si, my, ye = (rig[k] for k in ("hero_kid", "hero", "friend", "sister", "mayor", "yeller"))
    g1, g2 = rig["guards"]
    sc = bpy.context.scene
    want = rig["want"]
    names = [n for n, *_ in SHOTS]
    square_shots = [n for n, t0, t1, v in SHOTS if v != "vault"]

    def t_of(fr):
        return fr / FPS

    # ---------------------------------------------------------------- the hero as a boy
    for fr in frames("rule", 8) + frames("crowd", 8):
        hk.pose(fr, (0.55, -4.3, 0), 180, lambda a, fr=fr: A.idle(a, t_of(fr), look=(4, 0)))
        hk.face(fr, worry=0.3)
    # stage: walk up from the crowd, climb the steps, step onto the stage toward the camera
    y_ground0, y_steps0, y_top = -4.15, Q.FRONT - Q.STEP_N * Q.STEP_RUN, HERO_MARK.y
    for fr in frames("stage", 2):
        u = (fr - ends("stage")[0]) / max(1, ends("stage")[1] - ends("stage")[0])
        y = y_ground0 + (y_top - y_ground0) * min(1.0, u / 0.85)
        p = Vector((0.0, y, 0.0)); p.z = floor_z(p) if y > y_steps0 else 0.0
        if y_steps0 <= y < Q.FRONT:      # on the steps: hips rise smoothly with the stair line
            p.z = STAGE * (y - y_steps0) / (Q.FRONT - y_steps0)
        moving = u < 0.85
        hk.pose(fr, p, 180, lambda a, fr=fr, moving=moving, p=p: (
            A.walk(a, t_of(fr), 1.15, look=(-6, 0), floor=floor_z) if moving else A.idle(a, t_of(fr), look=(-4, 0))))
        hk.face(fr, worry=0.5)
    for fr in frames("shout", 6):
        hk.pose(fr, HERO_MARK, 0, lambda a, fr=fr: A.idle(a, t_of(fr), look=(6, 0)))
        hk.face(fr, shock=0.25 * ease((fr - ends("shout")[0]) / 20.0), worry=0.3)
    for fr in frames("brave", 6) + frames("clever", 6):
        yaw = 25 if fr <= ends("brave")[1] else -25
        hk.pose(fr, HERO_MARK + Vector((0.2, 0.45, 0)), yaw, lambda a, fr=fr, yaw=yaw: A.idle(a, t_of(fr), look=(2, 18 if yaw > 0 else -18)))
        hk.face(fr, calm=0.4)
    for fr in frames("turn", 6):
        hk.pose(fr, HERO_MARK, 0, lambda a, fr=fr: A.idle(a, t_of(fr), look=(4, 0)))
        hk.face(fr, worry=0.4, blink=1.0 if fr == F("turn", 0.6) else 0.0)
    for fr in frames("yell", 8):
        hk.pose(fr, HERO_MARK, 0, lambda a, fr=fr: A.idle(a, t_of(fr), look=(8, -10)))
        hk.face(fr, worry=0.4)
    for fr in frames("nobody", 3):
        u = (fr - ends("nobody")[0]) / max(1, ends("nobody")[1] - ends("nobody")[0])
        hk.pose(fr, HERO_MARK, 0, lambda a, fr=fr, u=u: A.idle(a, t_of(fr), look=(10 - 6 * u, -4)))
        hk.face(fr, shock=min(1.0, u * 3), worry=0.3)
    for fr in frames("loved", 8) + frames("mayor", 8):
        hk.pose(fr, HERO_MARK, -25, lambda a, fr=fr: A.idle(a, t_of(fr), look=(-14, -30)))
        hk.face(fr, worry=0.9)
    want(hk.data["parts"], {"rule", "crowd", "stage", "shout", "brave", "clever", "turn", "yell", "nobody", "loved", "mayor"})

    # ---------------------------------------------------------------- the friend and the sister
    for fr in frames("brave", 3):
        fr_.pose(fr, FRIEND_MARK, -10, lambda a, fr=fr: A.cheer(a, t_of(fr)))
        fr_.face(fr, smug=0.9)
    for fr in frames("clever", 8) + frames("turn", 8):
        fr_.pose(fr, FRIEND_MARK + Vector((-0.25, 0.75, 0)), 15, lambda a, fr=fr: A.idle(a, t_of(fr), ph=1.0))
        fr_.face(fr, smug=0.4)
    want(fr_.data["parts"], {"brave", "clever", "turn"})
    for fr in frames("brave", 8):
        si.pose(fr, SISTER_MARK + Vector((0.25, 0.75, 0)), -15, lambda a, fr=fr: A.idle(a, t_of(fr), ph=2.0))
        si.face(fr, calm=0.4)
    for fr in frames("clever", 3):
        si.pose(fr, SISTER_MARK, 8, lambda a, fr=fr: A.tap_head(a, t_of(fr)))
        si.face(fr, smug=0.8)
    for fr in frames("turn", 8):
        si.pose(fr, SISTER_MARK + Vector((0.25, 0.75, 0)), -15, lambda a, fr=fr: A.idle(a, t_of(fr), ph=2.0))
        si.face(fr, calm=0.3)
    want(si.data["parts"], {"brave", "clever", "turn"})

    # ---------------------------------------------------------------- the mayor
    for name in ("rule", "crowd", "stage", "shout", "brave", "clever", "turn", "yell", "nobody"):
        for fr in frames(name, 10):
            my.pose(fr, MAYOR_MARK, 0, lambda a, fr=fr: A.stand(a, look=(2, 4 * math.sin(t_of(fr) * 0.6)), arms="hips"))
            my.face(fr, smug=0.5)
    for fr in frames("loved", 3):
        my.pose(fr, MAYOR_MARK, 10, lambda a, fr=fr: A.laugh(a, t_of(fr)))
        my.face(fr, laugh=1.0)
    for fr in frames("mayor", 3):
        my.pose(fr, MAYOR_MARK, 15, lambda a, fr=fr: A.laugh_cry(a, t_of(fr)))
        my.face(fr, laugh=1.0, exhale=0.25 * (1 + math.sin(t_of(fr) * 9)) / 2)
    want(my.data["parts"], {"rule", "crowd", "stage", "shout", "brave", "clever", "turn", "loved", "mayor"})

    # ---------------------------------------------------------------- the voice from the back row
    for name in square_shots:
        if SHOT[name][2] != "day":
            continue
        step = 3 if name == "yell" else 10
        for fr in frames(name, step):
            if name == "yell" and fr >= F("yell", 0.2):
                ye.pose(fr, YELLER_MARK, CROWD_YAW, lambda a, fr=fr: A.yell(a, t_of(fr)))
                ye.face(fr, yell=1.0)
            elif name in ("loved", "mayor"):
                ye.pose(fr, YELLER_MARK, CROWD_YAW, lambda a, fr=fr: A.laugh(a, t_of(fr), ph=3.0))
                ye.face(fr, laugh=1.0)
            else:
                ye.pose(fr, YELLER_MARK, CROWD_YAW, lambda a, fr=fr: A.idle(a, t_of(fr), ph=4.0))
                ye.face(fr, smug=0.3)
    want(ye.data["parts"], {n for n in square_shots if SHOT[n][2] == "day"})

    # ---------------------------------------------------------------- years later: alone at dusk
    for fr in frames("years", 8):
        hips = Vector((0.0, Q.FRONT + 0.14, STAGE + 0.1))
        ha.pose(fr, hips, 0, lambda a, fr=fr: A.sit_edge(a, t_of(fr)), seated=True)
        ha.face(fr, worry=0.6, blink=1.0 if fr == F("years", 0.5) else 0.0)
    # the reveal: out of the vault with the gold, toward the camera, then a look into the lens
    V0 = Q.VAULT
    a, b = ends("best")
    for fr in range(a, b + 1, 2):
        u = (fr - a) / max(1, b - a)
        k = min(1.0, u / 0.75)
        p = V0 + Vector((0.95 - 0.35 * k, 2.6 - 2.9 * k, 0.0))
        moving = u < 0.75
        look = (2, 0) if moving else (2, -14 * ease((u - 0.75) / 0.2))
        ha.pose(fr, p, 0, lambda a_, fr=fr, moving=moving, look=look: (
            A.walk(a_, t_of(fr), 0.85, look=look, carry=True) if moving else _stand_carry(a_, look)))
        ha.face(fr, smug=0.35 if moving else 1.0)
    want(ha.data["parts"], {"years", "best"})
    sack = rig["sack"]; hold(sack, ha, "Right", loc=(0, 0.1, 0.0), rot=(90, 0, 0))
    want([o for o in sack.children_recursive if o.type == "MESH"], {"best"})

    # ---------------------------------------------------------------- the guards (night)
    for g, mark, ph in ((g1, GUARD_MARKS[0], 0.0), (g2, GUARD_MARKS[1], 1.7)):
        for name in ("guards", "answer", "nobody2"):
            for fr in frames(name, 8):
                look = (0, 8 if g is g1 else -8) if name == "guards" else (0, 0)
                g.pose(fr, mark, 0, lambda a_, fr=fr, look=look, ph=ph: A.guard(a_, t_of(fr), look=look, ph=ph))
                g.face(fr, strain=0.25)
        want(g.data["parts"], {"guards", "answer", "nobody2"})
    for k, (g, sp, ln) in enumerate(((g1, rig["spears"][0], rig["lanterns"][0]), (g2, rig["spears"][1], rig["lanterns"][1]))):
        hold(sp, g, "Right", loc=(0.0, 0.08 - 1.0, 0.03), rot=(-90, 0, 0))   # shaft along the hand, gripped 1 m up
        hold(ln, g, "Left", loc=(0.0, 0.09, 0.0), rot=(90, 0, 0))
        want([o for o in sp.children_recursive if o.type == "MESH"] + [o for o in ln.children_recursive if o.type == "MESH"],
             {"guards", "answer", "nobody2"})
        for name, *_ in SHOTS:
            on = name in ("guards", "answer", "nobody2")
            L = next(o for o in ln.children if o.type == "LIGHT")
            L.data.energy = 30.0 if on else 0.0; L.data.keyframe_insert("energy", frame=f(SHOT[name][0]))

    # ---------------------------------------------------------------- the crowd variants (instanced)
    moods = {
        "rule": lambda u: "idle", "crowd": lambda u: "idle", "stage": lambda u: "idle",
        "shout": lambda u: "cheer" if u > 0.18 else "idle", "brave": lambda u: "cheer", "clever": lambda u: "cheer",
        "turn": lambda u: "idle", "yell": lambda u: "idle", "nobody": lambda u: "idle",
        "loved": lambda u: "laugh", "mayor": lambda u: "laugh",
        "guards": lambda u: "idle", "answer": lambda u: "shrug" if u > 0.45 else "idle", "nobody2": lambda u: "shrug",
    }
    for vi, cv in enumerate(rig["crowd_variants"]):
        ph = vi * 0.83
        for name, fn in moods.items():
            step = 3 if fn(0.5) != "idle" or fn(1.0) != "idle" else 8
            a0, b0 = ends(name)
            for fr in frames(name, step):
                u = (fr - a0) / max(1, b0 - a0)
                m = fn(u)
                tt = t_of(fr) + ph
                body = {"idle": lambda a_, tt=tt: A.idle(a_, tt, ph=ph),
                        "cheer": lambda a_, tt=tt: A.cheer(a_, tt, ph=ph),
                        "laugh": lambda a_, tt=tt: A.laugh(a_, tt, ph=ph),
                        "shrug": lambda a_: A.shrug(a_, 0.0, k=1.0)}[m]
                cv.pose(fr, (0, 0, 0), 0, body)
                cv.face(fr, **{"idle": {"calm": 0.3}, "cheer": {"smug": 0.8, "yell": 0.4}, "laugh": {"laugh": 1.0},
                               "shrug": {"smug": 0.5, "worry": 0.3}}[m])
    crowd_shots = set(moods)
    want(rig["crowd_instances"], crowd_shots)

    # ---------------------------------------------------------------- vault: the lid is open
    lid = R["vault"]["lid"]
    lid.rotation_euler = (math.radians(-68), 0, 0)
    # the torches burn at night, the vault lights only in the vault
    for name, t0, t1, v in SHOTS:
        fr = f(t0)
        for tc in R["square"]["torches"]:
            tc["light"].data.energy = 70.0 if v == "night" else 0.0; tc["light"].data.keyframe_insert("energy", frame=fr)
        for L, e in ((R["vault"]["spot"], 900.0), (R["vault"]["moon"], 250.0)):
            L.data.energy = e if v == "vault" else 0.0; L.data.keyframe_insert("energy", frame=fr)
        Q.light_key(R["W"], fr, v if v != "vault" else "vault")
    want([tc["flame"] for tc in R["square"]["torches"]], {n for n, t0, t1, v in SHOTS if v == "night"})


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
    hk, ha, fr_, si, my, ye = (rig[k] for k in ("hero_kid", "hero", "friend", "sister", "mayor", "yeller"))
    kh = head_of(hk, F("turn", 0.5))
    fh = head_of(fr_, F("brave", 0.5)); sh = head_of(si, F("clever", 0.5)); mh = head_of(my, F("mayor", 0.5))
    yh = head_of(ye, F("yell", 0.6))
    V0 = Q.VAULT

    def push(a, b, ta, tb, lens=40, ease_=True):
        return lambda u, fr: (lerp(a, b, ease(u) if ease_ else u), lerp(ta, tb, ease(u) if ease_ else u), lens, 0.0)

    def stage_cam(u, fr):
        bpy.context.scene.frame_set(fr)
        tgt = bone_world(hk.arm, "mixamorig:Spine2").translation
        return (lerp((0.4, 0.5, STAGE + 0.42), (0.4, 1.35, STAGE + 0.42), ease(u)), tgt, 38, 0.0)

    def yell_cam(u, fr):
        t = (fr - ends("yell")[0]) / FPS
        w = whip(t)
        return (lerp((-0.8, -5.4, 3.3), (1.4, -8.0, 3.7), ease(u)), lerp(V(-1.5, 0.0, 2.0), yh, min(1.0, w)), 32 + 14 * ease(u), 0.0)

    def nobody_cam(u, fr):
        t = (fr - ends("nobody")[0]) / FPS
        w = whip(t)
        return (lerp(kh + Vector((0.3, -3.0, 0.0)), kh + Vector((0.07, -1.35, -0.02)), w), kh + Vector((0, 0, -0.03)), 40 + 18 * w, 3.5 * w)

    def nobody2_cam(u, fr):
        t = (fr - ends("nobody2")[0]) / FPS
        w = whip(t)
        return (V(0.5, -1.4, 2.5), V(0.2, -5.6, 1.95), 34 + 22 * w, -2.5 * w)

    def best_cam(u, fr):
        bpy.context.scene.frame_set(fr)
        h = bone_world(ha.arm, "mixamorig:Head").translation
        loc = Vector((h.x + 0.35 - 0.15 * ease(u), h.y - (3.4 - 1.0 * ease(u)), 1.45 + 0.1 * ease(u)))
        tgt = Vector((h.x, h.y, h.z - 0.35 + 0.3 * ease(u)))
        return (loc, tgt, 38 + 8 * ease(u), 0.0)

    return {
        "rule": (push((5.5, -21.0, 10.5), (3.2, -16.2, 7.4), (0, 0.0, 1.2), (0, -0.8, 1.7), 36), None, 0.25),
        "crowd": (push((-3.4, -3.3, 1.75), (-1.3, -3.4, 1.85), (-2.2, -9, 2.3), (-0.1, -9, 2.3), 40), 3.5, 0.2),
        "stage": (stage_cam, 2.8, 0.15),
        "shout": (push(kh + Vector((0.2, 1.05, 0.1)), kh + Vector((0.17, 0.75, 0.08)), (-0.55, -9, 2.0), (-0.45, -9, 2.2), 32), 4.0, 0.2),
        "brave": (push((-0.7, -4.4, 1.35), (-1.05, -3.6, 1.3), fh, fh + Vector((0, 0, 0.03)), 44), 2.8, 0.15),
        "clever": (push((0.85, -4.1, 1.5), (1.15, -3.3, 1.55), sh, sh, 46), 2.8, 0.15),
        "turn": (push((0, -5.4, 1.65), (0, -3.3, kh.z - 0.05), kh - Vector((0, 0, 0.25)), kh - Vector((0, 0, 0.05)), 42), 2.8, 0.08),
        "yell": (yell_cam, 2.8, 0.3),
        "nobody": (nobody_cam, 2.0, 0.08),
        "loved": (push((2.6, -2.0, 2.35), (0.2, -2.3, 2.45), (1.6, -9, 2.1), (-0.6, -9, 2.1), 36), 4.0, 0.2),
        "mayor": (push(mh + Vector((1.05, -2.9, -0.45)), mh + Vector((0.6, -1.9, -0.3)), mh, mh + Vector((0, 0, 0.02)), 48), 2.8, 0.12),
        "years": (push((0, -4.3, 1.4), (0, -8.2, 2.7), (0, -1.5, 1.25), (0, -1.5, 1.4), 40), 4.0, 0.06),
        "gold": (push(V0 + Vector((1.5, -1.9, 1.05)), V0 + Vector((0.7, -0.95, 0.85)), V0 + Vector((0, 0.6, 0.45)),
                      V0 + Vector((0, 0.6, 0.42)), 38), 2.8, 0.06),
        "guards": (push((0.75, -1.5, 1.9), (0.62, -2.1, 1.95), (-0.1, -9, 1.75), (-0.1, -9, 1.85), 32), 4.0, 0.15),
        "answer": (push((0.1, -0.9, 2.45), (0.05, -2.3, 2.5), (0, -9, 2.2), (0, -9, 2.3), 34), 5.6, 0.15),
        "nobody2": (nobody2_cam, 4.0, 0.1),
        "best": (best_cam, 2.8, 0.1),
    }


def cameras(rig):
    """One camera per shot with a per-frame path, timeline markers bind them (as doghouse/shots.py)."""
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    for name, t0, t1, v in SHOTS:
        fn, fstop, shake = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.02; cd.clip_end = 2000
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
