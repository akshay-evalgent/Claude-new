"""What happens in each shot, and a camera per shot.

World: the house's back wall at y = 0 (kitchen behind it, y < 0), the yard north of it (backyard.py)."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import geo as G
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, arms_hang, legs_stand
import backyard as BY
import kitchen as KI
import props as PR
from timeline import FPS, SHOTS, SHOT, END, f

FL, CT = BY.FL, KI.CT


# ============================================================================= timing / maths
def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return a + int(round((b - a) * u))


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def seg(u, pts):
    """Piecewise through [(u, value)] (Vector or float), eased between keys."""
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, a), (u1, b) in zip(pts, pts[1:]):
        if u <= u1:
            k = ease((u - u0) / max(1e-6, u1 - u0))
            return a.lerp(b, k) if isinstance(a, Vector) else a + (b - a) * k
    return pts[-1][1]


def fwd(yaw):
    r = math.radians(yaw)
    return Vector((math.sin(r), -math.cos(r), 0))


def left(yaw):
    r = math.radians(yaw)
    return Vector((math.cos(r), math.sin(r), 0))


def frame_quat(z_axis, y_hint):
    """Rotation whose local +Z is z_axis and local +Y is as close to y_hint as it can be."""
    z = Vector(z_axis).normalized()
    y = Vector(y_hint) - z * Vector(y_hint).dot(z)
    if y.length < 1e-5:
        y = z.orthogonal()
    y.normalize()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_quaternion()


def key_obj(o, fr, loc=None, quat=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=fr)
    if quat is not None:
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = quat; o.keyframe_insert("rotation_quaternion", frame=fr)
    if scale is not None:
        o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
        o.keyframe_insert("scale", frame=fr)


def constant_at(o, frames):
    """Make the keys at these frames jump (constant) instead of easing into the next."""
    for fc in G.fcurves(o):
        for k in fc.keyframe_points:
            if int(round(k.co[0])) in frames:
                k.interpolation = "CONSTANT"


PARK = V(0, 0, -60)


# ============================================================================= actor
class Actor(anim.Character):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0, drop=0.0, ground=0.0):
        """loc is the ground point under the hips (or, seated, the hips); drop lowers the hips."""
        self.begin(fr)
        hips = V(loc) + Vector((0, 0, self.hip - drop)) if not seated else V(loc)
        self.place(fr, hips, yaw, pitch, 0, self.hip)
        self.yaw = yaw
        self.hips_w = hips
        self.ground = V(loc).z if not seated else ground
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

    def W(self, fx, lx, dz):
        """A point fx ahead, lx to the left and dz above the hips."""
        return self.hips_w + fwd(self.yaw) * fx + left(self.yaw) * lx + Vector((0, 0, dz))

    def plant(self, spread=0.12, stagger=0.06, out=0.0, z=None):
        gz = self.ground if z is None else z
        for side, sg, st in (("Left", 1, stagger), ("Right", -1, -stagger)):
            p = Vector((self.hips_w.x, self.hips_w.y, gz + 0.085)) + fwd(self.yaw) * st + left(self.yaw) * sg * spread
            self.foot(side, p, (sg * out, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))

    def seated_legs(self, floor_z, reach=0.38, spread=0.14):
        for side, sg in (("Left", 1), ("Right", -1)):
            p = self.hips_w + fwd(self.yaw) * reach + left(self.yaw) * sg * spread
            self.foot(side, Vector((p.x, p.y, floor_z + 0.09)), (0, -1, -0.25), pole=(sg * 0.1, -1.0, 0.8))

    def head_world(self):
        bpy.context.view_layer.update()
        m = self.arm.matrix_world @ self.arm.pose.bones["mixamorig:Head"].matrix
        return m.translation.copy()


# ============================================================================= where things are
STOOL = KI.STOOLS[0]
STOOL_SEAT = FL + 0.751 * 0.86
K_HIPS = V(STOOL.x, STOOL.y + 0.02, STOOL_SEAT + 0.09)         # sitting at the island, facing +Y
TUB_AT = V(3.55, -0.5, CT)                                       # the tub of water, right of the sink
FREEZER_IN = V(5.1, -3.35, FL + 0.16)                            # where the ice block lies in the freezer
LAWN_CHAIR = V(BY.CHAIR.x, BY.CHAIR.y, 0.0)
SEAT_Y = V(LAWN_CHAIR.x, LAWN_CHAIR.y + 0.04, 0.53)              # in the lawn chair, facing -Y (the house)
HC = V(BY.SLAB_C.x, BY.SLAB_C.y, 0.0)                            # hole / pit centre
HEAP = V(HC.x - 0.35, HC.y + 0.78, 0.0)                          # the spoil heap from digging the hole
PAPER_LAND = V(HC.x - 0.2, HC.y + 0.25, BY.SLAB_T + 0.004)
PIT_FLOOR = (-0.06, -0.86)                                        # the pit floor at the start / end of the dig


def tv_point(K, lx, lz, out=0.0):
    """A point on the TV picture (lx along it, lz up from its centre), `out` metres in front of it."""
    tv = K["tv"]
    bpy.context.view_layer.update()
    m = tv["root"].matrix_world
    p = m @ (tv["screen_c"] + V(lx, -out, lz))
    return p


def tv_normal(K):
    bpy.context.view_layer.update()
    return (K["tv"]["root"].matrix_world.to_3x3() @ V(0, -1, 0)).normalized()


# ============================================================================= performance
def perform(rig):
    Y = rig["you"]
    P, K = rig["props"], rig["kitchen"]
    phone, mug, card, jh = P["phone"]["body"], P["mug"], P["card"], P["jackhammer"]["root"]
    spade = P["spade"]
    tv_dir = (tv_point(K, 0, 0) - (K_HIPS + V(0, 0, 0.65)))

    def sit_k(a_):
        a_.seated_legs(FL, 0.36, 0.14)

    def look_tv(a_, extra_pitch=0.0):
        d = tv_dir
        yaw_rel = math.degrees(math.atan2(-d.x, d.y))           # + = to the left of facing +Y
        head(a_.arm, math.degrees(math.atan2(d.z, d.xy.length)) + extra_pitch, yaw_rel * 0.75, 0)
        spine(a_.arm, 4, yaw_rel * 0.25, 0)

    mug_counter = V(K_HIPS.x + 0.12, -3.2, CT)

    # ---------------------------------------------------------------- news / because: at the island, mug in hand, eyes on the TV
    for shot, us in (("news", (0.0, 1.0)), ("because", (0.0, 1.0)), ("newcard", ()), ("fedup", ())):
        for u in us:
            fr = F(shot, u)
            st = {}

            def body(a_, st=st, u=u):
                sit_k(a_)
                look_tv(a_)
                m = a_.W(0.3, -0.12, 0.34 + 0.02 * u)
                st["m"] = m
                a_.hand("Right", m + V(0.0, 0.0, -0.03) - left(a_.yaw) * 0.05, pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.4))
                a_.hand("Left", a_.W(0.36, 0.2, 0.17), pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.2))
                fingers(a_.arm, 0.75)
            Y.pose(fr, K_HIPS, 180.0, body, seated=True, ground=FL)
            Y.face(fr, deadpan=0.8 if shot == "news" else 1.0)
            key_obj(mug, fr, st["m"], Quaternion())
    # ---------------------------------------------------------------- fedup: mug slammed down, palm to the forehead, a head shake
    fed = [(0.0, "hold"), (0.22, "slam"), (0.45, "palm"), (0.62, "shakeL"), (0.8, "shakeR"), (1.0, "palm")]
    for u, kind in fed:
        fr = F("fedup", u)
        st = {}

        def body(a_, kind=kind, st=st):
            sit_k(a_)
            if kind == "hold":
                look_tv(a_)
                m = a_.W(0.3, -0.12, 0.36)
            else:
                spine(a_.arm, 14, 0, 0)
                yaw_h = {"shakeL": 14, "shakeR": -14}.get(kind, 0)
                head(a_.arm, -14 if kind != "slam" else -4, yaw_h, 0)
                m = mug_counter + V(0, 0, 0.0)
            st["m"] = m
            a_.hand("Right", m + V(0, 0, 0.05) - left(a_.yaw) * 0.05, pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.3))
            if kind in ("palm", "shakeL", "shakeR"):
                bpy.context.view_layer.update()
                hw = a_.head_world()
                a_.hand("Left", hw + fwd(a_.yaw) * 0.11 + V(0, 0, 0.06), pole=(1.0, -0.6, -1.0), dir_world=V(0, 0, 1) - fwd(a_.yaw) * 0.6)
            else:
                a_.hand("Left", a_.W(0.36, 0.2, 0.17), pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.2))
            fingers(a_.arm, 0.7)
        Y.pose(fr, K_HIPS, 180.0, body, seated=True, ground=FL)
        Y.face(fr, fedup=1.0 if kind != "hold" else 0.6)
        key_obj(mug, fr, st["m"], Quaternion())
    # the mug stays on the counter afterwards
    key_obj(mug, F("apr", 0.0), mug_counter, Quaternion())
    key_obj(mug, F("newcard", 0.0) - 1, mug_counter, Quaternion())

    # ---------------------------------------------------------------- apr: the card's app on the phone, rate jumps
    for u in (0.0, 0.35, 0.45, 1.0):
        fr = F("apr", u)
        st = {}

        def body(a_, st=st, u=u):
            sit_k(a_)
            spine(a_.arm, 10, 0, 0); head(a_.arm, -22 + (6 if u >= 0.45 else 0), 0, 0)
            ph = a_.W(0.33, -0.02, 0.36 + (0.03 if u >= 0.45 else 0.0))
            st["ph"] = ph
            a_.hand("Right", ph - left(a_.yaw) * 0.07 - fwd(a_.yaw) * 0.12 + V(0, 0, -0.14), pole=(-1.0, 0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.9))
            a_.hand("Left", a_.W(0.36, 0.2, 0.17), pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.2))
            fingers(a_.arm, 0.6)
        Y.pose(fr, K_HIPS, 180.0, body, seated=True, ground=FL)
        Y.face(fr, **({"deadpan": 0.6} if u < 0.4 else {"shock": 1.0}))
        bpy.context.view_layer.update()
        eye = Y.head_world() + fwd(180.0) * 0.08 + V(0, 0, 0.04)
        zz = (eye - st["ph"]).normalized()
        key_obj(phone, fr, st["ph"], frame_quat(zz, V(0, 0, 1) + fwd(180.0) * 0.3))
        if u == 0.0:
            rig["apr_eye"] = eye.copy(); rig["apr_phone"] = st["ph"].copy()

    # ---------------------------------------------------------------- drop: at the counter, the card falls into the tub of water
    stand_c = V(TUB_AT.x - 0.05, TUB_AT.y - 0.55, FL)
    for u in (0.0, 1.0):
        fr = F("drop", u)

        def body(a_, u=u):
            legs_stand(a_.arm, 0.06); a_.plant(0.12, 0.04)
            spine(a_.arm, 14, 0, 0); head(a_.arm, -38, 0, 0)
            a_.hand("Right", TUB_AT + V(-0.03, -0.02, 0.29 + 0.02 * u), pole=(-1.0, 0.2, -1.0), dir_world=V(0, 0.3, -1))
            a_.hand("Left", V(TUB_AT.x - 0.32, TUB_AT.y - 0.05, CT + 0.03), pole=(1.0, 0.0, -1.0), dir_world=V(0, 1, -0.3))
            fingers(a_.arm, 0.5 if u == 0.0 else 0.1)
        Y.pose(fr, stand_c, 180.0, body)
        Y.face(fr, fedup=0.7)

    # ---------------------------------------------------------------- see: leaning over the open freezer, tempted; a hand reaches in
    fz = KI.FREEZER
    for u in (0.0, 0.5, 1.0):
        fr = F("see", u)

        def body(a_, u=u):
            legs_stand(a_.arm, 0.07, knee=4); a_.plant(0.13, 0.0)
            spine(a_.arm, 44 + 8 * u, 0, 0); head(a_.arm, -34, 0, 0)
            a_.hand("Left", V(fz[0] + 0.02, -2.98, FL + KI.FREEZER_H + 0.01), pole=(1.0, 0.0, -1.0), dir_world=V(1, 0, -0.4))
            reach = lerp(V(fz[0] + 0.02, -3.72, FL + KI.FREEZER_H + 0.01), FREEZER_IN + V(-0.02, -0.04, 0.2), ease((u - 0.45) / 0.55))
            a_.hand("Right", reach, pole=(-1.0, 0.0, -1.0), dir_world=V(1, 0, -0.6) if u < 0.5 else V(0.4, 0, -1))
            fingers(a_.arm, 0.35)
        Y.pose(fr, V(fz[0] - 0.42, -3.35, FL), 90.0, body)
        Y.face(fr, tempted=1.0)
        if u == 0.5:
            rig["see_face"] = Y.head_world()

    # ---------------------------------------------------------------- dig: one big spadeful into the hole over the ice
    stand_d = V(HC.x - 0.82, HC.y + 0.05, 0.0)
    scoop = [(0.0, V(HEAP.x + 0.05, HEAP.y - 0.15, 0.02), V(HC.x - 0.82, HC.y + 0.45, 0.98), 0.0),
             (0.32, V(HEAP.x + 0.2, HEAP.y - 0.35, 0.28), V(HC.x - 0.7, HC.y + 0.25, 1.08), 0.0),
             (0.58, V(HC.x + 0.05, HC.y + 0.02, 0.32), V(HC.x - 0.62, HC.y + 0.05, 0.98), 0.0),
             (0.72, V(HC.x + 0.08, HC.y + 0.02, 0.26), V(HC.x - 0.6, HC.y + 0.05, 0.92), 95.0),
             (1.0, V(HC.x + 0.06, HC.y + 0.0, 0.22), V(HC.x - 0.62, HC.y + 0.05, 0.92), 80.0)]
    for u, tip, top, roll in scoop:
        fr = F("dig", u)
        ax = (top - tip).normalized()
        q = frame_quat(ax, V(1, 0, 0))
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
        key_obj(spade, fr, tip + ax * 0.503, q)
        grip_top = tip + ax * 1.04; grip_mid = tip + ax * 0.68

        def body(a_, grip_top=grip_top, grip_mid=grip_mid, u=u):
            legs_stand(a_.arm, 0.08, knee=10); a_.plant(0.16, 0.08)
            spine(a_.arm, 24 + 10 * (1 - abs(u - 0.5) * 2), -10, 0); head(a_.arm, -30, 0, 0)
            a_.hand("Right", grip_top, pole=(-1.0, -0.4, -1.0), dir_world=ax)
            a_.hand("Left", grip_mid, pole=(1.0, 0.3, -1.0), dir_world=ax)
            fingers(a_.arm, 0.9)
        Y.pose(fr, stand_d, 90.0, body, drop=0.06)
        Y.face(fr, effort=1.0)
    key_obj(spade, 1, PARK, Quaternion())
    key_obj(spade, F("dig", 0.0) - 1, PARK, Quaternion())
    key_obj(spade, F("dig", 1.0) + 1, PARK, Quaternion())
    constant_at(spade, {1, F("dig", 0.0) - 1, F("dig", 1.0)})

    # ---------------------------------------------------------------- pour: "the plan", held up, then tossed into the wet concrete
    plan = P["plan"]
    stand_p = V(BY.SLAB[0] - 0.55, HC.y - 0.25, 0.0)
    for u in (0.0, 0.32, 0.45, 1.0):
        fr = F("pour", u)
        st = {}

        def body(a_, u=u, st=st):
            legs_stand(a_.arm, 0.06); a_.plant(0.13, 0.05)
            throw = u >= 0.45
            spine(a_.arm, 6 if not throw else 16, 0, 0); head(a_.arm, -8 if not throw else -24, 0, 0)
            p = a_.W(0.34 if not throw else 0.55, 0.0, 0.42 if u < 0.32 else (0.62 if not throw else 0.25))
            st["p"] = p
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, p + left(a_.yaw) * sg * 0.1 - fwd(a_.yaw) * 0.02, pole=(sg * 1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.3))
            fingers(a_.arm, 0.5 if not throw else 0.1)
        Y.pose(fr, stand_p, 90.0, body)
        Y.face(fr, **({"smug": 1.0} if u < 0.45 else {"grin": 1.0}))
        if u <= 0.32:
            key_obj(plan, fr, st["p"] + fwd(90.0) * 0.06 + V(0, 0, 0.06), frame_quat(V(-0.55, -1.0, 0.1), V(0, 0, 1)))
    # the paper flies onto the concrete and lies there, sinking in a little
    key_obj(plan, F("pour", 0.6), PAPER_LAND + V(-0.3, -0.1, 0.45), frame_quat(V(0, 0, 1) - fwd(90.0) * 0.6, V(1, 0.4, 0)))
    key_obj(plan, F("pour", 0.75), PAPER_LAND, frame_quat(V(0, 0, 1), V(0.3, 1, 0)))
    key_obj(plan, F("pour", 1.0), PAPER_LAND - V(0, 0, 0.012), frame_quat(V(0, 0, 1), V(0.3, 1, 0)))
    key_obj(plan, 1, PARK, Quaternion())
    key_obj(plan, F("pour", 0.0) - 1, PARK, Quaternion())
    key_obj(plan, F("pour", 1.0) + 1, PARK, Quaternion())
    constant_at(plan, {1, F("pour", 0.0) - 1, F("pour", 1.0)})

    # ---------------------------------------------------------------- shed: you watch it go up, hands on hips
    for u in (0.0, 1.0):
        fr = F("shed", u)

        def body(a_, u=u):
            legs_stand(a_.arm, 0.09); a_.plant(0.15, 0.02, 0.1)
            spine(a_.arm, -4, 0, 0); head(a_.arm, 6 + 6 * u, 0, 0)
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, a_.W(0.02, sg * 0.21, 0.05), pole=(sg * 1.0, 1.0, 0.0), dir_world=V(0, 0, -1) - fwd(a_.yaw) * 0.5)
            fingers(a_.arm, 0.6)
        Y.pose(fr, V(0.75, 10.75, 0.0), 120.0, body)
        Y.face(fr, smug=1.0)

    # ---------------------------------------------------------------- lock: your hand snaps the padlock shut
    lock = rig["set"]["shed"]["padlock"]
    lock_home = lock.location.copy()
    rig["lock_home"] = lock_home.copy()
    for u, closed in ((0.0, 0.0), (0.4, 0.0), (0.62, 1.0), (1.0, 1.0)):
        fr = F("lock", u)
        rx = math.radians(38.0 * (1 - closed))
        key_obj(lock, fr, lock_home + V(0, -0.025 * (1 - closed), -0.02 * (1 - closed)), Euler((rx, 0, 0)).to_quaternion())

        def body(a_, u=u, closed=closed):
            legs_stand(a_.arm, 0.07); a_.plant(0.12, 0.04)
            spine(a_.arm, 6, -12, 0); head(a_.arm, -14, -10, 0)
            tgt = lock_home + V(-0.02, -0.11 - 0.03 * (1 - closed), -0.1 - 0.02 * (1 - closed))
            if u == 0.0:
                tgt = tgt + V(0.04, -0.16, -0.14)
            a_.hand("Right", tgt, pole=(-1.0, 0.0, -1.0), dir_world=V(0.0, 1.0, 0.3))
            a_.hand("Left", a_.W(0.06, 0.24, -0.08), pole=(1.0, 0.2, -1.0), dir_world=V(0, 0, -1))
            fingers(a_.arm, 0.55)
        Y.pose(fr, V(lock_home.x - 0.2, lock_home.y - 0.55, 0.0), 180.0, body)
        Y.face(fr, smug=1.0)
    key_obj(lock, 1, lock_home + V(0, -0.025, -0.02), Euler((math.radians(38.0), 0, 0)).to_quaternion())
    key_obj(lock, F("lock", 0.0) - 1, lock_home + V(0, -0.025, -0.02), Euler((math.radians(38.0), 0, 0)).to_quaternion())

    # ---------------------------------------------------------------- sales / loan: in the lawn chair, phone in hand
    chair_keys = [("sales", 0.0, "calm"), ("sales", 0.45, "calm"), ("sales", 0.62, "shock"), ("sales", 1.0, "shock"),
                  ("loan", 0.0, "think"), ("loan", 0.32, "press0"), ("loan", 0.42, "press1"), ("loan", 0.55, "grin"), ("loan", 1.0, "grin")]
    for shot, u, kind in chair_keys:
        fr = F(shot, u)
        st = {}

        def body(a_, kind=kind, st=st):
            a_.seated_legs(0.0, 0.48, 0.15)
            up = kind not in ("calm",)
            spine(a_.arm, 2 if not up else 16, 0, 0); head(a_.arm, -26 if up else -18, 0, 0)
            ph = a_.W(0.3 if not up else 0.36, 0.05, 0.5 if not up else 0.56)
            st["ph"] = ph
            a_.hand("Left", ph + left(a_.yaw) * 0.06 - fwd(a_.yaw) * 0.15 + V(0, 0, -0.21), pole=(1.0, 0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.45))
            a_.hand("Right", a_.W(0.18, -0.24, 0.06), pole=(-1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.4))
            fingers(a_.arm, 0.55)
        Y.pose(fr, SEAT_Y, 0.0, body, seated=True, ground=0.0)
        Y.face(fr, **{"calm": {"smug": 0.8}, "shock": {"shock": 1.0}, "think": {"tempted": 1.0}, "press0": {"tempted": 1.0},
                      "press1": {"grin": 0.6}, "grin": {"grin": 1.0}}[kind])
        bpy.context.view_layer.update()
        eye = Y.head_world() + fwd(0.0) * 0.08 + V(0, 0, 0.04)
        zz = (eye - st["ph"]).normalized()
        key_obj(phone, fr, st["ph"], frame_quat(zz, V(0, 0, 1) + fwd(0.0) * 0.3))
        rig.setdefault("chair_phone", {})[(shot, u)] = (st["ph"].copy(), eye.copy())
    key_obj(phone, 1, PARK, Quaternion())
    key_obj(phone, F("apr", 0.0) - 1, PARK, Quaternion())
    key_obj(phone, F("apr", 1.0) + 1, PARK, Quaternion())
    key_obj(phone, F("sales", 0.0) - 1, PARK, Quaternion())
    key_obj(phone, F("loan", 1.0) + 1, PARK, Quaternion())
    constant_at(phone, {1, F("apr", 0.0) - 1, F("apr", 1.0), F("sales", 0.0) - 1, F("loan", 1.0)})

    # ---------------------------------------------------------------- hammer: the jackhammer comes up, low and heroic
    stand_h = V(HC.x - 0.1, BY.SHED[1] - 1.05, 0.0)
    for u in (0.0, 0.45, 0.7, 1.0):
        fr = F("hammer", u)
        lift = ease(u / 0.45)
        tip = V(stand_h.x + 0.02, stand_h.y - 0.4, 0.0 + 0.16 * lift)
        st = {}
        key_obj(jh, fr, tip, frame_quat(V(0, 0, 1), V(0, -1, 0)))

        def body(a_, tip=tip, lift=lift):
            legs_stand(a_.arm, 0.12, knee=8); a_.plant(0.2, 0.05, 0.15)
            spine(a_.arm, 22 * (1 - lift) + 2, 0, 0); head(a_.arm, -6 + 14 * lift, 0, 0)
            bar = tip + V(0, 0, 0.82)
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, bar + left(a_.yaw) * sg * 0.15 - fwd(a_.yaw) * 0.04, pole=(sg * 0.6, 0.6, -1.0), dir_world=fwd(a_.yaw) - V(0, 0, 0.35))
            fingers(a_.arm, 0.95)
        Y.pose(fr, stand_h, 0.0, body, drop=0.04 * (1 - lift))
        Y.face(fr, **({"effort": 1.0} if u < 0.6 else {"grin": 1.0}))

    # ---------------------------------------------------------------- breaking: jackhammering the slab inside the shed
    stand_b = V(HC.x - 0.55, HC.y + 0.02, BY.SLAB_T)
    r = random.Random(4)
    a, b = F("breaking", 0.0), F("breaking", 1.0)
    for fr in range(a, b + 1, 2):
        jit = V(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)) * 0.01
        tip = V(HC.x + 0.04, HC.y + 0.02, BY.SLAB_T - (0.06 if fr > F("breaking", 0.3) else 0.0)) + jit
        key_obj(jh, fr, tip, frame_quat(V(-0.12, 0, 1), V(1, 0, 0)))

        def body(a_, tip=tip):
            legs_stand(a_.arm, 0.12, knee=12); a_.plant(0.18, 0.04, 0.1)
            spine(a_.arm, 24, 0, 0); head(a_.arm, -36, 0, 0)
            bar = tip + V(-0.12, 0, 0.82)
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, bar + left(a_.yaw) * sg * 0.15 - fwd(a_.yaw) * 0.04, pole=(sg * 0.6, 0.6, -1.0), dir_world=fwd(a_.yaw) - V(0, 0, 0.35))
            fingers(a_.arm, 0.95)
        Y.pose(fr, stand_b + jit * 0.6, 90.0, body, drop=0.05)
        Y.face(fr, effort=1.0)

    # ---------------------------------------------------------------- days: a time-lapse in the pit (jumps between poses)
    a, b = F("days", 0.0), F("days", 1.0)
    r = random.Random(12)
    kinds = ["hammer", "shovel", "hammer", "rest", "hammer", "shovel", "hammer", "shovel", "hammer"]
    k = 0
    for fr in range(a, b + 1, 3):
        u = (fr - a) / max(1, b - a)
        floor = PIT_FLOOR[0] + (PIT_FLOOR[1] - PIT_FLOOR[0]) * u
        kind = kinds[k % len(kinds)]; k += 1
        off = V(r.uniform(-0.18, 0.18), r.uniform(-0.18, 0.18), 0)
        yaw = r.choice((60.0, 100.0, 140.0, 200.0, 250.0))
        stand = V(HC.x, HC.y, floor) + off
        tip = V(HC.x, HC.y, floor) + off * -0.6 + fwd(yaw) * 0.45
        if kind == "hammer":
            key_obj(jh, fr, tip, frame_quat(V(0, 0, 1), fwd(yaw)))
        else:
            key_obj(jh, fr, V(HC.x + 0.45, HC.y - 0.42, floor), frame_quat(V(0.35, 0.2, 1), V(1, 0, 0)))

        def body(a_, kind=kind, tip=tip, floor=floor):
            legs_stand(a_.arm, 0.12, knee=14); a_.plant(0.17, 0.05, 0.1)
            if kind == "hammer":
                spine(a_.arm, 24, 0, 0); head(a_.arm, -34, 0, 0)
                bar = tip + V(0, 0, 0.82)
                for side, sg in (("Left", 1), ("Right", -1)):
                    a_.hand(side, bar + left(a_.yaw) * sg * 0.15 - fwd(a_.yaw) * 0.04, pole=(sg * 0.6, 0.6, -1.0), dir_world=fwd(a_.yaw) - V(0, 0, 0.35))
            elif kind == "shovel":
                spine(a_.arm, 48, 0, 0); head(a_.arm, -30, 0, 0)
                for side, sg in (("Left", 1), ("Right", -1)):
                    a_.hand(side, a_.W(0.5, sg * 0.15, -0.3), pole=(sg * 1.0, -0.3, -1.0), dir_world=V(0, 0, -1))
            else:
                spine(a_.arm, 8, 0, 0); head(a_.arm, 18, 0, 0)
                a_.hand("Left", a_.W(0.05, 0.2, 0.05), pole=(1.0, 1.0, 0.0))
                a_.hand("Right", a_.W(0.1, -0.12, 0.62), pole=(-1.0, 0.0, -1.0), dir_world=V(0, 0, 1))
            fingers(a_.arm, 0.9)
        Y.pose(fr, stand, yaw, body, drop=0.06)
        Y.face(fr, **({"effort": 1.0} if kind != "rest" else {"deadpan": 1.0}))
    # make the time-lapse jump instead of sliding between its poses
    jumps = set(range(a, b + 1, 3))
    constant_at(Y.arm, jumps); constant_at(jh, jumps)

    # ---------------------------------------------------------------- reach: rock bottom, the card comes up out of the slush
    floor = PIT_FLOOR[1]
    blk = V(HC.x + 0.12, HC.y + 0.18, floor)
    rig["block_bottom"] = blk
    for u in (0.0, 0.3, 0.55, 1.0):
        fr = F("reach", u)
        st = {}

        def body(a_, u=u, st=st):
            legs_stand(a_.arm, 0.14, knee=30 - 20 * ease(u)); a_.plant(0.18, 0.06, 0.12)
            bend = 58 if u < 0.3 else (40 if u < 0.55 else 6)
            spine(a_.arm, bend, 0, 0); head(a_.arm, -30 if u < 0.55 else 10, 0, 0)
            if u < 0.55:
                c = blk + V(0, 0, 0.06 + (0.05 if u >= 0.3 else 0.0))
            else:
                c = a_.W(0.3, -0.1, 0.72)
            st["c"] = c
            if u >= 0.55:
                a_.hand("Right", c + V(0, 0, -0.06) - fwd(a_.yaw) * 0.03, pole=(-1.0, -0.2, -1.0), dir_world=V(0, 0, 1))
            else:
                a_.hand("Right", c + V(0, 0, 0.02), pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.8))
            a_.hand("Left", a_.W(0.2, 0.22, 0.05 if u < 0.55 else 0.3), pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.3))
            fingers(a_.arm, 0.55)
        Y.pose(fr, V(HC.x - 0.2, HC.y - 0.15, floor), 45.0, body, drop=0.42 * (1 - ease(u / 0.55)) if u < 0.55 else 0.0)
        Y.face(fr, **({"effort": 0.8} if u < 0.55 else {"grin": 1.0}))
        key_obj(card, fr, st["c"] + V(0, 0, 0.03), frame_quat(V(0, 0, 1) if u < 0.55 else V(0.45, -0.55, 0.7), fwd(45.0) if u < 0.55 else V(-0.4, 0.4, 0.6)))
        if u == 1.0:
            rig["reach_card"] = st["c"] + V(0, 0, 0.03)
    # ---------------------------------------------------------------- expired: the card to the camera, then your face falls
    for u in (0.0, 1.0):
        fr = F("expired", u)
        st = {}

        def body(a_, u=u, st=st):
            legs_stand(a_.arm, 0.12); a_.plant(0.16, 0.05)
            spine(a_.arm, 4, 0, 0); head(a_.arm, -4 + 4 * u, 0, 0)
            c = a_.W(0.34, -0.04, 0.6 - 0.02 * u)
            st["c"] = c
            a_.hand("Right", c - fwd(a_.yaw) * 0.06 + V(0, 0, -0.06) - left(a_.yaw) * 0.03, pole=(-1.0, -0.2, -1.0), dir_world=V(0, 0, 1) - fwd(a_.yaw) * 0.2)
            a_.hand("Left", a_.W(0.12, 0.22, 0.1), pole=(1.0, 0.0, -1.0), dir_world=V(0, 0, -1))
            fingers(a_.arm, 0.55)
        Y.pose(fr, V(HC.x - 0.1, HC.y + 0.1, floor), 20.0, body)
        Y.face(fr, **({"grin": 0.5} if u == 0.0 else {"dismay": 1.0}))
        key_obj(card, fr, st["c"], frame_quat(fwd(20.0) + V(0, 0, 0.08), V(0, 0, 1)))
        rig.setdefault("expired_card", {})[u] = st["c"].copy()
    key_obj(card, F("drop", 0.0) - 1, PARK, Quaternion())
    key_obj(card, F("reach", 0.0) - 1, PARK, Quaternion())
    key_obj(card, F("expired", 1.0) + 1, PARK, Quaternion())
    constant_at(card, {F("drop", 0.0) - 1, F("reach", 0.0) - 1, F("expired", 1.0)})
    # ---------------------------------------------------------------- newcard: slumped over the letter, head in hands
    for u in (0.0, 1.0):
        fr = F("newcard", u)

        def body(a_, u=u):
            sit_k(a_)
            spine(a_.arm, 24, 0, 0); head(a_.arm, -24, 0, 0)
            bpy.context.view_layer.update()
            hw = a_.head_world()
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, hw + left(a_.yaw) * sg * 0.1 + fwd(a_.yaw) * 0.02 + V(0, 0, -0.04), pole=(sg * 1.0, -1.0, -0.6), dir_world=V(0, 0, 1))
            fingers(a_.arm, 0.4)
        Y.pose(fr, K_HIPS, 180.0, body, seated=True, ground=FL)
        Y.face(fr, dismay=1.0)
    return rig


# ============================================================================= things that move
def motions(rig):
    P, SET, K = rig["props"], rig["set"], rig["kitchen"]
    card, tub, ice = P["card"], P["tub"], P["ice"]
    # ---- the card falls into the water
    tub["root"].location = TUB_AT
    wt = TUB_AT.z + tub["water_top"]
    a = F("drop", 0.0)
    key_obj(card, a, TUB_AT + V(-0.03, -0.02, 0.27), frame_quat(V(0.1, -0.3, 1), V(1, 0, 0)))
    key_obj(card, F("drop", 0.4), TUB_AT + V(-0.01, 0.0, 0.1), frame_quat(V(0.3, -0.2, 1), V(1, 0.2, 0)))
    key_obj(card, F("drop", 0.55), V(TUB_AT.x, TUB_AT.y, wt - 0.006), frame_quat(V(0.2, 0.1, 1), V(1, 0.3, 0)))
    key_obj(card, F("drop", 1.0), V(TUB_AT.x + 0.005, TUB_AT.y, wt - 0.03), frame_quat(V(0.1, 0.05, 1), V(1, 0.3, 0)))
    # splash droplets from the water as the card goes in
    r = random.Random(8)
    hit = F("drop", 0.55)
    for i, d in enumerate(P["drops"]):
        ang = r.uniform(0, 2 * math.pi); sp = r.uniform(0.25, 0.6); up = r.uniform(0.7, 1.4)
        p0 = V(TUB_AT.x, TUB_AT.y, wt + 0.003)
        key_obj(d, 1, PARK)
        key_obj(d, hit - 1, PARK)
        for k in range(0, 9):
            t = k / FPS
            p = p0 + V(math.cos(ang) * sp * t * 0.5, math.sin(ang) * sp * t * 0.5, up * t - 4.9 * t * t)
            key_obj(d, hit + k, p)
        key_obj(d, hit + 9, PARK)
        constant_at(d, {1, hit - 1, hit + 8})
    # ---- the ice block: in the freezer (ice, see), lifted out (end of see), in the hole (dig), at the bottom of the pit
    block = ice["root"]
    key_obj(block, 1, PARK)
    key_obj(block, F("ice", 0.0) - 1, PARK)
    key_obj(block, F("ice", 0.0), FREEZER_IN, Quaternion(), scale=1.0)
    key_obj(block, F("see", 0.75), FREEZER_IN, Quaternion())
    key_obj(block, F("see", 1.0), FREEZER_IN + V(-0.02, -0.03, 0.05), Euler((0.1, 0.05, 0.2)).to_quaternion())
    hole_b = V(HC.x + 0.05, HC.y - 0.02, -BY.HOLE_D)
    key_obj(block, F("dig", 0.0), hole_b, Euler((0.0, 0.0, 0.4)).to_quaternion())
    key_obj(block, F("dig", 1.0), hole_b, Euler((0.0, 0.0, 0.4)).to_quaternion(), scale=1.0)
    blk = rig["block_bottom"]
    key_obj(block, F("dig", 1.0) + 1, PARK)
    key_obj(block, F("reach", 0.0) - 1, PARK, scale=0.62)
    key_obj(block, F("reach", 0.0), blk, Euler((0.05, -0.08, 0.4)).to_quaternion(), scale=0.62)
    key_obj(block, F("expired", 1.0), blk, Euler((0.05, -0.08, 0.4)).to_quaternion(), scale=0.62)
    key_obj(block, F("expired", 1.0) + 1, PARK)
    constant_at(block, {1, F("ice", 0.0) - 1, F("dig", 0.0) - 1, F("dig", 1.0), F("dig", 1.0) + 1, F("reach", 0.0) - 1, F("expired", 1.0)})
    # the card inside the block while it is a block (it rides with it)
    inner = P["card_in_ice"]
    inner.parent = block
    inner.location = (0.0, 0.0, PR.ICE[2] * 0.48)
    inner.rotation_euler = (math.radians(8), math.radians(-5), math.radians(12))
    fr_node = P["M"]["ice"].node_tree.nodes["Frost"].outputs[0]
    for fr, v in ((1, 0.2), (F("ice", 0.0), 0.2), (F("ice", 1.0), 0.65), (F("see", 1.0), 0.7), (F("reach", 0.0), 0.95)):
        fr_node.default_value = v; fr_node.keyframe_insert("default_value", frame=fr)
    # ---- the freezer lid: open for ice and see, its lamp on
    hinge, lamp = K["freezer"]["hinge"], K["freezer"]["light"]
    lamp_m = K["freezer"]["lamp_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, ang, en in ((1, 0.0, 0.0), (F("ice", 0.0), 78.0, 6.0), (F("see", 1.0), 78.0, 6.0), (F("see", 1.0) + 1, 0.0, 0.0)):
        hinge.rotation_euler = (0, math.radians(ang), 0); hinge.keyframe_insert("rotation_euler", frame=fr)
        lamp.data.energy = en; lamp.data.keyframe_insert("energy", frame=fr)
        lamp_m.default_value = 6.0 if en else 0.0; lamp_m.keyframe_insert("default_value", frame=fr)
    G.constant(hinge); G.constant(lamp.data); G.constant(K["freezer"]["lamp_mat"].node_tree)
    # ---- the hole: open from the dig, filled as you shovel; the heap shrinks
    g = SET["ground"]
    hf = g["hole_floor"]
    for fr, z in ((1, -BY.HOLE_D), (F("dig", 0.6), -BY.HOLE_D), (F("dig", 0.85), -0.12), (F("dig", 1.0), -0.06)):
        hf.location.z = z; hf.keyframe_insert("location", frame=fr)
    heap = P["heap"]
    key_obj(heap, 1, HEAP, scale=1.0)
    key_obj(heap, F("dig", 0.3), HEAP, scale=1.0)
    key_obj(heap, F("dig", 1.0), HEAP, scale=0.6)
    # dirt that goes from the spade into the hole
    clod = P["clod"]
    key_obj(clod, 1, PARK)
    key_obj(clod, F("dig", 0.62) - 1, PARK)
    key_obj(clod, F("dig", 0.62), V(HC.x + 0.06, HC.y, 0.3), scale=1.0)
    key_obj(clod, F("dig", 0.85), V(HC.x + 0.04, HC.y, -0.1), scale=1.4)
    key_obj(clod, F("dig", 0.86), PARK)
    constant_at(clod, {1, F("dig", 0.62) - 1, F("dig", 0.85)})
    # ---- the pour: drum turns, the disc spreads and rises
    tr = P["truck"]
    piv = tr["drum_pivot"]
    for fr, ang in ((F("pour", 0.0), 0.0), (F("pour", 1.0), 5.0)):
        piv.rotation_euler = (ang, math.radians(-14), 0); piv.keyframe_insert("rotation_euler", frame=fr)
    fill = P["pour"]["fill"]
    for fr, s_, z in ((F("pour", 0.0), 0.18, -0.03), (F("pour", 0.55), 1.4, 0.06), (F("pour", 0.9), 2.3, BY.SLAB_T), (F("pour", 1.0), 2.3, BY.SLAB_T)):
        fill.scale = (s_, s_, 1.0); fill.keyframe_insert("scale", frame=fr)
        fill.location.z = z; fill.keyframe_insert("location", frame=fr)
    wet = P["M"]["wet_concrete"].node_tree.nodes["Wet"].outputs[0]
    for fr, v in ((1, 1.0), (F("shed", 0.0), 0.0)):
        wet.default_value = v; wet.keyframe_insert("default_value", frame=fr)
    G.constant(P["M"]["wet_concrete"].node_tree)
    # ---- the shed goes up, part by part (drops in from above with a bounce)
    sh = SET["shed"]["parts"]
    order = [("ShedBack", 0.04), ("ShedWest", 0.13), ("ShedEast", 0.22), ("ShedFront", 0.31), ("ShedGableF", 0.42),
             ("ShedGableB", 0.42), ("ShedRoofW", 0.52), ("ShedRoofE", 0.62), ("ShedDoorHinge", 0.7), ("WealthSign", 0.8)]
    parts = dict(sh); parts["WealthSign"] = P["sign"]
    for name, u0 in order:
        o = parts[name]
        home = o.location.copy()
        a = F("shed", u0)
        o.scale = (1, 1, 1)
        key_obj(o, 1, home + V(0, 0, 1.6), scale=(0.001, 0.001, 0.001))
        key_obj(o, a - 1, home + V(0, 0, 1.6), scale=(0.001, 0.001, 0.001))
        key_obj(o, a, home + V(0, 0, 1.2), scale=(1.0, 1.0, 1.0))
        key_obj(o, a + 3, home - V(0, 0, 0.03), scale=(1.03, 1.03, 0.94))
        key_obj(o, a + 5, home, scale=(1.0, 1.0, 1.0))
        constant_at(o, {1, a - 1})
    # ---- the shed door: shut (and padlocked) until the jackhammer; then open
    dh = SET["shed"]["door_hinge"]
    dh.rotation_mode = "XYZ"
    for fr, ang in ((1, 0.0), (F("breaking", 0.0), -105.0)):
        dh.rotation_euler = (0, 0, math.radians(ang)); dh.keyframe_insert("rotation_euler", frame=fr)
    G.constant(dh, "rotation_euler")
    lock = SET["shed"]["padlock"]
    key_obj(lock, F("breaking", 0.0), PARK)
    constant_at(lock, {F("hammer", 1.0)})
    # ---- breaking: the middle of the slab goes, ring by ring; chips fly; the pit floor sinks; rubble grows
    rings = SET["slab"]["rings"]
    for o, fr_off in zip(rings, (F("breaking", 0.3), F("days", 0.15), F("days", 0.35))):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=F("shed", 0.0))
        o.hide_render = True; o.keyframe_insert("hide_render", frame=fr_off)
        G.constant(o, "hide_render")
    pf = g["pit_floor"]
    for fr, z in ((1, PIT_FLOOR[0]), (F("days", 0.0), PIT_FLOOR[0]), (F("days", 1.0), PIT_FLOOR[1])):
        pf.location.z = z - (-0.04); pf.keyframe_insert("location", frame=fr)
    rb = P["rubble"]
    for fr, s_ in ((1, 0.001), (F("days", 0.0), 0.15), (F("days", 1.0), 1.0)):
        rb.scale = (s_, s_, s_); rb.keyframe_insert("scale", frame=fr)
    r = random.Random(21)
    a, b = F("breaking", 0.05), F("breaking", 1.0)
    for i, c in enumerate(P["chips"]):
        key_obj(c, 1, PARK)
        t0 = a + int((b - a - 8) * i / len(P["chips"]))
        ang = r.uniform(0, 2 * math.pi); sp = r.uniform(0.6, 1.6); up = r.uniform(1.2, 2.6)
        p0 = V(HC.x + 0.04, HC.y + 0.02, BY.SLAB_T + 0.01)
        key_obj(c, t0 - 1, PARK)
        rx, ry = r.uniform(-12, 12), r.uniform(-12, 12)
        for k in range(0, 10):
            t = k / FPS
            p = p0 + V(math.cos(ang) * sp * t, math.sin(ang) * sp * t, up * t - 4.9 * t * t)
            if p.z < BY.SLAB_T + 0.01 and k > 0:
                p.z = BY.SLAB_T + 0.01
            c.location = p; c.keyframe_insert("location", frame=t0 + k)
            c.rotation_euler = (rx * t, ry * t, 0); c.keyframe_insert("rotation_euler", frame=t0 + k)
        key_obj(c, t0 + 10, PARK)
        constant_at(c, {1, t0 - 1, t0 + 9})
    # ---- the jackhammer: parked except from "hammer" to "days"
    jh = P["jackhammer"]["root"]
    key_obj(jh, 1, PARK, Quaternion())
    key_obj(jh, F("hammer", 0.0) - 1, PARK, Quaternion())
    key_obj(jh, F("days", 1.0) + 1, PARK, Quaternion())
    constant_at(jh, {1, F("hammer", 0.0) - 1, F("days", 1.0)})


# ============================================================================= cameras
def cam_plan(rig):
    """name -> (lens or fn(u), fn(u) -> (loc, look[, focus]), fstop, shake)."""
    K = rig["kitchen"]
    n = tv_normal(K)
    hl = tv_point(K, -0.17, 0.03)                    # the headline on the TV
    tv_close = hl + n * 1.22
    ots = K_HIPS + V(0.32, -0.55, 0.78)               # behind your right shoulder at the island
    tv_c = tv_point(K, 0.0, 0.0)
    see_face = rig.get("see_face", V(4.6, -3.35, 1.7))
    ph_apr, eye_apr = rig.get("apr_phone", K_HIPS + V(0, 0.33, 0.36)), rig.get("apr_eye", K_HIPS + V(0, 0.1, 0.7))
    cp = rig.get("chair_phone", {})
    ph_s = cp.get(("sales", 0.62), (SEAT_Y + V(0.05, -0.36, 0.56), SEAT_Y + V(0, -0.1, 0.72)))[0]
    ph_l = cp.get(("loan", 0.55), (SEAT_Y + V(0.05, -0.36, 0.56), SEAT_Y + V(0, -0.1, 0.72)))[0]
    ec = rig.get("expired_card", {0.0: HC + V(0, -0.2, -0.2), 1.0: HC + V(0, -0.2, -0.2)})
    letter_at = rig["letter_at"]
    rc = rig.get("reach_card", HC + V(0, -0.2, 0.6))
    shed_c = V(HC.x, HC.y, 1.1)
    lock_p = rig["lock_home"]
    return {
        "news": (30, lambda u: (lerp(tv_close, ots, ease(u) ** 1.2), lerp(hl, lerp(tv_c, K_HIPS + V(-0.2, 0.9, 0.6), 0.3), ease(u))), None, 0.02),
        "fedup": (34, lambda u: (lerp(K_HIPS + V(-0.25, 1.45, 0.62), K_HIPS + V(-0.22, 1.35, 0.6), u), K_HIPS + V(0.0, 0.0, 0.55)), 2.8, 0.04),
        "apr": (34, lambda u: (lerp(eye_apr + V(0.12, -0.1, 0.06), eye_apr + V(0.08, 0.02, -0.02), ease(u)), ph_apr + V(0, 0, 0.0), ph_apr), 2.2, 0.03),
        "drop": (30, lambda u: (lerp(TUB_AT + V(0.24, -0.34, 0.36), TUB_AT + V(0.22, -0.31, 0.33), u), TUB_AT + V(0.0, 0.0, 0.09), TUB_AT + V(0, 0, 0.06)), 2.8, 0.03),
        "ice": (30, lambda u: (lerp(FREEZER_IN + V(-0.22, -0.3, 0.36), FREEZER_IN + V(-0.16, -0.22, 0.27), ease(u)), FREEZER_IN + V(0.0, 0.0, 0.04), FREEZER_IN + V(0, 0, 0.05)), 2.8, 0.02),
        "see": (22, lambda u: (lerp(FREEZER_IN + V(0.2, 0.18, 0.1), FREEZER_IN + V(0.19, 0.16, 0.08), u), see_face + V(0.0, 0.0, -0.05), see_face), 4.0, 0.03),
        "dig": (24, lambda u: (lerp(HC + V(0.95, -0.9, 0.95), HC + V(0.9, -0.85, 0.92), u), HC + V(-0.25, 0.12, 0.05), HC), None, 0.04),
        "pour": (22, lambda u: (lerp(V(0.5, 9.6, 1.75), V(0.6, 9.75, 1.72), u), lerp(V(2.7, 13.6, 1.0), V(2.8, 13.7, 1.05), u)), None, 0.04),
        "shed": (24, lambda u: (lerp(V(1.6, 8.5, 1.4), V(1.7, 8.75, 1.4), u), V(2.7, 12.8, 1.3)), None, 0.03),
        "lock": (40, lambda u: (lerp(lock_p + V(0.42, -0.62, 0.16), lock_p + V(0.36, -0.54, 0.12), ease(u)), lock_p + V(-0.04, 0.0, -0.02), lock_p), 2.6, 0.02),
        "sales": (36, lambda u: (lerp(ph_s + V(0.24, 0.26, 0.18), ph_s + V(0.21, 0.23, 0.16), ease(u)), ph_s + V(0, 0, 0.01), ph_s), 2.8, 0.03),
        "loan": (36, lambda u: (lerp(ph_l + V(0.25, 0.26, 0.18), ph_l + V(0.19, 0.19, 0.13), ease(u)), ph_l + V(0, 0, 0.01), ph_l), 2.8, 0.03),
        "hammer": (20, lambda u: (lerp(V(HC.x - 0.55, BY.SHED[1] - 2.55, 0.28), V(HC.x - 0.5, BY.SHED[1] - 2.45, 0.3), u), V(HC.x - 0.05, BY.SHED[1] - 1.1, 1.3)), None, 0.05),
        "breaking": (18, lambda u: (V(BY.SHED[2] - 0.22, BY.SHED[1] + 0.22, 0.4), HC + V(-0.25, 0.05, 0.62), HC + V(0, 0, 0.2)), None, 0.16),
        "days": (16, lambda u: (V(BY.SHED[2] - 0.14, BY.SHED[3] - 0.14, BY.SLAB_T + 1.95), HC + V(-0.05, -0.12, -0.45)), None, 0.0),
        "reach": (18, lambda u: (lerp(HC + V(0.5, -0.62, 1.4), HC + V(0.6, -0.75, 1.1), ease(u)), lerp(HC + V(-0.05, 0.05, -0.45), rc + V(0, 0, -0.12), ease((u - 0.35) / 0.5)), HC + V(0, 0, -0.3)), None, 0.04),
        "expired": (45, lambda u: (lerp(ec[0.0] + fwd(20.0) * 0.32 + V(0.0, 0.0, 0.03), ec[1.0] + fwd(20.0) * 0.27 + V(0, 0, 0.03), ease(u)),
                                   lerp(ec[0.0], ec[0.0] - fwd(20.0) * 0.3 + V(0, 0, 0.07), ease((u - 0.45) / 0.3)),
                                   lerp(ec[0.0], ec[0.0] - fwd(20.0) * 0.36 + V(0, 0, 0.12), ease((u - 0.45) / 0.3))), 2.0, 0.02),
        "newcard": (30, lambda u: (lerp(letter_at + V(0.05, 0.62, 0.5), letter_at + V(0.04, 0.55, 0.52), u), lerp(letter_at + V(0, -0.05, 0.0), letter_at + V(0, -0.25, 0.18), ease(u)),
                                   lerp(letter_at, letter_at + V(0, -0.35, 0.3), ease((u - 0.5) / 0.4))), 2.6, 0.02),
        "because": (30, lambda u: (lerp(ots, tv_close, ease(u) ** 0.85), lerp(lerp(tv_c, K_HIPS + V(-0.2, 0.9, 0.6), 0.3), hl, ease(u))), None, 0.02),
    }


def _look(loc, tgt):
    return (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()


def cameras(rig):
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    for name, t0, t1, v in SHOTS:
        lens, fn, fstop, shake = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.01; cd.clip_end = 2000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        foc = bpy.data.objects.new("Foc_" + name, None); coll.objects.link(foc)
        r = random.Random(sum(map(ord, name)))
        phs = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            res = fn(u)
            loc, g = Vector(res[0]), Vector(res[1])
            fp = Vector(res[2]) if len(res) > 2 else g
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + phs[0]) + 0.5 * math.sin(t * 9.3 + phs[1]),
                          math.sin(t * 1.7 + phs[2]) + 0.5 * math.sin(t * 8.1 + phs[3]),
                          math.sin(t * 2.6 + phs[4]) + 0.5 * math.sin(t * 10.2 + phs[5]))) * 0.012 * shake
            cam.location = loc + jit; cam.keyframe_insert("location", frame=fr)
            cam.rotation_euler = _look(cam.location, g); cam.keyframe_insert("rotation_euler", frame=fr)
            foc.location = fp; foc.keyframe_insert("location", frame=fr)
            cd.lens = lens(u) if callable(lens) else lens
            cd.keyframe_insert("lens", frame=fr)
        if fstop:
            cd.dof.use_dof = True; cd.dof.focus_object = foc; cd.dof.aperture_fstop = fstop
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam
        rig.setdefault("cams", {})[name] = cam
    return rig
