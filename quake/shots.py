"""What happens in each shot, the house's whole journey, and a camera per shot.

World: hill.py. The house frame: house.py (front towards -Y). Inside the house everything is worked out in
"rest" coordinates (the house standing on its foundation, at HL.HOUSE_C) and follows the house as it moves:
the armature and the mug hang from "Ride", which is keyed to the house's motion; inside cameras ride too."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import geo as G
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, arms_hang, legs_stand
import hill as HL
import house as HS
import props as PR
from timeline import FPS, SHOTS, SHOT, END, f

C = HL.HOUSE_C
STEM_TOP = C.z + HS.FB
NFR = f(END) - 1


# ============================================================================= timing / maths
def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return a + int(round((b - a) * u))


def U(name, fr):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
    return (fr - a) / max(1, b - a)


def shot_at(fr):
    for n, t0, t1, v in SHOTS:
        if f(t0) <= fr < f(t1):
            return n
    return SHOTS[-1][0]


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


def L(*a):
    """House-frame point -> rest world point."""
    return C + V(*a)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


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
    for fc in G.fcurves(o):
        for k in fc.keyframe_points:
            if int(round(k.co[0])) in frames:
                k.interpolation = "CONSTANT"


def wob(t, seed, f1=1.7, f2=4.3):
    r = random.Random(seed)
    p1, p2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
    return math.sin(t * f1 * 6.283 + p1) * 0.7 + math.sin(t * f2 * 6.283 + p2) * 0.3


PARK = V(0, 0, -80)


# ============================================================================= the house's journey
# distance the house has travelled down its path (towards -Y) at the start / end of each moving shot
TRAVEL = {"still": (0.0, 0.0, 0.25), "except": (0.25, 6.5), "roll": (8.0, 30.0), "inside": (32.0, 48.0),
          "crash": (70.5, 77.1, 78.0)}
IMPACT_U = 0.38


def ground_at(y):
    """Ground under the unit rows (x = +-3.6) along the house's path."""
    if C.y - HS.D2 <= y <= C.y + HS.D2:
        return STEM_TOP                    # the side stem walls
    if y >= 0.0:
        return HL.CURB                     # front yard and sidewalk
    if y >= HL.Y_BOT:
        return HL.zg(y)
    if y >= HL.Y_BOTS:
        return HL.Z_BOT
    return HL.Z_BOT + HL.CURB


def on_ground(yc):
    """The house resting on its balls with its root at y = yc: root z and pitch (radians, + raises the back)."""
    rows = PR.UNIT_Y
    phi = 0.0
    for _ in range(4):
        ys = [yc + yl * math.cos(phi) - PR.UNDER * math.sin(phi) for yl in rows]
        gs = [ground_at(y) for y in ys]
        phi = math.atan2(gs[-1] - gs[0], ys[-1] - ys[0])
    z = max(g - (yl * math.sin(phi) + PR.UNDER * math.cos(phi)) for g, yl in zip(gs, rows))
    return z, phi


def travel(fr):
    """Distance travelled at frame fr (None while the house is still on its foundation)."""
    for name, d in TRAVEL.items():
        a, b = F(name, 0.0), F(name, 1.0)
        if a <= fr <= b:
            u = U(name, fr)
            if name == "still":
                return d[0] + (d[2] - d[0]) * ease((u - 0.55) / 0.45) ** 2
            if name == "except":
                return d[0] + (d[1] - d[0]) * u ** 1.8
            if name == "roll":
                return d[0] + (d[1] - d[0]) * (0.55 * u + 0.45 * u * u)
            if name == "inside":
                return d[0] + (d[1] - d[0]) * u
            if name == "crash":
                if u <= IMPACT_U:
                    return d[0] + (d[1] - d[0]) * u / IMPACT_U
                return d[1] + (d[2] - d[1]) * (1 - (1 - min(1.0, (u - IMPACT_U) / 0.14)) ** 2)
    if fr > F("crash", 1.0):
        return TRAVEL["crash"][2]
    if fr > F("still", 1.0):
        for name in ("except", "roll", "inside", "crash"):
            if fr < F(name, 0.0):
                prev = list(TRAVEL)[list(TRAVEL).index(name) - 1]
                return TRAVEL[prev][-1]
    return None


def house_track():
    """Per frame: the house root's location and rotation (Euler XYZ), and the springs' length."""
    trk = {}
    r = random.Random(3)
    lift_at = {n: None for n, *_ in SHOTS}
    z_s, z_b = C.z + PR.LIFT_SPRINGS, C.z + PR.LIFT_BALLS
    zs_prev, ph_prev = None, None
    for fr in range(1, NFR + 2):
        n = shot_at(fr)
        t = fr / FPS
        loc, rot, slen = C.copy(), Euler((0, 0, 0)), PR.LS
        names = [x for x, *_ in SHOTS]
        idx = names.index(n)
        if idx < names.index("springs"):
            slen = 0.02
            if n == "ground":                  # it shudders with the ground
                loc += V(wob(t, 1, 7.0, 13.0), wob(t, 2, 6.0, 11.0), 0.5 * wob(t, 3, 9.0, 15.0)) * 0.012
        elif n == "springs":
            u = U("springs", fr)
            if u < 0.14:
                z = C.z
            else:
                tt = (u - 0.14) * (SHOT["springs"][1] - SHOT["springs"][0])
                z = z_s + (C.z - z_s) * math.exp(-tt * 3.2) * math.cos(tt * 2 * math.pi * 1.5)
                z = max(C.z, z)
            loc.z = z
            slen = max(0.02, z + PR.TOP_Z - STEM_TOP - PR.PLATE)
        elif n in ("truck", "shocks"):
            if n == "truck":
                t0 = SHOT["truck"][0] + 0.36 * (SHOT["truck"][1] - SHOT["truck"][0])
                tt = max(0.0, (fr - 1) / FPS - t0)
                amp = 0.28 * math.exp(-tt / 1.3) * math.sin(tt * 2 * math.pi * 1.6) if tt > 0 else 0.0
                loc.z = z_s + amp
                rot = Euler((0.012 * amp / 0.28 * math.sin(tt * 7.0), 0.02 * amp / 0.28 * math.cos(tt * 5.0), 0))
            else:
                tt = (fr - f(SHOT["shocks"][0])) / FPS
                loc.z = z_s + 0.03 * math.exp(-tt * 4) * math.sin(tt * 12)
            slen = loc.z + PR.TOP_Z - STEM_TOP - PR.PLATE
        else:
            d = travel(fr)
            if d is None or d <= 0.0:
                loc.z = z_b
            else:
                yc = C.y - d
                z, phi = on_ground(yc)
                if fr > F("crash", IMPACT_U):  # the impact: a jolt, the back kicks up and settles
                    k = (fr - F("crash", IMPACT_U)) / FPS
                    phi += math.radians(4.0) * math.exp(-k * 5) * math.sin(k * 14)
                    z += 0.12 * math.exp(-k * 5) * abs(math.sin(k * 14))
                if zs_prev is not None and abs(fr - zs_prev[0]) == 1 and n not in ("crash",) and fr != F(n, 0.0):
                    # a little inertia over the bumps (the drop off the stem walls, the curb, the crest)
                    z = zs_prev[1] + (z - zs_prev[1]) * 0.55
                    phi = ph_prev + (phi - ph_prev) * 0.5
                loc = V(C.x, yc, z)
                rot = Euler((phi, 0, 0))
                zs_prev, ph_prev = (fr, z), phi
        trk[fr] = (loc, rot, slen, travel(fr) or 0.0)
    return trk


def house_matrix(trk, fr):
    fr = max(1, min(NFR + 1, fr))
    loc, rot, _, _ = trk[fr]
    return Matrix.Translation(loc) @ rot.to_matrix().to_4x4()


def house_delta(trk, fr):
    return house_matrix(trk, fr) @ Matrix.Translation(C).inverted()


# ============================================================================= actor
class Actor(anim.Character):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0, drop=0.0, ground=0.0):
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

    def kneel(self, knee_z, spread=0.16):
        """Down on the right knee: right shin on the ground, left foot planted ahead."""
        gz = self.ground
        pl = Vector((self.hips_w.x, self.hips_w.y, gz + 0.085)) + fwd(self.yaw) * 0.42 + left(self.yaw) * spread
        self.foot("Left", pl, (0, -1, -0.3), pole=(0.15, -1.0, 0.4))
        pr = Vector((self.hips_w.x, self.hips_w.y, gz + 0.06)) - fwd(self.yaw) * 0.45 - left(self.yaw) * spread
        self.foot("Right", pr, (0, -0.2, -1.0), pole=(-0.1, -1.0, -0.2))

    def head_world(self):
        bpy.context.view_layer.update()
        m = self.arm.matrix_world @ self.arm.pose.bones["mixamorig:Head"].matrix
        return m.translation.copy()


# ============================================================================= where things are (rest world)
FLOOR = C.z + HS.FLH
SOFA_HIPS = L(-1.95, -4.42, HS.FLH + 0.5)          # sitting on the sofa, facing +Y (the TV)
DRILL_AT = L(-HS.W2 + HS.T + 0.01, -2.56, HS.FLH + 1.4)   # the anchor going into the wall by the shelf
SPRINGS_STAND = V(1.0, 0.7, HL.CURB)
TRUCK_STAND = V(2.0, 0.65, HL.CURB)
KNEEL_AT = V(4.38, C.y - 5.0 + 0.45, HL.CURB)      # by the front right unit's shock absorber
ENG_STAND = V(0.9, 1.35, HL.CURB)


# ============================================================================= performance
def perform(rig):
    Y = rig["you"]
    P = rig["props"]
    mug, drill, hat, sheet, wr = P["mug"], P["drill"], P["hat"], P["sheet"], P["wrench"]

    def sit(a_):
        a_.seated_legs(FLOOR, 0.44, 0.15)

    # ---------------------------------------------------------------- on the sofa (quake, tv; then next .. crash with the mug)
    sofa_keys = [("quake", 0.0, "watch"), ("quake", 1.0, "watch"), ("tv", 0.0, "watch"), ("tv", 0.3, "jump"), ("tv", 1.0, "dismay"),
                 ("next", 0.0, "mug"), ("next", 1.0, "mug"), ("still", 0.0, "mug"), ("still", 0.3, "sip"), ("still", 0.6, "sip"),
                 ("still", 1.0, "mug"), ("except", 0.0, "mug"), ("inside", 0.0, "sip"), ("inside", 1.0, "sip"),
                 ("crash", 1.0, "mug")]
    for shot, u, kind in sofa_keys:
        fr = F(shot, u)
        st = {}

        def body(a_, kind=kind, st=st):
            sit(a_)
            if kind in ("watch", "jump", "dismay"):
                spine(a_.arm, 8 if kind == "watch" else (24 if kind == "jump" else 14), 0, 0)
                head(a_.arm, 2 if kind != "dismay" else -10, 0, 0)
                if kind == "dismay":
                    hw = a_.head_world()
                    for side, sg in (("Left", 1), ("Right", -1)):
                        a_.hand(side, hw + left(a_.yaw) * sg * 0.11 + fwd(a_.yaw) * 0.03 + V(0, 0, 0.02), pole=(sg * 1.0, -1.0, -0.6), dir_world=V(0, 0, 1))
                else:
                    for side, sg in (("Left", 1), ("Right", -1)):
                        a_.hand(side, a_.W(0.28, sg * 0.2, 0.06 if kind == "watch" else 0.25), pole=(sg * 1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.3))
                fingers(a_.arm, 0.5)
            else:
                spine(a_.arm, 4, 0, 0)
                sip = kind == "sip"
                head(a_.arm, 6 if sip else 0, 0, 0)
                if sip:
                    hw = a_.head_world()
                    m = hw + fwd(a_.yaw) * 0.12 + V(0, 0, -0.1) - left(a_.yaw) * 0.04
                else:
                    m = a_.W(0.3, -0.14, 0.22)
                st["m"] = m
                a_.hand("Right", m + V(0, 0, -0.03) - left(a_.yaw) * 0.055, pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.4))
                a_.hand("Left", a_.W(0.12, 0.3, 0.02), pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.5))
                fingers(a_.arm, 0.75)
        Y.pose(fr, SOFA_HIPS, 180.0, body, seated=True, ground=FLOOR)
        Y.face(fr, **{"watch": {"calm": 1.0}, "jump": {"shock": 1.0}, "dismay": {"dismay": 1.0}, "mug": {"smug": 0.8},
                      "sip": {"smug": 1.0}}[kind])
        if "m" in st:
            key_obj(mug, fr, st["m"], frame_quat(V(0, 0, 1) - fwd(180.0) * (0.5 if kind == "sip" else 0.0), V(1, 0, 0)))
    key_obj(mug, 1, PARK, Quaternion())
    key_obj(mug, F("next", 0.0) - 1, PARK, Quaternion())
    constant_at(mug, {1, F("next", 0.0) - 1})

    # ---------------------------------------------------------------- bolt: drilling the anchor in beside the bookshelf
    stand = L(-3.02, -3.08, HS.FLH)
    d = (DRILL_AT - stand); d.z = 0
    yaw_b = math.degrees(math.atan2(d.x, -d.y))
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        fr = F("bolt", u)
        push = 0.03 * math.sin(u * math.pi * 4)
        tip = DRILL_AT + V(0.04 - 0.03 * u + push * 0.3, 0, 0)
        q = frame_quat(V(0, 0, 1), V(-1, 0, 0))        # bit (local +Y) into the wall (-X), grip down
        grip = tip - (q.to_matrix() @ V(0, 0.27, 0.12))
        key_obj(drill, fr, grip, q)

        def body(a_, grip=grip, tip=tip):
            legs_stand(a_.arm, 0.08, knee=6); a_.plant(0.15, 0.08)
            spine(a_.arm, 10, -8, 0); head(a_.arm, -4, -10, 0)
            a_.hand("Right", grip + V(0, 0, 0.03) + V(0.03, 0, 0), pole=(-1.0, -0.3, -1.0), dir_world=V(-1, 0, 0.15))
            a_.hand("Left", L(-3.0, -2.47, HS.FLH + 1.2), pole=(1.0, 0.2, -1.0), dir_world=V(-0.3, 1, 0.2))
            fingers(a_.arm, 0.85)
        Y.pose(fr, stand, yaw_b, body)
        Y.face(fr, effort=1.0)
    for o, keep in ((drill, "bolt"),):
        key_obj(o, 1, PARK, Quaternion())
        key_obj(o, F(keep, 0.0) - 1, PARK, Quaternion())
        key_obj(o, F(keep, 1.0) + 1, PARK, Quaternion())
        constant_at(o, {1, F(keep, 0.0) - 1, F(keep, 1.0)})

    # ---------------------------------------------------------------- springs: presenting the house, smug
    for u, k in ((0.0, 0), (0.3, 1), (1.0, 1)):
        fr = F("springs", u)

        def body(a_, k=k):
            legs_stand(a_.arm, 0.08); a_.plant(0.14, 0.04, 0.1)
            spine(a_.arm, -3, 14, 0); head(a_.arm, 4, -14 if k else 0, 0)
            a_.hand("Right", a_.W(0.05, -0.62, 0.42) - fwd(a_.yaw) * 0.22, pole=(-1.0, 0.4, -0.5), dir_world=-left(a_.yaw) - fwd(a_.yaw) + V(0, 0, 0.5))
            a_.hand("Left", a_.W(0.02, 0.2, 0.06), pole=(1.0, 1.0, 0.0), dir_world=V(0, 0, -1) - fwd(a_.yaw) * 0.5)
            fingers(a_.arm, 0.2)
        Y.pose(fr, SPRINGS_STAND, -28.0, body)
        Y.face(fr, smug=1.0 if k else 0.5)

    # ---------------------------------------------------------------- truck: watching it bounce, worried
    for u in (0.0, 0.4, 0.6, 1.0):
        fr = F("truck", u)

        def body(a_, u=u):
            legs_stand(a_.arm, 0.08); a_.plant(0.14, 0.04)
            spine(a_.arm, -2, 0, 0); head(a_.arm, 18, 0, 0)
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, a_.W(0.08, sg * 0.24, -0.02), pole=(sg * 1.0, 0.2, -1.0), dir_world=V(0, 0, -1))
            fingers(a_.arm, 0.5)
        Y.pose(fr, TRUCK_STAND, 175.0, body)
        Y.face(fr, worried=1.0 if u >= 0.4 else 0.3)

    # ---------------------------------------------------------------- shocks: down on a knee, wrench on the shock's bottom nut
    shock_low = L(HS.W2 - 0.2, -5.0 + 0.5, 0.0) + V(0, 0, PR.TOP_Z - PR.LS + 0.12 + PR.LIFT_SPRINGS)
    for u in (0.0, 0.35, 0.7, 1.0):
        fr = F("shocks", u)
        ang = (-30 + 60 * ((u * 2.5) % 1.0))
        wpos = shock_low + V(0.32, 0.0, 0.0)
        q = frame_quat(V(-1, 0, 0.15), V(0, math.cos(math.radians(ang)), math.sin(math.radians(ang))))
        key_obj(wr, fr, wpos, Quaternion((0, 1, 0), math.radians(-90)) @ Quaternion((1, 0, 0), math.radians(ang)))

        def body(a_, wpos=wpos):
            a_.kneel(0.0)
            spine(a_.arm, 18, 0, 0); head(a_.arm, -6, 0, 0)
            a_.hand("Right", wpos + V(0.18, 0.0, 0.0), pole=(-1.0, -0.3, -1.0), dir_world=V(-1, 0, 0.3))
            a_.hand("Left", shock_low + V(0.1, -0.2, 0.25), pole=(1.0, 0.0, -1.0), dir_world=V(-1, 0, 0.2))
            fingers(a_.arm, 0.9)
        Y.pose(fr, KNEEL_AT, -90.0, body, drop=0.42)
        Y.face(fr, effort=1.0)
    for o, keep in ((wr, "shocks"),):
        key_obj(o, 1, PARK, Quaternion())
        key_obj(o, F(keep, 0.0) - 1, PARK, Quaternion())
        key_obj(o, F(keep, 1.0) + 1, PARK, Quaternion())
        constant_at(o, {1, F(keep, 0.0) - 1, F(keep, 1.0)})

    # ---------------------------------------------------------------- engineer: hard hat on, the blueprint held up to us
    for u in (0.0, 0.25, 1.0):
        fr = F("engineer", u)
        st = {}

        def body(a_, u=u, st=st):
            legs_stand(a_.arm, 0.09); a_.plant(0.15, 0.03, 0.1)
            spine(a_.arm, -4, 0, 0); head(a_.arm, 2, 0, 0)
            c = a_.W(0.38, 0.0, -0.05 + 0.04 * ease(u / 0.25))
            st["c"] = c
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, c + left(a_.yaw) * sg * 0.33 - fwd(a_.yaw) * 0.03 + V(0, 0, -0.05), pole=(sg * 1.0, -0.2, -1.0), dir_world=V(0, 0, 1))
            fingers(a_.arm, 0.55)
        Y.pose(fr, ENG_STAND, 0.0, body)
        Y.face(fr, smug=1.0)
        key_obj(sheet, fr, st["c"] + fwd(0.0) * 0.02, Quaternion())
    for o, keep in ((sheet, "engineer"),):
        key_obj(o, 1, PARK, Quaternion())
        key_obj(o, F(keep, 0.0) - 1, PARK, Quaternion())
        key_obj(o, F(keep, 1.0) + 1, PARK, Quaternion())
        constant_at(o, {1, F(keep, 0.0) - 1, F(keep, 1.0)})
    # the hard hat sits on the head bone during "engineer" (parented in scene.build)

    # ---------------------------------------------------------------- the inserts (shelves, fridge, plant), ground: you are at the shelf
    for shot in ("shelves", "fridge", "plant", "ground"):
        fr = F(shot, 0.0)

        def body(a_):
            legs_stand(a_.arm, 0.08); a_.plant(0.14, 0.04)
            arms_hang(a_.arm)
        Y.pose(fr, stand, yaw_b, body)
    # no sliding between shots: the last key of each shot holds until the next shot's first
    last = {}
    for fr in sorted(set(Y.keys)):
        last[shot_at(fr)] = fr
    hold = set(last.values())
    constant_at(Y.arm, hold)
    return rig


# ============================================================================= things that move
def motions(rig):
    sc = bpy.context.scene
    H, Hn, P = rig["house"], rig["next"], rig["props"]
    trk = house_track()
    rig["trk"] = trk
    root = H["root"]
    root.rotation_mode = "XYZ"
    U_ = P["units"]
    ride = rig.get("ride")
    names = [n for n, *_ in SHOTS]
    for fr in range(1, NFR + 2):
        loc, rot, slen, dist = trk[fr]
        root.location = loc; root.rotation_euler = rot
        root.keyframe_insert("location", frame=fr); root.keyframe_insert("rotation_euler", frame=fr)
        sc_ = max(0.02, slen / PR.LS)
        bz = PR.TOP_Z - slen
        for i in range(len(PR.UNIT_XY)):
            x, y = PR.UNIT_XY[i]
            U_["springs"][i].scale = (1, 1, sc_); U_["springs"][i].keyframe_insert("scale", frame=fr)
            for o, dz in ((U_["bottoms"][i], 0.0), (U_["shock_rods"][i], 0.0), (U_["dishes"][i], 0.0),
                          (U_["balls"][i], -PR.PLATE - 0.05 - PR.BALL_R)):
                o.location.z = bz + dz; o.keyframe_insert("location", frame=fr)
            b = U_["balls"][i]
            b.rotation_euler = (dist / PR.BALL_R, 0, 0); b.keyframe_insert("rotation_euler", frame=fr)
        if ride is not None:
            names_in = ("next", "still", "except", "roll", "inside", "crash", "just")
            n = shot_at(fr)
            m = house_delta(trk, fr) if n in names_in else Matrix.Identity(4)
            ride.matrix_world = m
            ride.keyframe_insert("location", frame=fr); ride.keyframe_insert("rotation_euler", frame=fr)
    # ---- the TV: rocks in "quake", tips over and lands face down in "tv"
    tvr = H["inside"]["tv"]["root"]
    tvr.rotation_mode = "XYZ"
    home = tvr.location.copy()
    a, b = F("quake", 0.0), F("quake", 1.0)
    for fr in range(1, b + 1):
        t = fr / FPS
        k = min(1.0, max(0.0, (fr - a) / 6.0))
        tvr.location = home; tvr.rotation_euler = (math.radians(3.5 * k * wob(t, 11, 2.6, 5.1) + 1.2 * k), 0, math.radians(1.0 * k * wob(t, 12, 3.0, 6.0)))
        tvr.keyframe_insert("location", frame=fr); tvr.keyframe_insert("rotation_euler", frame=fr)
    fall = [(0.0, 0.0, home), (0.06, -3.0, home), (0.2, 25.0, home), (0.3, 70.0, home + V(0, -0.14, -0.08)),
            (0.36, 93.0, V(home.x, HS.TV_STAND[1] - 0.05, HS.FLH - 0.06)), (0.42, 89.0, V(home.x, HS.TV_STAND[1] - 0.05, HS.FLH - 0.1)),
            (0.48, 90.0, V(home.x, HS.TV_STAND[1] - 0.05, HS.FLH - 0.09)), (1.0, 90.0, V(home.x, HS.TV_STAND[1] - 0.05, HS.FLH - 0.09))]
    for u, ang, p in fall:
        fr = F("tv", u)
        tvr.location = p; tvr.rotation_euler = (math.radians(ang), 0, 0)
        tvr.keyframe_insert("location", frame=fr); tvr.keyframe_insert("rotation_euler", frame=fr)
    # ---- the neighbours' TV rocks in "just" (the loop: it starts as yours does)
    ntv = Hn["inside"]["tv"]["root"]
    ntv.rotation_mode = "XYZ"
    nh = ntv.location.copy()
    a, b = F("just", 0.0), F("just", 1.0)
    for fr in range(a - 1, b + 2):
        t = fr / FPS
        k = 0.0 if fr < a else 1.0
        ntv.location = nh; ntv.rotation_euler = (math.radians(3.5 * k * wob(t, 11, 2.6, 5.1) + 1.2 * k), 0, math.radians(1.0 * k * wob(t, 12, 3.0, 6.0)))
        ntv.keyframe_insert("location", frame=fr); ntv.keyframe_insert("rotation_euler", frame=fr)
    # ---- frames and lamps swing in the shaking shots (yours in quake/tv; theirs in just)
    for HH, shots_ in ((H, ("quake", "tv")), (Hn, ("just",))):
        ins = HH["inside"]
        swing = ins["frames"] + [ins["clock"], ins["lamp_pivot"]]
        for j, o in enumerate(swing):
            o.rotation_mode = "XYZ"
            base = o.rotation_euler.copy()
            a, b = F(shots_[0], 0.0), F(shots_[-1], 1.0)
            for fr in list(range(a - 1, b + 12)) + [1]:
                t = fr / FPS
                k = 1.0 if a <= fr <= b else (math.exp(-(fr - b) / 6.0) if fr > b else 0.0)
                amp = 7.0 if o is ins["lamp_pivot"] else 2.5
                o.rotation_euler = (base.x + math.radians(amp * k * wob(t, 30 + j, 1.9, 4.4)),
                                    base.y + math.radians(amp * k * wob(t, 40 + j, 2.1, 5.0)), base.z)
                o.keyframe_insert("rotation_euler", frame=fr)
    # the lamp sways a touch in "next" (the even tinier quake), held still by its guy wires afterwards
    lp = H["inside"]["lamp_pivot"]
    a, b = F("next", 0.0), F("next", 1.0)
    for fr in range(a, b + 1, 2):
        t = fr / FPS
        lp.rotation_euler = (math.radians(1.2 * wob(t, 61, 1.2, 2.5)), math.radians(1.0 * wob(t, 62, 1.0, 2.2)), 0)
        lp.keyframe_insert("rotation_euler", frame=fr)
    lp.rotation_euler = (0, 0, 0); lp.keyframe_insert("rotation_euler", frame=b + 1)
    # ---- the truck drives past along the top street (right to left), wheels turning
    T = P["truck"]
    tr = T["root"]
    a, b = F("truck", 0.0), F("truck", 1.0)
    x0, x1 = 26.0, -30.0
    for fr in (a - 1, a, b, b + 1):
        u = (fr - a) / max(1, b - a)
        x = x0 + (x1 - x0) * u
        p = V(x, -2.6, 0.0) if a <= fr <= b else PARK
        tr.location = p; tr.rotation_euler = (0, 0, math.radians(180.0))
        tr.keyframe_insert("location", frame=fr); tr.keyframe_insert("rotation_euler", frame=fr)
        for w in T["wheels"]:
            w.rotation_euler = (0, (x0 - x) / 0.5, 0); w.keyframe_insert("rotation_euler", frame=fr)
    for o in [tr] + T["wheels"]:
        for fc in G.fcurves(o):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
        constant_at(o, {a - 1, b})
    tr.location = PARK; tr.keyframe_insert("location", frame=1)
    constant_at(tr, {1})
    # ---- the crash: their bay shoved in, debris and dust
    hit = F("crash", IMPACT_U)
    bay_parts = [o for o in Hn["parts"] if o.name.startswith("NextBay")]
    for o in bay_parts:
        base = o.location.copy()
        o.rotation_mode = "XYZ"
        for fr, dl, rx in ((1, 0.0, 0.0), (hit, 0.0, 0.0), (hit + 3, 0.75, -0.08), (hit + 8, 0.95, -0.1)):
            o.location = base + V(0, dl, 0); o.rotation_euler = (rx, 0, 0)
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr)
    r = random.Random(9)
    face_y = HL.NEXT_C.y + HS.D2
    z0 = HL.NEXT_C.z
    for i, o in enumerate(P["crash"]["pieces"]):
        p0 = V(r.uniform(-4.4, 4.4), face_y + r.uniform(-0.2, 0.8), z0 + r.uniform(0.8, 4.2))
        vel = V(r.uniform(-8.0, 8.0), r.uniform(1.5, 6.0), r.uniform(2.0, 6.5))
        spin = V(r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(-12, 12))
        t_hit = hit + r.randint(0, 3)
        key_obj(o, 1, PARK)
        key_obj(o, t_hit - 1, PARK)
        settled = None
        for k in range(0, NFR + 2 - t_hit):
            t = k / FPS
            p = p0 + vel * t + V(0, 0, -4.9 * t * t)
            g = ground_at(p.y) if p.y < 0 else HL.CURB
            if p.z < g + 0.04:
                p.z = g + 0.04
                if settled is None:
                    settled = k
            if settled is not None and k > settled + 1:
                break
            tt = t if settled is None else settled / FPS
            o.location = p if settled is None else o.location
            o.rotation_euler = (spin.x * tt, spin.y * tt, spin.z * tt)
            o.keyframe_insert("location", frame=t_hit + k); o.keyframe_insert("rotation_euler", frame=t_hit + k)
        constant_at(o, {1, t_hit - 1})
    dust_fade = P["M"]["dust"].node_tree.nodes["Fade"].outputs[0]
    for i, o in enumerate(P["crash"]["puffs"]):
        c = V(r.uniform(-5.0, 5.0), face_y + r.uniform(-0.5, 1.8), z0 + r.uniform(0.3, 4.0))
        drift = V(r.uniform(-2.5, 2.5), r.uniform(0.5, 2.0), r.uniform(0.3, 1.2))
        key_obj(o, 1, PARK, scale=0.1)
        key_obj(o, hit - 1, PARK, scale=0.1)
        for k, s_ in ((0, 0.8), (4, 2.3), (10, 3.4), (24, 4.4), (60, 5.2)):
            key_obj(o, hit + k, c + drift * (k / FPS), scale=(s_ * r.uniform(0.8, 1.2),) * 3)
        constant_at(o, {1, hit - 1})
    for fr, v in ((1, 1.0), (hit, 1.0), (hit + 20, 0.75), (hit + 60, 0.45)):
        dust_fade.default_value = v; dust_fade.keyframe_insert("default_value", frame=fr)


# ============================================================================= cameras
def cam_plan(rig):
    """name -> (lens, fn(u) -> (loc, look[, focus]), fstop, shake, space). space: "world", "house", "next"."""
    TV_C = V(-1.8, HS.TV_AT.y + 0.1, HS.TV_AT.z + 0.12 + HS.TV_H / 2)      # house frame
    sofa_face = V(-1.95, -4.42, HS.FLH + 1.18)
    wall_tv = HS.WALL_TV_C
    eng = ENG_STAND
    hill_up = lambda y: V(2.2, y, HL.zg(y) + 1.6)
    return {
        "quake": (24, lambda u: (lerp(V(-1.76, -3.35, 1.7), V(-1.77, -3.1, 1.68), u), TV_C + V(0, 0, -0.04)), None, 0.55, "house"),
        "tv": (24, lambda u: (lerp(V(-0.85, -2.7, 1.25), V(-0.9, -2.6, 1.2), u), lerp(TV_C + V(0, 0, -0.2), V(-1.8, -0.95, HS.FLH + 0.25), ease((u - 0.15) / 0.3))), None, 0.25, "house"),
        "bolt": (26, lambda u: (lerp(V(-2.3, -1.85, 1.98), V(-2.36, -1.95, 1.95), u), V(-3.2, -2.85, 1.85)), 2.8, 0.06, "house"),
        "shelves": (28, lambda u: (lerp(V(-1.95, -0.95, 2.2), V(-2.1, -1.05, 2.12), ease(u)), V(-3.1, -1.75, 1.95)), 3.2, 0.04, "house"),
        "fridge": (28, lambda u: (lerp(V(1.15, -2.7, 1.8), V(1.35, -2.5, 1.76), ease(u)), V(3.1, -0.7, 1.5)), 3.2, 0.04, "house"),
        "plant": (32, lambda u: (lerp(V(0.55, -3.45, 1.4), V(0.4, -3.65, 1.3), ease(u)), V(-0.42, -4.72, HS.FLH + 0.42)), 3.0, 0.04, "house"),
        "ground": (48, lambda u: (lerp(V(-3.4, -67.5, HL.Z_BOT + 1.6), V(-3.3, -66.5, HL.Z_BOT + 1.65), ease(u)), V(0.0, 6.0, 3.4)), None, 0.35, "world"),
        "springs": (20, lambda u: (lerp(V(-3.8, -5.9, 0.55), V(-3.6, -5.6, 0.58), u), V(0.4, 6.0, 2.3)), None, 0.05, "world"),
        "truck": (20, lambda u: (lerp(V(-4.2, -6.3, 0.85), V(-4.0, -6.1, 0.88), u), V(0.6, 6.5, 2.7)), None, 0.08, "world"),
        "shocks": (26, lambda u: (lerp(V(6.0, 2.5, 0.62), V(5.85, 2.65, 0.62), u), KNEEL_AT + V(-0.75, 0.2, 0.75)), 3.0, 0.03, "world"),
        "bearings": (22, lambda u: (lerp(V(-5.3, 1.6, 0.85), V(-5.2, 2.6, 0.8), ease(u)), lerp(V(-3.6, 4.6, 1.2), V(-3.6, 8.5, 1.2), ease(u))), None, 0.03, "world"),
        "engineer": (24, lambda u: (lerp(V(0.85, -1.6, 1.15), V(0.86, -1.4, 1.15), u), V(0.88, 3.0, 2.2)), None, 0.03, "world"),
        "next": (24, lambda u: (V(-1.8, -2.2, 1.65), whip(V(-1.8, -2.2, 1.65), wall_tv, sofa_face + V(0, 0, -0.1), ease((u - 0.42) / 0.16))), None, 0.05, "house"),
        "still": (38, lambda u: (lerp(V(-1.62, -3.05, 1.52), V(-1.66, -3.2, 1.5), u), sofa_face + V(0, 0, -0.04), sofa_face), 2.8, 0.03, "house"),
        "except": (20, lambda u: (lerp(V(-7.4, -6.3, 0.65), V(-7.3, -6.6, 0.7), u), lerp(V(-0.5, 4.5, 2.1), V(-0.4, 0.0, 2.4), ease(u))), None, 0.08, "world"),
        "roll": (38, lambda u: (lerp(V(3.4, -60.5, HL.zg(-60.5) + 1.1), V(3.35, -60.0, HL.zg(-60.0) + 1.15), u), None), None, 0.25, "world"),
        "inside": (22, lambda u: (lerp(V(-1.7, -2.3, 1.7), V(-1.72, -2.4, 1.7), u), V(-1.85, -5.6, 1.6)), None, 0.3, "house"),
        "crash": (22, lambda u: (lerp(V(17.0, -64.6, HL.Z_BOT + 3.0), V(16.7, -64.8, HL.Z_BOT + 3.0), u), V(0.0, -73.0, HL.Z_BOT + 3.6)), None, 0.8, "world"),
        "just": (24, lambda u: (lerp(V(-1.76, -3.6, 1.72), V(-1.76, -3.35, 1.7), u), TV_C + V(0, 0, -0.04)), None, 0.6, "next"),
    }


def whip(cam, a, b, k):
    """A look target that pans from a to b about the vertical, the long way round through -X (the bookshelf)."""
    da, db = a - cam, b - cam
    ya, yb = math.atan2(da.y, da.x), math.atan2(db.y, db.x)
    if yb < ya:
        yb += 2 * math.pi
    pa, pb = math.atan2(da.z, da.xy.length), math.atan2(db.z, db.xy.length)
    y = ya + (yb - ya) * k
    pz = pa + (pb - pa) * k
    return cam + V(math.cos(y) * math.cos(pz), math.sin(y) * math.cos(pz), math.sin(pz)) * 2.0


def _look(loc, tgt):
    return (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()


def cameras(rig):
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    trk = rig["trk"]
    Mn = Matrix.Translation(HL.NEXT_C) @ Matrix.Rotation(math.radians(180.0), 4, "Z")
    for name, t0, t1, v in SHOTS:
        lens, fn, fstop, shake, space = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.02; cd.clip_end = 20000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        foc = bpy.data.objects.new("Foc_" + name, None); coll.objects.link(foc)
        r = random.Random(sum(map(ord, name)))
        phs = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            res = fn(u)
            loc = Vector(res[0])
            if name == "roll":                    # follow the house down the hill
                g = house_matrix(trk, fr) @ V(0, -2.0, 4.0)
            else:
                g = Vector(res[1])
            fp = Vector(res[2]) if len(res) > 2 else g
            if space == "house":
                m = house_matrix(trk, fr)
                loc, g, fp = m @ loc, m @ g, m @ fp
            elif space == "next":
                loc, g, fp = Mn @ loc, Mn @ g, Mn @ fp
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + phs[0]) + 0.5 * math.sin(t * 9.3 + phs[1]),
                          math.sin(t * 1.7 + phs[2]) + 0.5 * math.sin(t * 8.1 + phs[3]),
                          math.sin(t * 2.6 + phs[4]) + 0.5 * math.sin(t * 10.2 + phs[5]))) * 0.012 * shake
            if name in ("quake", "just", "ground", "crash", "tv"):      # the shaking: fast, rough
                k = 1.0
                if name == "tv":
                    k = 1.6 if abs(U("tv", fr) - 0.36) < 0.06 else 0.4
                if name == "crash":
                    k = 0.0 if U("crash", fr) < IMPACT_U else math.exp(-(U("crash", fr) - IMPACT_U) * 5) * 2.0
                jit += V(wob(t, 71, 9.0, 17.0), wob(t, 72, 8.0, 15.0), wob(t, 73, 10.0, 19.0)) * 0.02 * shake * k
            cam.location = loc + jit; cam.keyframe_insert("location", frame=fr)
            cam.rotation_euler = _look(cam.location, g)
            if space == "house":
                # roll with the house (its pitch tilts the view inside)
                pitch_m = house_matrix(trk, fr).to_3x3()
                q = (g - cam.location).normalized().to_track_quat("-Z", "Y")
                up = pitch_m @ V(0, 0, 1)
                fw = (g - cam.location).normalized()
                xa = fw.cross(up).normalized(); ya = xa.cross(fw)
                cam.rotation_euler = Matrix((xa, ya, -fw)).transposed().to_euler()
            cam.keyframe_insert("rotation_euler", frame=fr)
            foc.location = fp; foc.keyframe_insert("location", frame=fr)
            cd.lens = lens(u) if callable(lens) else lens
            cd.keyframe_insert("lens", frame=fr)
        if fstop:
            cd.dof.use_dof = True; cd.dof.focus_object = foc; cd.dof.aperture_fstop = fstop
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam
        rig.setdefault("cams", {})[name] = cam
    return rig
