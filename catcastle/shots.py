"""The cat, the castle building itself, the owner, the cameras and visibility (see timeline.py)."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import storm as ST
import anim
import posing
from anim import hand_to, foot_to, spine, head, shoulders, fingers, rot, aim, arms_hang, legs_stand
import castle as K
import catmodel as CM
from timeline import FPS, SHOTS, SHOT, END, f


# ============================================================================= timing
def T(name, u):
    t0, t1, _ = SHOT[name]
    return t0 + (t1 - t0) * u


def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 2


def _in(u):
    u = min(1.0, max(0.0, u))
    return u * u


def lerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


def fwd(yaw):
    r = math.radians(yaw)
    return Vector((math.sin(r), -math.cos(r), 0))


def left(yaw):
    r = math.radians(yaw)
    return Vector((math.cos(r), math.sin(r), 0))


def yaw_to(src, dst):
    d = Vector(dst).to_2d() - Vector(src).to_2d()
    return math.degrees(math.atan2(d.x, -d.y))


# ============================================================================= actor
class Actor(anim.Character):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0):
        """seated: loc is the world position of the hips; else loc is the floor point under the feet."""
        self.begin(fr)
        self.place(fr, V(loc), yaw, pitch, 0, self.hip if seated else None)
        self.yaw = yaw
        self.hips_w = V(loc) if seated else V(loc) + Vector((0, 0, self.hip))
        body(self)
        self.key(fr)

    def hand(self, side, world, pole=None, dir_world=None):
        sg = 1 if side == "Left" else -1
        pole = pole or (sg * 1.0, 0.35, -1.0)
        hand_to(self.arm, side, self.to_local(V(world)), pole=pole,
                hand_dir=self.dir_local(V(dir_world)) if dir_world is not None else None)

    def foot(self, side, world, foot_dir=(0, -1, -0.3), pole=None):
        sg = 1 if side == "Left" else -1
        foot_to(self.arm, side, self.to_local(V(world)), pole=pole or (sg * 0.1, -1.0, 0.6), foot_dir=foot_dir)

    def W(self, fx, lx, z):
        p = self.hips_w + fwd(self.yaw) * fx + left(self.yaw) * lx
        p.z = z
        return p


def show_in(objs, shots_visible):
    for name, t0, t1, v in SHOTS:
        show = name in shots_visible
        for o in objs:
            o.hide_render = not show
            o.keyframe_insert("hide_render", frame=f(t0))


def key_xf(obj, fr, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = V(loc); obj.keyframe_insert("location", frame=fr)
    if rot is not None:
        obj.rotation_euler = rot; obj.keyframe_insert("rotation_euler", frame=fr)
    if scale is not None:
        obj.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        obj.keyframe_insert("scale", frame=fr)


def bone_world(arm, bone):
    bpy.context.view_layer.update()
    return arm.matrix_world @ arm.pose.bones[bone].matrix


# ============================================================================= body poses
def stand(a, look=(0, 0), arms="hang", lean=0, sway=0, spread=0.07):
    legs_stand(a.arm, spread)
    spine(a.arm, lean, sway, 0)
    if arms == "hang":
        arms_hang(a.arm, 0.0)
        fingers(a.arm, 0.5)
    elif arms == "hips":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.02, sg * 0.2, a.hips_w.z + 0.03), pole=(sg * 1.0, 0.8, 0.0),
                   dir_world=fwd(a.yaw) * 0.4 + left(a.yaw) * (-sg * 0.5) + Vector((0, 0, -1)))
        fingers(a.arm, 0.6)
    head(a.arm, look[0], look[1], 0)


def lie(a, look=(0, 0), arms="head"):
    """On the lounger: body pitched back about the hips, legs along the seat."""
    for side, sg in (("Left", 1), ("Right", -1)):
        ankle = a.hips_w + fwd(a.yaw) * 0.92 + left(a.yaw) * (sg * 0.1)
        ankle.z = a.hips_w.z + 0.02
        knee_up = Vector((0, 0, 1))
        a.foot(side, ankle, (0, -0.3, 1.0), pole=(sg * 0.1, -1.0, 0.9))
    if arms == "head":
        for side, sg in (("Left", 1), ("Right", -1)):
            hd = bone_world(a.arm, "mixamorig:Head").translation
            a.hand(side, hd + left(a.yaw) * (sg * 0.1) - fwd(a.yaw) * 0.08 + Vector((0, 0, 0.02)), pole=(sg * 1.0, 0.6, 0.6),
                   dir_world=-left(a.yaw) * sg + Vector((0, 0, 0.2)))
        fingers(a.arm, 0.4)
    elif arms == "rest":
        for side, sg in (("Left", 1), ("Right", -1)):
            p = a.hips_w + fwd(a.yaw) * 0.12 + left(a.yaw) * (sg * 0.27)
            p.z = a.hips_w.z + 0.02
            a.hand(side, p, pole=(sg * 1.0, 0.2, -1.0), dir_world=fwd(a.yaw) + Vector((0, 0, -0.2)))
        fingers(a.arm, 0.6)
    head(a.arm, look[0], look[1], 0)



# ============================================================================= helpers for this film
def key_value(sock, fr, v):
    sock.default_value = v; sock.keyframe_insert("default_value", frame=fr)


def constant_keys(idblock, frames):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in ST._fcurves(ad.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in frames:
                    kp.interpolation = "CONSTANT"


def cat_yaw(d):
    """Yaw that points the cat (which faces +Y) along the horizontal direction d."""
    return math.degrees(math.atan2(-d[0], d[1]))


class CatActor:
    """Keys the cat: a pose function applied at a place, plus walks, leaps and moods."""

    def __init__(self, cat):
        self.c = cat

    def pose(self, fr, loc, yaw, fn, pitch=0.0, **kw):
        sc = bpy.context.scene
        sc.frame_set(fr)
        fn(self.c, **kw)
        self.c.root.location = V(loc)
        self.c.root.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
        self.c.key(fr)

    def walk(self, a, b, p0, p1, look=(0, 0), stride=0.09, pitch=0.0, crouch=0.0, step=1):
        """Walk from p0 to p1 between frames a and b; the cycle speed follows the distance so the
        planted feet stay put."""
        p0, p1 = V(p0), V(p1)
        d = p1 - p0
        dist = d.length
        per_cycle = 2 * stride / 0.6
        cycles = dist / per_cycle
        yaw = cat_yaw(d)
        for fr in list(range(a, b + 1, step)) + ([b] if (b - a) % step else []):
            u = (fr - a) / max(1, b - a)
            ph = cycles * u

            def fn(c, ph=ph):
                CM.walk(c, ph, stride, look)
                if crouch:
                    c.lift(dz=-crouch + 0.006 * math.sin(ph * 4 * math.pi))
                    c.look(look[0] - 25 * crouch / 0.05, look[1])
            self.pose(fr, p0 + d * u, yaw, fn, pitch=pitch)
        return yaw

    def leap(self, a, b, p0, p1, yaw, height=0.25):
        """Crouch, spring along an arc from p0 to p1, land (frames a..b)."""
        p0, p1 = V(p0), V(p1)
        n = b - a
        k_up = a + int(n * 0.3); k_land = a + int(n * 0.8)
        self.pose(a, p0, yaw, CM.crouch)
        self.pose(k_up - 1, p0, yaw, CM.crouch)
        for fr in range(k_up, k_land + 1, 2):
            u = (fr - k_up) / max(1, k_land - k_up)
            p = p0.lerp(p1, u); p.z += height * 4 * u * (1 - u)
            self.pose(fr, p, yaw, CM.leap)
        self.pose(k_land + 1, p1, yaw, CM.crouch)
        self.pose(b, p1, yaw, CM.sit)


# ============================================================================= the performance
def perform(rig):
    C = rig["castle"]; cat = CatActor(rig["cat"]); O = rig["owner"]
    sc = bpy.context.scene
    names = [n for n, *_ in SHOTS]
    boxes = C["boxes"]
    A_, B_, C_, D_ = C["main"]
    cy = 0.4
    tower = rig["tower_root"]

    # ---------------------------------------------------------------- holes are cut by scaling their cutters up
    def cutter_on(box, idxs, fr, dur=3):
        for i in idxs:
            c = box.cutters[i]
            key_xf(c, 1, scale=0.001); key_xf(c, fr - 1, scale=0.001); key_xf(c, fr + dur, scale=1.0)
    # A: door (arch = cutters 0, 1), window (2), top hole (3)
    cutter_on(A_, (0, 1), F("cut", 0.22)); cutter_on(A_, (2,), F("cut", 0.42)); cutter_on(A_, (3,), F("hole", 0.12))
    for i in (0,):
        cutter_on(B_, (i,), F("hole", 0.12))
    cutter_on(B_, (1, 2), F("another", 0.05)); cutter_on(C_, tuple(range(len(C_.cutters))), F("another", 0.08))
    for bx in [D_] + C["towers"] + C["extra"] + C["tunnel"]:
        for c in bx.cutters:
            key_xf(c, 1, scale=1.0)
    # the pieces cut out of A fall out
    door_piece = rig["door_piece"]
    k = F("cut", 0.22)
    y0 = cy - 0.236
    key_xf(door_piece, 1, loc=(0, y0, 0.14), rot=(0, 0, 0), scale=0.001)
    key_xf(door_piece, k - 1, loc=(0, y0, 0.14), rot=(0, 0, 0), scale=0.001)
    key_xf(door_piece, k, loc=(0, y0, 0.14), rot=(0, 0, 0), scale=1.0)
    key_xf(door_piece, k + 3, loc=(0, y0 - 0.099, 0.099), rot=(math.radians(45), 0, 0))
    key_xf(door_piece, k + 6, loc=(0.01, y0 - 0.14, 0.004), rot=(math.radians(90), 0, math.radians(8)))

    # ---------------------------------------------------------------- boxes arrive (drop with a bounce)
    def drop(box, fr, h=0.9):
        r = box.root; home = r.location.copy()
        key_xf(r, 1, loc=home + Vector((0, 0, 30)), scale=1.0)
        key_xf(r, fr - 1, loc=home + Vector((0, 0, 30)))
        key_xf(r, fr, loc=home + Vector((0, 0, h)))
        key_xf(r, fr + 5, loc=home)
        key_xf(r, fr + 7, loc=home + Vector((0, 0, 0.025)))
        key_xf(r, fr + 9, loc=home)
        constant_keys(r, {1, fr - 1})
    drop(B_, F("stack", 0.18)); drop(C_, F("another", 0.08)); drop(D_, F("another", 0.36))
    a, b = ends("castle")
    rest = C["towers"] + C["extra"]
    order = sorted(rest, key=lambda bx: (bx.root.location.z, abs(bx.root.location.x)))
    early = {"R1": 0.02, "R2": 0.08, "L1": 0.38, "L2": 0.44, "LK": 0.5}
    order = [bx for bx in order if bx.name not in early]
    for i, bx in enumerate(order):
        drop(bx, a + 1 + int(i * (b - a) * 0.4 / len(order)), 0.5)
    for key, u in early.items():
        drop(boxes[key], F("ramp", u), 0.6)
    for i, bx in enumerate(C["tunnel"]):
        drop(bx, F("tunnel", 0.08 + 0.13 * i), 0.5)

    # ---------------------------------------------------------------- tape, tubes, ramp, hammock, flags pop in
    def pop(obj, fr, axis=None):
        key_xf(obj, 1, scale=0.001); key_xf(obj, fr - 1, scale=0.001)
        if axis is None:
            key_xf(obj, fr + 3, scale=1.12); key_xf(obj, fr + 5, scale=1.0)
        else:
            s0 = [1, 1, 1]; s0[axis] = 0.001; key_xf(obj, fr - 1, scale=tuple(s0))
            key_xf(obj, fr + 4, scale=1.0)
    tapes = [t for bx in C["main"] for t in bx.tapes]
    a, b = ends("tape")
    for i, t in enumerate(tapes):
        ax = 2 if t.dimensions.z > max(t.dimensions.x, t.dimensions.y) else (1 if t.dimensions.y > t.dimensions.x else 0)
        pop(t, a + 2 + int(i * (b - a - 6) / len(tapes)), ax)
    for i, t in enumerate(C["tubes"]):
        pop(t, F("tubes", 0.08 + 0.1 * i), 2)
    for i, o in enumerate(C["ramp"]):
        pop(o, F("ramp", 0.16 + 0.018 * i))
    for i, o in enumerate(C["hammock"]):
        pop(o, F("ramp", 0.62 + 0.06 * i))
    for i, fl in enumerate(C["flags"]):
        pop(fl, F("castle", 0.42 + 0.06 * i))
    for i, dc in enumerate(C["decals"][2:]):
        pop(dc, F("castle", 0.3 + 0.05 * i))
    # bed-box flaps: open until the build starts
    for fl in C["flaps"]:
        key_xf(fl, 1, scale=1.0); key_xf(fl, ends("box")[1], scale=1.0); key_xf(fl, ends("box")[1] + 1, scale=0.001)
        constant_keys(fl, {ends("box")[1]})
    tb = C["tinybox"]
    key_xf(tb, 1, scale=0.001); key_xf(tb, ends("castle")[0] - 1, scale=0.001); key_xf(tb, ends("castle")[0], scale=1.0)
    constant_keys(tb, {ends("castle")[0] - 1})

    # ---------------------------------------------------------------- the tower wobbles, then is braced
    a, b = ends("wobble")
    tw = []
    for fr in range(a, ends("tubes")[1] + 1):
        t = (fr - a) / FPS
        damp = 1.0 if fr <= b else max(0.0, 1.0 - (fr - b) / (F("tubes", 0.55) - b))
        ax = math.radians(4.5) * math.sin(t * 9.0) * damp
        ay = math.radians(3.0) * math.sin(t * 7.0 + 1.0) * damp
        tower.rotation_euler = (ax, ay, 0); tower.keyframe_insert("rotation_euler", frame=fr)
        tw.append((fr, ax, ay))
    tower.rotation_euler = (0, 0, 0); tower.keyframe_insert("rotation_euler", frame=a - 1)
    tower.keyframe_insert("rotation_euler", frame=ends("tubes")[1] + 1)

    def on_tower(p, fr_rot):
        ax, ay = fr_rot
        piv = tower.location
        R = Euler((ax, ay, 0)).to_matrix()
        return piv + R @ (V(p) - piv)

    # ---------------------------------------------------------------- the cat
    # bed: walks right past the $50 bed
    a, b = ends("bed")
    cat.walk(a, b, (2.2, -0.7, 0), (0.8, -0.86, 0), look=(0, -6), stride=0.075, step=1)
    rig["cat"].mood(a, 0, 0.0)
    # box: a loaf inside the bed's box, eyes half shut
    for u in (0.0, 1.0):
        cat.pose(F("box", u), (0.02, cy + 0.1, K.T), 192, CM.loaf, look=(48, 10 * u))
    rig["cat"].mood(F("box", 0.2), 0, 0.0); rig["cat"].mood(F("box", 0.5), 0, 0.55)
    # start: sits beside the box, watching
    for u in (0.0, 1.0):
        cat.pose(F("start", u), (0.12, -0.36, 0), -17, CM.sit, look=(8, -10 + 18 * u))
    rig["cat"].mood(F("start", 0.0), 0, 0.0)
    # cut: inside A, head out through the new door
    for u, look in ((0.0, (10, 0)), (0.55, (10, 0)), (0.75, (20, 12)), (1.0, (18, -10))):
        cat.pose(F("cut", u), (0.0, cy - 0.06 + (0.06 if u < 0.55 else 0.0), K.T), 180, CM.crouch, look=look)
    # high: on top of the bookshelf
    for u in (0.0, 1.0):
        cat.pose(F("high", u), (2.45, 2.66, 2.065), 195, CM.sit, look=(-30, -8 + 10 * u))
    rig["cat"].mood(F("high", 0.0), 0, 0.3)
    # stack: in A looking up as B lands; hole: jump up into B
    for u in (0.0, 1.0):
        cat.pose(F("stack", u), (0.0, cy + 0.02, K.T), 180, CM.crouch, look=(16 + 6 * u, 0))
    rig["cat"].mood(F("stack", 0.0), 0, 0.0, 0.0); rig["cat"].mood(F("stack", 0.2), 0.3, 0.0, 0.8)
    rig["cat"].mood(F("stack", 0.45), 0.0, 0.0, 0.0)
    a, b = ends("hole")
    cat.pose(a, (0.0, cy + 0.02, K.T), 180, CM.crouch, look=(22, 0))
    cat.leap(F("hole", 0.3), b, (0.0, cy + 0.04, K.T), (0.0, cy + 0.04, 0.42 + K.T), 180, height=0.18)
    # another: up into C, then D
    a, b = ends("another")
    cat.pose(a, (0.0, cy + 0.04, 0.42 + K.T), 180, CM.sit, look=(35, 0))
    cat.leap(F("another", 0.4), F("another", 0.64), (0.06, cy + 0.04, 0.42 + K.T), (0.06, cy + 0.04, 0.82 + K.T), 180, 0.16)
    cat.leap(F("another", 0.66), b, (-0.04, cy + 0.04, 0.82 + K.T), (-0.04, cy + 0.03, 1.2 + K.T), 180, 0.16)
    # wobble .. tunnel: sitting in D at the top (rides the wobble), ears back, eyes wide, then calm
    top = Vector((-0.02, cy + 0.03, 1.2 + K.T))
    for fr, ax, ay in tw:
        if fr % 2 and fr not in (ends("wobble")[0],):
            continue
        p = on_tower(top, (ax, ay))
        sc.frame_set(fr)
        CM.sit(rig["cat"], look=(-20, 0))
        rig["cat"].root.location = p
        rig["cat"].root.rotation_euler = (ax, ay, math.radians(180))
        rig["cat"].key(fr)
    rig["cat"].mood(ends("wobble")[0], 1.0, 0.0, 1.0)
    rig["cat"].mood(F("tubes", 0.5), 1.0, 0.0, 1.0); rig["cat"].mood(F("tubes", 0.8), 0.0, 0.5, 0.0)
    for sh in ("ramp", "tunnel"):
        for u in (0.0, 1.0):
            cat.pose(F(sh, u), top, 180, CM.sit, look=(-15, 20 * (u - 0.5)))
    # castle: on the floor in front, looking up at it
    for u in (0.0, 1.0):
        cat.pose(F("castle", u), (0.16, -0.5, 0), -6, CM.sit, look=(30, 4 - 8 * u))
    rig["cat"].mood(F("castle", 0.0), 0, 0.0, 0.0)
    # gate: walks in through the door (ducking)
    a, b = ends("gate")
    cat.walk(a, F("gate", 0.85), (0.04, -0.85, 0), (0.0, cy - 0.05, 0), look=(-10, 0), crouch=0.04, stride=0.1)
    cat.pose(F("gate", 0.86), (0.0, cy + 0.1, 0), 0, CM.stand, look=(0, 0))
    # tower: walks along the front, past the right tower
    a, b = ends("tower")
    cat.walk(a, b, (0.4, -0.16, 0), (1.3, -0.2, 0), look=(0, 10), stride=0.1)
    # rampup: up the ramp
    a, b = ends("rampup")
    foot, topr = C["ramp_foot"], C["ramp_top"]
    dv = topr - foot
    slope = math.degrees(math.atan2(dv.z, dv.to_2d().length))
    cat.walk(a, b, foot + dv * 0.22 + Vector((0, 0, 0.012)), foot + dv * 0.97 + Vector((0, 0, 0.012)), look=(-8, 0),
             pitch=slope, stride=0.1)
    # tiny: onto the roof, into the tape box, turn round, settle
    a, b = ends("tiny")
    tbp = C["tinybox"].location
    cat.walk(a, F("tiny", 0.25), (topr.x, topr.y + 0.02, topr.z), (tbp.x, tbp.y - 0.02, topr.z), look=(-10, 0), stride=0.06)
    cat.pose(F("tiny", 0.38), (tbp.x, tbp.y + 0.01, topr.z + 0.02), 90, CM.crouch, look=(0, 0))
    for u, look in ((0.5, (10, 0)), (0.75, (12, 8)), (1.0, (14, -4))):
        cat.pose(F("tiny", u), (tbp.x, tbp.y + 0.03, topr.z + 0.045), 175, CM.loaf, look=look)
    rig["cat"].mood(F("tiny", 0.0), 0, 0.0); rig["cat"].mood(F("tiny", 0.55), 0, 0.0)
    rig["cat"].mood(F("tiny", 0.75), 0, 0.7)
    for u in (0.0, 1.0):
        cat.pose(F("ofcourse", u), (tbp.x, tbp.y + 0.03, topr.z + 0.045), 175, CM.loaf, look=(14, -4 + 8 * u))
    rig["cat"].mood(F("ofcourse", 0.0), 0, 0.75)

    # ---------------------------------------------------------------- the owner
    cutter, roll = C["cutter"], C["taperoll"]
    op = Vector((0.72, -0.12, 0.0))
    for u, up in ((0.0, 0.0), (0.5, 1.0), (1.0, 0.0)):
        fr = F("start", u)

        def body(a_, up=up):
            # left foot planted forward, right knee down on the floor
            a_.foot("Left", a_.hips_w + fwd(a_.yaw) * 0.3 + left(a_.yaw) * 0.14 + Vector((0, 0, -a_.hips_w.z + 0.08)),
                    (0, -1, -0.3))
            a_.foot("Right", a_.hips_w - fwd(a_.yaw) * 0.34 + left(a_.yaw) * -0.13 + Vector((0, 0, -a_.hips_w.z + 0.1)),
                    (0, -0.6, -1.0), pole=(-0.1, -0.8, -1.0))
            spine(a_.arm, 22, 0, 0)
            a_.hand("Right", Vector((0.32, cy - 0.18, 0.32 + 0.1 * up)), pole=(-1.0, 0.0, -1.0), dir_world=Vector((-1, 0.3, 0)))
            a_.hand("Left", Vector((0.3, cy - 0.05, 0.42)), pole=(1.0, 0.0, -1.0), dir_world=Vector((-0.5, 0.5, -0.6)))
            fingers(a_.arm, 1.3)
            head(a_.arm, -18, 0, 0)
        O.pose(fr, Vector((op.x, op.y, 0.5)), yaw_to(op, (0.0, cy)), body, seated=True)
        O.face(fr, smug=0.5)
    for u in (0.0, 0.5, 1.0):
        fr = F("tape", u)
        tp = Vector((0.27, cy - 0.24, 0.45 + 0.35 * u))

        def body(a_, tp=tp):
            legs_stand(a_.arm, 0.12); spine(a_.arm, 14, 0, 0)
            a_.hand("Right", tp + Vector((0.06, -0.05, -0.02)), pole=(-1.0, 0.0, -1.0), dir_world=Vector((-1, 0.4, 0)))
            a_.hand("Left", Vector((0.22, cy - 0.22, 0.95)), pole=(1.0, 0.2, -1.0), dir_world=Vector((-0.3, 1, 0)))
            fingers(a_.arm, 1.2)
            head(a_.arm, -10, 0, 0)
        O.pose(fr, Vector((0.68, -0.42, 0.0)), yaw_to((0.68, -0.42), (0.1, cy)), body)
        O.face(fr, calm=0.5)
    ow = Vector((1.25, -0.55, 0.0))
    for u in (0.0, 1.0):
        fr = F("castle", u)
        O.pose(fr, ow, yaw_to(ow, (0.0, cy)), lambda a_, u=u: stand(a_, (12, 0), "hips"))
        O.face(fr, smug=1.0)
    # of course it does: she kneels beside the castle, facepalming; the cat sits in the tape box by her head
    ow2 = Vector((1.1, -0.75, 0.0))
    for u, palm in ((0.0, 0.0), (0.3, 1.0), (1.0, 1.0)):
        fr = F("ofcourse", u)

        def body(a_, palm=palm):
            a_.foot("Left", a_.hips_w + fwd(a_.yaw) * 0.3 + left(a_.yaw) * 0.14 + Vector((0, 0, -a_.hips_w.z + 0.08)),
                    (0, -1, -0.3))
            a_.foot("Right", a_.hips_w - fwd(a_.yaw) * 0.34 + left(a_.yaw) * -0.13 + Vector((0, 0, -a_.hips_w.z + 0.1)),
                    (0, -0.6, -1.0), pole=(-0.1, -0.8, -1.0))
            spine(a_.arm, 8 + 10 * palm, 0, 0)
            hd = bone_world(a_.arm, "mixamorig:Head").translation
            if palm:
                a_.hand("Right", hd + fwd(a_.yaw) * 0.1 + Vector((0, 0, 0.04)), pole=(-1.0, -0.5, -0.6),
                        dir_world=Vector((0, 0, 1)) + left(a_.yaw) * 0.6)
            else:
                a_.hand("Right", a_.W(0.14, -0.16, 0.5), pole=(-1.0, 0.3, -0.5), dir_world=fwd(a_.yaw))
            a_.hand("Left", a_.W(0.27, 0.15, 0.57), pole=(1.0, 0.3, -0.5), dir_world=fwd(a_.yaw))
            fingers(a_.arm, 0.4)
            head(a_.arm, -8 * palm, 0, 0)
        O.pose(fr, Vector((ow2.x, ow2.y, 0.5)), yaw_to(ow2, (0.85, -2.4)), body, seated=True)
        O.face(fr, **({"exhale": 0.9} if palm else {"smug": 0.3}))
    rig["bone_parent"](cutter, O.arm, "mixamorig:RightHand",
                       Matrix.Translation((0.0, 0.08, 0.02)) @ Euler((0, 0, math.radians(90))).to_matrix().to_4x4())
    rig["bone_parent"](roll, O.arm, "mixamorig:RightHand",
                       Matrix.Translation((0.0, 0.09, 0.04)) @ Euler((math.radians(90), 0, 0)).to_matrix().to_4x4())

    # ---------------------------------------------------------------- what is visible when
    want = rig["want"]

    def from_(name):
        return set(names[names.index(name):])
    want(rig["owner_parts"], {"start", "tape", "ofcourse"})
    want([o for o in cutter.children_recursive if o.type == "MESH"], {"start"})
    want([o for o in roll.children_recursive if o.type == "MESH"], {"tape"})
    want([o for o in C["bed"].children_recursive if o.type == "MESH"], {"bed"})
    want([door_piece], {"cut", "high"})
    hide_until = {"B": "stack", "C": "another", "D": "another", "LK": "ramp", "L1": "ramp", "L2": "ramp", "R1": "ramp", "R2": "ramp"}
    want([A_.panels["top"]], from_("start"))          # the bed's box is open until the build starts
    for key, bx in boxes.items():
        meshes = [o for o in bx.root.children_recursive if o.type == "MESH" and not o.hide_render]
        if key in hide_until:
            want(meshes, from_(hide_until[key]))
        elif key.startswith("T"):
            want(meshes, from_("tunnel"))
        elif key not in ("A",):
            want(meshes, from_("castle"))
    want(tapes, from_("tape"))
    want(C["tubes"], from_("tubes"))
    want(C["ramp"], from_("ramp"))
    want(C["hammock"], from_("ramp"))
    want([o for fl in C["flags"] for o in fl.children_recursive if o.type == "MESH"], from_("castle"))
    want([o for o in C["tinybox"].children_recursive if o.type == "MESH"], from_("castle"))
    want(C["decals"][2:], from_("castle"))
    want(rig["cat"].parts, set(names) - {"ramp_none"})
    return C


# ============================================================================= cameras
def cam_plan(rig):
    cy = 0.4
    foot = rig["castle"]["ramp_foot"]; top = rig["castle"]["ramp_top"]; dv = top - foot
    return {
        "bed": (28, lambda u, fr: (lerp((1.9, -2.72, 0.42), (1.8, -2.58, 0.4), u), (1.45, -0.98, 0.25)), 4.0, 0.15),
        "box": (30, lambda u, fr: (lerp((0.32, -0.38, 1.48), (0.27, -0.3, 1.36), _ease(u)), (0.02, cy, 0.1)), 4.0, 0.12),
        "start": (22, lambda u, fr: (lerp((-0.92, -1.02, 0.95), (-0.86, -0.95, 0.92), u), (0.2, 0.05, 0.42)), None, 0.15),
        "cut": (32, lambda u, fr: (lerp((0.42, -1.05, 0.32), (0.38, -0.95, 0.3), u), (0.02, cy - 0.2, 0.22)), 4.0, 0.12),
        "high": (32, lambda u, fr: (lerp((1.55, 0.4, 0.9), (1.62, 0.52, 0.98), u), (2.4, 2.6, 1.75)), None, 0.15),
        "stack": (28, lambda u, fr: (lerp((0.0, -1.3, 0.55), (0.0, -1.22, 0.6), u), lerp((0.0, cy, 0.46), (0.0, cy, 0.5), u)), None, 0.12),
        "hole": (28, lambda u, fr: (lerp((0.0, -1.22, 0.62), (0.0, -1.15, 0.7), u), lerp((0.0, cy, 0.52), (0.0, cy, 0.62), u)), None, 0.12),
        "another": (26, lambda u, fr: (lerp((0.0, -1.45, 0.72), (0.0, -1.9, 1.0), _ease(u)), (0.0, cy, 0.62 + 0.3 * _ease(u))), None, 0.12),
        "wobble": (28, lambda u, fr: (lerp((0.55, -1.9, 1.35), (0.5, -1.8, 1.35), u), (0.0, cy, 1.25)), None, 0.3),
        "tape": (22, lambda u, fr: (lerp((-0.95, -1.75, 0.95), (-0.9, -1.68, 1.05), u), lerp((0.32, -0.12, 0.6), (0.3, -0.1, 0.78), u)), None, 0.12),
        "tubes": (22, lambda u, fr: (lerp((1.1, -2.3, 1.0), (1.0, -2.2, 1.05), u), (0.0, cy, 0.8)), None, 0.15),
        "ramp": (22, lambda u, fr: (lerp((2.45, -2.45, 1.05), (2.3, -2.3, 1.0), u), (0.12, cy, 0.5)), None, 0.15),
        "tunnel": (24, lambda u, fr: (lerp((-0.45, -1.35, 1.2), (-0.8, -1.25, 1.25), _ease(u)), lerp((-1.3, 0.45, 0.15), (-2.0, 0.6, 0.2), _ease(u))), None, 0.12),
        "castle": (22, lambda u, fr: (lerp((0.36, -1.2, 0.2), (0.5, -2.75, 1.0), _ease(u)), lerp((0.08, cy, 0.85), (0.0, cy, 0.64), _ease(u))), None, 0.15),
        "gate": (28, lambda u, fr: (lerp((0.45, -1.4, 0.24), (0.3, -1.05, 0.22), u), lerp((0.03, -0.45, 0.14), (0.0, cy - 0.22, 0.16), u)), None, 0.15),
        "tower": (28, lambda u, fr: ((0.35 + 0.95 * u, -1.8, 0.36), (0.45 + 0.95 * u, -0.1, 0.3)), None, 0.15),
        "rampup": (26, lambda u, fr: (lerp((0.55, -1.38, 0.4), (0.3, -1.1, 0.62), u),
                                      foot + dv * (0.3 + 0.62 * u) + Vector((0, 0, 0.1))), None, 0.15),
        "tiny": (34, lambda u, fr: (lerp((0.3, -0.95, 1.3), (0.5, -0.4, 1.1), _ease(min(1.0, u * 1.6))), lerp((0.8, 0.42, 0.8), (0.78, 0.33, 0.86), _ease(min(1.0, u * 1.6)))), None, 0.12),
        "ofcourse": (30, lambda u, fr: (lerp((0.86, -2.45, 1.46), (0.87, -2.32, 1.44), u), (0.98, 0.0, 0.95)), None, 0.15),
    }


def _look(loc, tgt, roll=0.0):
    d = (Vector(tgt) - Vector(loc)).normalized()
    q = d.to_track_quat("-Z", "Y")
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return q.to_euler()


def cameras(rig):
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    for name, t0, t1, v in SHOTS:
        lens, fn, fstop, shake = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.lens = lens
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.02; cd.clip_end = 2000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        tgt = bpy.data.objects.new("Tgt_" + name, None); coll.objects.link(tgt)
        r = random.Random(hash(name) % 1000)
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            loc, g = fn(u, fr)
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + ph[0]) + 0.5 * math.sin(t * 5.3 + ph[1]),
                          math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 4.1 + ph[3]),
                          math.sin(t * 2.6 + ph[4]) + 0.5 * math.sin(t * 6.2 + ph[5]))) * 0.006 * (shake(u) if callable(shake) else shake)
            cam.location = Vector(loc) + jit; cam.keyframe_insert("location", frame=fr)
            tgt.location = Vector(g); tgt.keyframe_insert("location", frame=fr)
            cam.rotation_euler = _look(cam.location, g); cam.keyframe_insert("rotation_euler", frame=fr)
        if fstop:
            cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam
