"""What happens in each shot, and a camera per shot.

Positions are in "lot space": the world as it is before the yard goes up (plains.py: the road along X at
y = 0, your lot north of it, the house front at y = YF facing the road). You, the props on the lot and the
bathroom cameras hang from the Lot empty with their parent inverse taken at rest, so the same numbers
work before and after the lift."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, arms_hang, legs_stand
import plains as PL
import props as PR
from timeline import FPS, SHOTS, SHOT, END, f

FL = PL.FL
LOT_C = Vector(((PL.LOT[0] + PL.LOT[2]) / 2, (PL.LOT[1] + PL.LOT[3]) / 2, 0.0))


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


def grip_quat(axis, side):
    """Rotation for a held object whose local +Z is `axis` (world) and +X roughly `side`."""
    z = Vector(axis).normalized()
    x = Vector(side) - z * Vector(side).dot(z)
    if x.length < 1e-4:
        x = z.orthogonal()
    x.normalize()
    y = z.cross(x)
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

    def plant(self, spread=0.12, stagger=0.06, out=0.0):
        for side, sg, st in (("Left", 1, stagger), ("Right", -1, -stagger)):
            p = Vector((self.hips_w.x, self.hips_w.y, self.ground + 0.085)) + fwd(self.yaw) * st + left(self.yaw) * sg * spread
            self.foot(side, p, (sg * out, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))

    def head_world(self):
        bpy.context.view_layer.update()
        m = self.arm.matrix_world @ self.arm.pose.bones["mixamorig:Head"].matrix
        return m.translation


# ============================================================================= where things are
SEAT = V(PL.CHAIR.x, PL.CHAIR.y + 0.04, 0.53)          # hips when sitting in the lawn chair (facing -Y, the road)
PHONE_EYE = SEAT + V(0.02, -0.25, 0.72)                 # the phone shot is your point of view
TX0, TY0, TX1, TY1, RIM = PL.TUB
TUB_HIPS = V((TX0 + TX1) / 2 + 0.02, TY1 - 0.62, FL + 0.2)     # sitting in the tub, back against the head end
MAT_Z = RIM + 0.005
DRIVE_BOLT = 0                                          # the bolt you drive yourself (front-left corner)
BOLT_RISE = 0.55                                        # how far the bolts stick up before they go in


def bolt_schedule():
    """frame each bolt starts and finishes going in (yours across the whole shot, the rest staggered)."""
    a, b = F("bolts", 0.0), F("bolts", 1.0)
    out = {DRIVE_BOLT: (a, b)}
    others = [i for i in range(len(PR.BOLT_AT)) if i != DRIVE_BOLT]
    for k, i in enumerate(others):
        s0 = a - 30 + int(k * (b - a + 18) / len(others))
        out[i] = (s0, s0 + 14)
    return out


# ============================================================================= performance
def perform(rig):
    Y = rig["you"]
    P = rig["props"]
    bowl, bino, phone, helmet, mat, driver = P["popcorn"], P["binoculars"], P["phone"], P["helmet"], P["mattress"], P["driver"]

    def seated_legs(a_, knee_out=0.0):
        for side, sg in (("Left", 1), ("Right", -1)):
            p = a_.hips_w + fwd(a_.yaw) * 0.5 + left(a_.yaw) * sg * (0.15 + knee_out)
            a_.foot(side, Vector((p.x, p.y, 0.09)), (0, -1, -0.25), pole=(sg * 0.1, -1.0, 0.8))

    # ---------------------------------------------------------------- phone: the alert on your phone, in the lawn chair
    for u, look in ((0.0, -20), (1.0, -22)):
        fr = F("phone", u)
        st = {}

        def body(a_, look=look, st=st):
            seated_legs(a_)
            spine(a_.arm, 10, 0, 0); head(a_.arm, look, -6, 0)
            ph = a_.W(0.34, -0.05, 0.56)
            st["ph"] = ph
            a_.hand("Right", ph + V(-0.07, 0.12, -0.14), pole=(-1.0, 0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, 0.9))
            a_.hand("Left", a_.W(0.2, 0.24, 0.04), pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.4))
            fingers(a_.arm, 0.55)
        Y.pose(fr, SEAT, 0.0, body, seated=True)
        Y.face(fr, calm=0.6)
        # the phone in your right hand, its screen turned up towards your face, top away from you
        zz = (PHONE_EYE - st["ph"]).normalized()                 # screen towards your eye, its top up the view
        yy = (V(0, 0, 1) - zz * zz.z).normalized(); xx = yy.cross(zz)
        key_obj(phone, fr, st["ph"], Matrix((xx, yy, zz)).transposed().to_quaternion())
        if u == 0.0:
            rig["phone_at"] = st["ph"].copy()
    key_obj(phone, F("phone", 1.0) + 1, V(0, 0, -50))       # gone after the shot

    # ---------------------------------------------------------------- watch / warning: binoculars, popcorn on your lap
    bowl_lap = SEAT + fwd(0.0) * 0.3 + V(0.06, 0, 0.12)
    key_obj(bowl, 1, bowl_lap)
    watch_keys = [("watch", 0.0, "look"), ("watch", 1.0, "look"), ("warning", 0.0, "look"), ("warning", 0.25, "look"),
                  ("warning", 0.45, "drop"), ("warning", 0.7, "drop"), ("warning", 1.0, "up")]
    for shot, u, kind in watch_keys:
        fr = F(shot, u)
        st = {}

        def body(a_, kind=kind, st=st):
            if kind == "up":
                legs_stand(a_.arm, 0.06); a_.plant(0.12, 0.08)
                spine(a_.arm, 12, 0, 0); head(a_.arm, 6, 4, 0)
                b = a_.W(0.3, 0.0, 0.32)
                a_.hand("Left", b + left(a_.yaw) * 0.06, pole=(1.0, 0.0, -1.0), dir_world=fwd(a_.yaw))
                a_.hand("Right", b - left(a_.yaw) * 0.06, pole=(-1.0, 0.0, -1.0), dir_world=fwd(a_.yaw))
            else:
                seated_legs(a_)
                if kind == "look":
                    spine(a_.arm, 6, 0, 0); head(a_.arm, 6, 0, 0)
                    b = a_.W(0.24, 0.0, 0.67)
                else:
                    spine(a_.arm, 0, 0, 0); head(a_.arm, 10, 0, 0)
                    b = a_.W(0.3, 0.0, 0.3)
                for side, sg in (("Left", 1), ("Right", -1)):
                    a_.hand(side, b + left(a_.yaw) * sg * 0.065 + V(0, 0, -0.02), pole=(sg * 1.0, -0.3, -1.0),
                            dir_world=fwd(a_.yaw) + V(0, 0, 0.3))
            fingers(a_.arm, 0.75)
            st["b"] = b
        if kind == "up":
            Y.pose(fr, SEAT + fwd(0.0) * 0.32 + V(0, 0, -0.53), 0.0, body)
        else:
            Y.pose(fr, SEAT, 0.0, body, seated=True)
        Y.face(fr, **({"calm": 0.5} if kind == "look" else {"gape": 1.0}))
        key_obj(bino, fr, st["b"], Quaternion())
    # the bowl stays on the chair when you jump up
    key_obj(bowl, F("warning", 0.7), bowl_lap)
    key_obj(bowl, F("warning", 0.95), V(SEAT.x, SEAT.y + 0.02, 0.45))

    # ---------------------------------------------------------------- tub: in the bath with a helmet, pulling the mattress over
    yaw_t = 0.0
    tub_keys = [("tub", 0.0, 0.0), ("tub", 0.45, 0.6), ("tub", 1.0, 1.0), ("peek", 0.0, 1.0), ("peek", 0.4, 1.0), ("peek", 1.0, 1.0),
                ("chains", 0.0, 0.5), ("inside", 0.0, 0.5), ("inside", 1.0, 0.5)]
    for shot, u, k in tub_keys:
        fr = F(shot, u)
        y_m = TY1 - 0.97 - 0.62 * (1 - k) - 0.24 * k        # the mattress's centre along the tub
        st = {}

        def body(a_, k=k, shot=shot, u=u, y_m=y_m, st=st):
            for side, sg in (("Left", 1), ("Right", -1)):
                p = a_.hips_w + fwd(a_.yaw) * 0.62 + left(a_.yaw) * sg * 0.13
                a_.foot(side, Vector((p.x, p.y, FL + 0.17)), (0, -1, 0.2), pole=(sg * 0.2, -0.6, 1.0))
            spine(a_.arm, 8, 0, 0)
            look = {"tub": 4, "peek": 18 if u >= 0.4 else 6, "inside": 10, "chains": 10}[shot]
            turn = {"tub": 0, "peek": -12 if u >= 0.4 else 0, "inside": 28 if u >= 0.5 else 18, "chains": 18}[shot]
            head(a_.arm, look, turn, 0)
            edge = V(TUB_HIPS.x, y_m + 0.95, MAT_Z + 0.08)
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, edge + V(sg * 0.27, -0.22, -0.05), pole=(sg * 1.0, 0.4, -1.0), dir_world=V(0, -0.3, 1))
            fingers(a_.arm, 0.85)
        sit = 1.0 if shot in ("inside", "chains") else (1.0 - k if shot == "tub" else 0.0)     # 1 = sitting up, 0 = lying back
        Y.pose(fr, TUB_HIPS + V(0, -0.06, 0.04) * sit, yaw_t, body, seated=True, pitch=-52.0 + 24.0 * sit, ground=FL + 0.08)
        Y.face(fr, **{"tub": {"effort": 0.8}, "peek": {"dread": 1.0} if u < 0.4 else {"scared": 1.0},
                      "inside": {"deadpan": 1.0}, "chains": {"deadpan": 1.0}}[shot])
        lift = (0.04 if u < 0.4 else 0.07) if shot == "peek" else 0.0
        q = Euler((math.radians(7.0) if lift else 0.0, 0, 0)).to_quaternion()
        key_obj(mat, fr, V(TUB_HIPS.x, y_m, MAT_Z + 0.1 * k + lift), q)
        if shot == "peek" and u == 0.4:
            rig["peek_face"] = Y.head_world().copy()
    key_obj(mat, 1, V(TUB_HIPS.x, TY1 - 1.59, MAT_Z), Quaternion())

    # ---------------------------------------------------------------- bolts: you drive one in with a giant impact driver
    bo = rig["bolts"][DRIVE_BOLT]
    sched = bolt_schedule()
    a, b = sched[DRIVE_BOLT]
    d = bo["dir"]
    stand_at = bo["home"] + d * 0.58 + left(0.0) * 0.0
    yaw_b = math.degrees(math.atan2(-d.x, d.y)) if False else (0.0 if d.y < 0 else 180.0)
    yaw_b = 180.0                       # facing the house (+Y)
    for u in (0.0, 0.3, 0.6, 1.0):
        fr = F("bolts", u)
        sink = ease(u)
        head_z = BOLT_RISE * (1 - sink)
        sock = bo["home"] + V(0, 0, head_z + 0.13)
        st = {}

        def body(a_, sock=sock, sink=sink):
            legs_stand(a_.arm, 0.1, knee=8 + 14 * sink); a_.plant(0.17, 0.1)
            spine(a_.arm, 22 + 30 * sink, 0, 0); head(a_.arm, -20 - 6 * sink, 0, 0)
            gh = sock + PR_GRIP["handle"]; gt = sock + PR_GRIP["top"]
            a_.hand("Right", gh, pole=(-1.0, 0.0, -1.0), dir_world=V(0, 0, 1))
            a_.hand("Left", gt + V(0, 0, 0.03), pole=(1.0, 0.3, -1.0), dir_world=V(0, 0.4, -1))
            fingers(a_.arm, 0.9)
        Y.pose(fr, stand_at, yaw_b, body, drop=0.06 + 0.1 * sink)
        Y.face(fr, effort=1.0)
        key_obj(driver, fr, sock, Quaternion((0, 0, 1), math.pi))
    key_obj(driver, F("bolts", 1.0) + 1, V(0, 0, -50))
    key_obj(driver, 1, V(0, 0, -50))
    key_obj(driver, F("bolts", 0.0) - 1, V(0, 0, -50))
    # you are not in the shots between the bolts and the bath: park you (hidden) in the tub
    return rig


PR_GRIP = {"handle": V(0.0, -0.24, 0.86 - 0.13), "top": V(0.0, 0.02, 1.04 - 0.13)}     # the driver turned to face you


# ============================================================================= things that move
def motions(rig):
    P = rig["props"]
    # the bolts: up above their flanges, then spinning down into the ground
    sched = bolt_schedule()
    for i, bo in enumerate(rig["bolts"]):
        o = bo["obj"]
        a, b = sched[i]
        o.rotation_mode = "XYZ"
        for fr, k in ((1, 0.0), (a, 0.0), (b, 1.0)):
            o.location = bo["home"] + V(0, 0, BOLT_RISE * (1 - k) + (2.0 if fr == 1 else 0.0))
            o.keyframe_insert("location", frame=fr)
            o.rotation_euler = (0, 0, k * 2 * math.pi * 3.0); o.keyframe_insert("rotation_euler", frame=fr)
        o.location = bo["home"] + V(0, 0, BOLT_RISE); o.keyframe_insert("location", frame=a - 1)
    # the poured collar: flat until the pour, then up
    col = P["collar"]
    for fr, s in ((1, 0.001), (F("concrete", 0.05), 0.001), (F("concrete", 0.95), 1.0)):
        col.scale = (1, 1, s); col.keyframe_insert("scale", frame=fr)
    # the truck's drum turns; the chute's stream only while pouring
    tr = P["truck"]
    piv = tr["drum_pivot"]
    for fr, ang in ((F("concrete", 0.0), 0.0), (F("concrete", 1.0), 5.0)):
        piv.rotation_euler = (ang, math.radians(-14), 0); piv.keyframe_insert("rotation_euler", frame=fr)
    # the trampoline: lifts, flips, flies up and away into the dust
    tp = rig["set"]["nb"]["tramp"]
    a, b = F("tramp", 0.0), F("tramp", 1.0)
    p0 = PL.TRAMP
    path = [(0.0, p0, (0, 0, 0)), (0.25, p0 + V(0.3, 0.2, 0.9), (10, -8, 15)), (0.6, p0 + V(2.0, 2.5, 5.0), (60, -40, 70)),
            (1.0, p0 + V(7.0, 8.0, 13.0), (150, -90, 160))]
    key_path(tp, "tramp", path, before=True, after_z=-100)
    # the mailbox: rips out of the ground and tumbles off
    mb = rig["set"]["mailbox"]
    p0 = PL.MAILBOX
    path = [(0.0, p0, (0, 0, 0)), (0.15, p0 + V(0, 0, 0.05), (4, -3, 0)), (0.35, p0 + V(0.2, 0.3, 1.2), (25, -20, 30)),
            (0.7, p0 + V(1.4, 2.2, 3.6), (110, -80, 140)), (1.0, p0 + V(3.2, 5.0, 6.5), (220, -160, 260))]
    key_path(mb, "mailbox", path, before=True, after_z=-100)
    # the shed: rattles, then up off its floor, spinning, roof panels peeling off
    sh = rig["set"]["nb"]["shed"]
    p0 = V((PL.SHED[0] + PL.SHED[2]) / 2, (PL.SHED[1] + PL.SHED[3]) / 2, 0.0)
    path = [(0.0, p0, (0, 0, 0)), (0.12, p0 + V(0.05, 0, 0.08), (2, -3, 2)), (0.22, p0 + V(-0.05, 0.03, 0.02), (-2, 2, -1)),
            (0.32, p0 + V(0.0, 0.0, 0.4), (4, -4, 8)), (0.6, p0 + V(2.5, 2.0, 4.5), (18, -26, 70)),
            (1.0, p0 + V(9.0, 8.0, 16.0), (40, -70, 200))]
    key_path(sh, "shed", path, before=True, after_z=-100)
    for i, r_ in enumerate(rig["set"]["nb"]["shed_parts"][1:]):
        s_ = -1 if i == 0 else 1
        r_.rotation_mode = "XYZ"
        for fr, off, rx in ((F("shed", 0.0), 0.0, 0.0), (F("shed", 0.45), 0.0, 0.0), (F("shed", 1.0), 1.0, 1.0)):
            r_.location = V(0.0, s_ * 2.5 * off, 3.0 * off)
            r_.keyframe_insert("location", frame=fr)
            r_.rotation_euler = (s_ * 1.4 * rx, 0.3 * rx, 0.8 * rx); r_.keyframe_insert("rotation_euler", frame=fr)
    # the lamp in the bathroom swings while the house shakes
    lamp = rig["set"]["bath"]["lamp_root"]
    lamp.rotation_mode = "XYZ"
    for fr in range(F("tub", 0.0), F("inside", 1.0) + 1, 3):
        t = fr / FPS
        amp = 0.05 if fr < F("peek", 0.0) else (0.14 if fr < F("inside", 0.0) else 0.22)
        lamp.rotation_euler = (amp * math.sin(t * 5.1), amp * 0.7 * math.sin(t * 3.7 + 1.0), 0)
        lamp.keyframe_insert("rotation_euler", frame=fr)
    # the whole yard: a shiver while it holds, then up into the funnel, turning
    root = rig["lot_root"]
    rest = root.location.copy()
    root.rotation_mode = "XYZ"
    root.location = rest; root.keyframe_insert("location", frame=1)
    root.rotation_euler = (0, 0, 0); root.keyframe_insert("rotation_euler", frame=1)
    r = random.Random(9)
    for fr in range(F("budge", 0.0), F("lift", 0.18)):
        root.location = rest + V(r.uniform(-1, 1) * 0.012, r.uniform(-1, 1) * 0.012, r.uniform(0, 1) * 0.008)
        root.keyframe_insert("location", frame=fr)
    for fr, k in ((F("lift", 0.18), 0.0), (F("lift", 0.6), 0.25), (F("lift", 1.0), 0.45), (F("inside", 0.5), 0.62), (F("inside", 1.0), 0.72),
                  (F("float", 0.0), 0.76), (F("float", 0.5), 0.88), (F("float", 1.0), 1.0)):
        root.location = yard_at(k); root.keyframe_insert("location", frame=fr)
        yaw, tilt = yard_yaw(k), 5.0 * math.sin(k * 7.0)
        root.rotation_euler = (math.radians(tilt), math.radians(tilt * 0.6), math.radians(yaw)); root.keyframe_insert("rotation_euler", frame=fr)
    return rig


def yard_at(k):
    """The yard's centre as the tornado carries it: k = 0 at rest, 1 at the end, circling AXIS anticlockwise
    and climbing."""
    rest = LOT_C
    d = rest - AXIS
    r0, a0 = d.length, math.atan2(d.y, d.x)
    r = r0 + 6.0 * k
    a = a0 + math.radians(95.0) * k ** 1.3
    z = 128.0 * (k ** 0.9)
    return V(AXIS.x + r * math.cos(a), AXIS.y + r * math.sin(a), z)


def yard_yaw(k):
    """The yard turns as it goes round, until its front (the lawn chair) faces out from the funnel."""
    d = yard_at(k) - AXIS
    face_out = math.degrees(math.atan2(d.y, d.x)) + 90.0
    return face_out * ease((k - 0.25) / 0.5)


def key_path(o, shot, path, before=True, after_z=None):
    o.rotation_mode = "XYZ"
    home = path[0][1]
    if before:
        o.location = home; o.keyframe_insert("location", frame=1)
        o.rotation_euler = (0, 0, 0); o.keyframe_insert("rotation_euler", frame=1)
    for u, p, rot in path:
        fr = F(shot, u)
        o.location = p; o.keyframe_insert("location", frame=fr)
        o.rotation_euler = tuple(math.radians(v) for v in rot); o.keyframe_insert("rotation_euler", frame=fr)
    if after_z is not None:
        fr = F(shot, 1.0) + 1
        o.location = V(home.x, home.y, after_z); o.keyframe_insert("location", frame=fr)
        for fc in anim_fcurves(o):
            for k in fc.keyframe_points:
                if int(round(k.co[0])) == fr:
                    k.interpolation = "CONSTANT"
        for fc in anim_fcurves(o):
            for k in fc.keyframe_points:
                if int(round(k.co[0])) == F(shot, 1.0):
                    k.interpolation = "CONSTANT"


def anim_fcurves(o):
    import geo as G
    return G.fcurves(o)


# ============================================================================= the storm through the film
# per shot: tornado foot (x, y) at u=0 and u=1, its "Base" (0 = touched down), core fill, density scale, debris amount
AXIS = V(-45.0, 38.0, 0.0)          # where the funnel stands once it has the yard: the yard circles it
STORM = {
    "phone": ((-150, -470), (-150, -468), 330.0, 1.0, 1.2, 0.0),
    "watch": ((-148, -465), (-146, -460), 300.0, 1.0, 1.2, 0.0),
    "warning": ((-145, -455), (-140, -440), (300.0, 0.0), 1.0, 1.4, 0.3),
    "tub": ((-130, -400), (-120, -370), 0.0, 1.0, 1.4, 0.5),
    "peek": ((-118, -360), (-110, -340), 0.0, 1.0, 1.4, 0.5),
    "bolts": ((-120, -330), (-110, -300), 0.0, 1.0, 1.6, 0.6),
    "chains": ((-95, -250), (-90, -235), 0.0, 1.0, 1.6, 0.7),
    "concrete": ((-80, -200), (-74, -180), 0.0, 1.0, 1.6, 0.8),
    "hits": ((-36, 36), (-24, 33), 0.0, 1.0, 2.0, 1.0),
    "tramp": ((46, 47), (44, 46), 0.0, 1.0, 2.0, 1.0),
    "mailbox": ((30, 44), (29, 43), 0.0, 1.0, 2.0, 1.0),
    "shed": ((46, 62), (44, 61), 0.0, 1.0, 2.0, 1.0),
    "budge": ((-8, 56), (-6, 54), 0.0, 1.0, 2.0, 1.0),
    "lift": ((-38, 36), (AXIS.x, AXIS.y), 0.0, 1.0, 2.0, 1.0),
    "inside": ((AXIS.x, AXIS.y), (AXIS.x, AXIS.y), 0.0, 1.0, 2.0, 1.0),
    "float": ((AXIS.x, AXIS.y), (AXIS.x, AXIS.y), 0.0, 1.0, 2.0, 1.0),
}


# ============================================================================= cameras
def cam_plan(rig):
    """name -> (lens or fn(u), fn(u) -> (loc, look[, focus]), fstop, shake, lot) ; lot = camera hangs from the yard."""
    ph = rig.get("phone_at", SEAT + V(0.0, -0.33, 0.38))
    peek = rig.get("peek_face", TUB_HIPS + V(0, 0.4, 0.55))
    bo = rig["bolts"][DRIVE_BOLT]["home"]
    return {
        "phone": (24, lambda u: (lerp(PHONE_EYE, PHONE_EYE + V(0.0, -0.03, -0.01), ease(u)), ph + V(-0.02, -0.02, 0.02), ph), 2.0, 0.04, False),
        "watch": (24, lambda u: (lerp(SEAT + V(-0.95, 1.55, 0.72), SEAT + V(-0.9, 1.45, 0.72), u), SEAT + V(2.2, -7.0, 1.6)), None, 0.05, False),
        "warning": (22, lambda u: (lerp(SEAT + V(0.9, 2.3, 0.9), SEAT + V(0.85, 2.15, 0.95), u), lerp(SEAT + V(-1.5, -12.0, 2.2), SEAT + V(-2.0, -12.0, 2.8), ease(u))), None, 0.07, False),
        "tub": (22, lambda u: (lerp(V(5.45, 22.6, 1.62), V(5.5, 22.68, 1.6), u), lerp(V(7.0, 23.45, 1.32), V(7.0, 23.5, 1.2), ease(u))), None, 0.03, True),
        "peek": (30, lambda u: (lerp(peek + V(-0.85, -0.55, 0.3), peek + V(-0.78, -0.5, 0.28), ease(u)), peek + V(0.0, 0.05, 0.02), peek), 2.4, 0.08, True),
        "bolts": (22, lambda u: (lerp(bo + V(2.5, -2.3, 1.25), bo + V(2.35, -2.2, 1.1), ease(u)), bo + V(-0.6, 0.8, 0.7), bo + V(0.0, 0.3, 0.5)), None, 0.04, False),
        "chains": (20, lambda u: (lerp(V(13.2, 6.0, 4.7), V(12.8, 6.3, 4.8), u), V(-1.0, 20.0, 2.8)), None, 0.04, False),
        "concrete": (20, lambda u: (lerp(V(-5.5, 3.8, 3.0), V(-5.2, 4.1, 2.95), u), V(9.5, 13.5, 1.3)), None, 0.05, False),
        "hits": (17, lambda u: (lerp(V(14.0, -3.0, 1.3), V(13.4, -2.4, 1.25), u), lerp(V(-6.8, 18.6, 8.0), V(-8.0, 19.0, 9.0), ease(u))), None, 0.14, False),
        "tramp": (20, lambda u: (V(10.5, 2.5, 1.5), lerp(PL.TRAMP + V(0, 0, 1.4), PL.TRAMP + V(2.0, 2.5, 6.0), ease(u))), None, 0.18, False),
        "mailbox": (24, lambda u: (V(3.0, 0.4, 1.05), lerp(PL.MAILBOX + V(0, 0, 1.0), PL.MAILBOX + V(1.6, 1.8, 3.4), ease(u))), None, 0.2, False),
        "shed": (20, lambda u: (V(11.5, 11.5, 2.2), lerp(V(22.8, 28.6, 1.8), V(29.0, 35.0, 10.0), ease(max(0.0, u - 0.25) / 0.75))), None, 0.18, False),
        "budge": (17, lambda u: (lerp(V(4.6, 7.6, 0.55), V(4.3, 8.2, 0.6), u), V(-1.0, 20.0, 4.6)), None, 0.22, False),
        "lift": (20, lambda u: (lerp(V(38.0, -42.0, 5.0), V(38.0, -42.0, 6.5), u), lerp(V(-5.6, 25.0, 15.0), V(-8.0, 44.0, 50.0), ease(u))), None, 0.12, False),
        "inside": (22, lambda u: (lerp(V(5.45, 22.55, 1.6), V(5.5, 22.6, 1.58), u), lerp(V(7.0, 23.5, 1.35), V(7.1, 23.4, 1.5), ease(u))), None, 0.1, True),
        "float": (20, lambda u: float_cam(u, rig), None, 0.06, False),
    }


def float_cam(u, rig):
    """Beside the flying yard, on the outside of its circle, looking back at it with the funnel behind."""
    root = rig["lot_root"]
    sc = bpy.context.scene
    fr = F("float", u)
    sc.frame_set(fr)
    c = root.matrix_world.translation.copy()
    out = (c - AXIS); out.z = 0; out.normalize()
    tang = V(-out.y, out.x, 0)
    loc = c + out * (27.0 - 3.0 * ease(u)) - tang * (9.0 - 4.0 * ease(u)) + V(0, 0, 7.5 - 1.5 * ease(u))
    look = c - out * 4.0 + V(0, 0, 1.0)
    return loc, look


def _look(loc, tgt):
    return (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()


def cameras(rig):
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    root = rig["lot_root"]
    for name, t0, t1, v in SHOTS:
        lens, fn, fstop, shake, on_lot = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.02; cd.clip_end = 20000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        foc = bpy.data.objects.new("Foc_" + name, None); coll.objects.link(foc)
        if on_lot:
            for o in (cam, foc):
                o.parent = root
                o.matrix_parent_inverse = Matrix.Translation(LOT_C).inverted()
        r = random.Random(sum(map(ord, name)))
        phs = [r.uniform(0, 6.28) for _ in range(6)]
        keys = []
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            res = fn(u)
            keys.append((fr, u, Vector(res[0]), Vector(res[1]), Vector(res[2]) if len(res) > 2 else Vector(res[1])))
        for fr, u, loc, g, fp in keys:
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
