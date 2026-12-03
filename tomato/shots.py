"""What you do in each shot, and a camera per shot (CCTV shots hold still; "you" zooms in)."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, rot, aim, arms_hang, legs_stand
import yard as Y
import defend as DF
from timeline import FPS, SHOTS, SHOT, END, f, s, w

GZ = 0.0


# ============================================================================= timing / maths
def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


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


def seg(u, pts):
    """Piecewise-linear through [(u, value)] (values Vector or float), eased between keys."""
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, a), (u1, b) in zip(pts, pts[1:]):
        if u <= u1:
            k = ease((u - u0) / max(1e-6, u1 - u0))
            return a.lerp(b, k) if isinstance(a, Vector) else a + (b - a) * k
    return pts[-1][1]


# ============================================================================= cameras
FIND_CAM = V(-1.2, 0.02, 0.72)         # low in the bush: the bitten tomato, and your face above it
STILL_CAM = V(0.692, -1.5, 0.88)       # outside the fence, through a gap between two pickets
MORNING_CAM = (V(-0.95, 1.25, 1.45), V(-0.93, 1.21, 1.43))   # in the bed, past the bite to you
def cam_plan(rig):
    """name -> (lens or fn(u), fn(u) -> (loc, look[, focus point]), fstop, shake)."""
    HA, HB, HC = rig["HA"]["centre"], rig["HB"]["centre"], rig["HC"]["centre"]
    lamp = rig["lamp_head"]
    c1, c2 = rig["cam1_eye"], rig["cam2_eye"]
    face_you = rig.get("you_face", V(-0.45, -0.12, 1.62))
    face_find = rig.get("find_face", V(-0.39, -0.43, 1.38)) + V(0, 0, 0.12)
    face_mn = rig.get("morning_face", V(-0.38, 0.6, 1.38)) + V(0, 0, 0.12)
    gag_face = rig.get("gag_face", V(-3.0, -6.78, 1.2))
    return {
        "grab": (40, lambda u: (lerp((-0.42, -0.72, 0.96), (-0.47, -0.64, 0.94), u), HA + V(0.03, 0, 0.03)), 3.2, 0.05),
        "find": (24, lambda u: (lerp(FIND_CAM, FIND_CAM + V(0.03, -0.015, 0.01), u), (HA * 0.55 + face_find * 0.45),
                                lerp(HA, face_find, ease((u - 0.3) * 2.5))), 2.4, 0.06),
        "fence": (24, lambda u: (lerp((2.7, -3.9, 1.75), (2.45, -3.65, 2.05), u), V(0.0, -0.1, 0.62)), None, 0.1),
        "still": (70, lambda u: (lerp(STILL_CAM, STILL_CAM + V(0, 0.16, -0.005), ease(u)), HB + V(0.0, 0.0, 0.004), HB), 2.4, 0.04),
        "scarecrow": (22, lambda u: ((0.28, -0.86, 0.72), V(0.0, 1.05, 1.3)), None, 0.15),
        "lights": (24, lambda u: (lerp((-0.2, -0.25, 1.0), (-0.14, -0.3, 1.02), u), V(1.9, -1.0, 1.55)), None, 0.1),
        "sprinklers": (24, lambda u: (lerp((1.3, 3.1, 1.15), (1.24, 3.05, 1.17), u), V(-0.3, 1.4, 0.45)), None, 0.1),
        "anyway": (24, lambda u: (lerp((0.72, 1.35, 1.78), (0.68, 1.3, 1.76), u), V(-0.14, 0.59, 1.47)), 3.0, 0.08),
        "moat": (24, lambda u: (seg(u, [(0.0, V(-0.5, -6.8, 2.6)), (0.25, V(-0.55, -6.9, 2.75)), (0.9, V(-1.6, -8.6, 6.4))]),
                                seg(u, [(0.0, V(-1.8, -2.6, 0.4)), (0.25, V(-1.75, -2.55, 0.4)), (0.9, V(-0.3, 0.2, 0.0))])), None, 0.05),
        "wall": (20, lambda u: (lerp((-3.65, -4.85, 0.65), (-3.5, -4.7, 0.75), u), V(0.4, 0.3, 1.2)), None, 0.1),
        "vault": (20, lambda u: (lerp((-2.95, -5.2, 1.6), (-2.8, -5.05, 1.55), u), V(-0.75, -1.9, 1.2)), None, 0.08),
        "lasers": (18, lambda u: (lerp((2.6, 4.45, 3.45), (2.5, 4.3, 3.3), u), V(-0.4, 0.4, 0.85)), None, 0.05),
        "morning": (21, lambda u: (lerp(MORNING_CAM[0], MORNING_CAM[1], u), HC * 0.5 + face_mn * 0.5, face_mn), 4.0, 0.08),
        "camera": (24, lambda u: (lerp((3.9, -1.6, 3.1), (3.84, -1.76, 3.05), ease(u)), V(2.1, -0.9, 2.4)), None, 0.08),
        "footage": (16, lambda u: (c1, rig["cam1_look"]), None, 0.0),
        "you": (lambda u: 16 + 34 * ease((u - 0.08) / 0.3), lambda u: (c2, lerp(rig["cam2_look"], face_you + V(0, 0, 0.09), ease((u - 0.08) / 0.3))), None, 0.0),
        "gag": (30, lambda u: (lerp((-2.96, -5.42, 1.24), (-2.98, -5.62, 1.23), ease(u)), lerp(gag_face + V(0, 0, -0.08), gag_face + V(0, 0, -0.04), u)), 3.5, 0.06),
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
        cd.clip_start = 0.01; cd.clip_end = 600
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        foc = bpy.data.objects.new("Foc_" + name, None); coll.objects.link(foc)
        r = random.Random(sum(map(ord, name)))
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            res = fn(u)
            loc, g = Vector(res[0]), Vector(res[1])
            fp = Vector(res[2]) if len(res) > 2 else g
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + ph[0]) + 0.5 * math.sin(t * 5.3 + ph[1]),
                          math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 4.1 + ph[3]),
                          math.sin(t * 2.6 + ph[4]) + 0.5 * math.sin(t * 6.2 + ph[5]))) * 0.012 * shake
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


# ============================================================================= actor
class Actor(anim.Character):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0, drop=0.0):
        """loc is the ground point under the hips (or, seated, the hips); drop lowers the hips."""
        self.begin(fr)
        hips = V(loc) + Vector((0, 0, self.hip - drop)) if not seated else V(loc)
        self.place(fr, hips, yaw, pitch, 0, self.hip)
        self.yaw = yaw
        self.hips_w = hips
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

    def plant(self, ground_z=GZ, spread=0.12, stagger=0.06, out=0.0):
        for side, sg, st in (("Left", 1, stagger), ("Right", -1, -stagger)):
            p = Vector((self.hips_w.x, self.hips_w.y, ground_z + 0.085)) + fwd(self.yaw) * st + left(self.yaw) * sg * spread
            self.foot(side, p, (sg * out, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))

    def head_world(self):
        bpy.context.view_layer.update()
        m = self.arm.matrix_world @ self.arm.pose.bones["mixamorig:Head"].matrix
        return m.translation


def arms(a, kind):
    if kind == "hang":
        arms_hang(a.arm, 0.0); fingers(a.arm, 0.45)
    elif kind == "hips":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.02, sg * 0.2, 0.03), pole=(sg * 1.0, 0.8, 0.0),
                   dir_world=fwd(a.yaw) * 0.4 + left(a.yaw) * (-sg * 0.5) + Vector((0, 0, -1)))
        fingers(a.arm, 0.6)
    elif kind == "zombie":            # sleepwalking: both arms out in front, hands drooping
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.62, sg * 0.17, 0.5), pole=(sg * 0.6, 0.0, -1.0),
                   dir_world=fwd(a.yaw) + Vector((0, 0, -0.9)))
        fingers(a.arm, 0.35)


def stand(a, look=(0, 0), arm="hang", lean=0, spread=0.06, twist=0, tilt=0):
    legs_stand(a.arm, spread)
    spine(a.arm, lean, twist, 0)
    arms(a, arm)
    head(a.arm, look[0], look[1], tilt)


def grip_quat(axis, side):
    """Rotation for a held object whose local +Z is `axis` (world) and +X roughly `side`."""
    z = Vector(axis).normalized()
    x = Vector(side) - z * Vector(side).dot(z)
    if x.length < 1e-4:
        x = z.orthogonal()
    x.normalize()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_quaternion()


def key_obj(o, fr, loc, quat=None):
    o.location = loc; o.keyframe_insert("location", frame=fr)
    if quat is not None:
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = quat; o.keyframe_insert("rotation_quaternion", frame=fr)


# ============================================================================= performance
def perform(rig):
    D, N = rig["day"], rig["night"]
    want = rig["want"]
    HA, HB, HC, HD = rig["HA"], rig["HB"], rig["HC"], rig["HD"]

    # ---------------------------------------------------------------- grab: a striped sleeve, a crunch
    pg = V(-0.34, -0.1, 0.0)
    yg = yaw_to(pg, HA["centre"])
    piv = HA["pivot"]
    rest = HA["pivot_rest"]
    cen = HA["centre"]
    mouth = {}
    keys = [(0.0, "out", 0.0), (0.2, "out", 0.0), (0.33, "reach", 0.0), (0.4, "grab", 0.0), (0.52, "mouth", 0.0),
            (0.6, "mouth", 1.0), (0.68, "mouth", 1.0), (0.78, "back", 1.0), (0.84, "let", 1.0), (1.0, "out", 1.0)]
    for u, kind, chew in keys:
        fr = F("grab", u)
        st = {}

        def body(a_, kind=kind, st=st):
            legs_stand(a_.arm, 0.07)
            a_.plant(GZ, 0.11, 0.05)
            lean = {"out": 6, "reach": 24, "grab": 26, "mouth": 30, "back": 24, "let": 20}[kind]
            spine(a_.arm, lean, 0, 0)
            head(a_.arm, -22 if kind in ("mouth",) else -12, 0, 6)
            m_ = a_.head_world() + fwd(a_.yaw) * 0.11 + Vector((0, 0, -0.07))
            st["mouth"] = m_
            hold = {"out": a_.W(0.62, 0.17, 0.48), "reach": cen + V(0.06, -0.05, 0.06), "grab": cen + V(0.02, -0.01, 0.0),
                    "mouth": m_ + fwd(a_.yaw) * 0.02, "back": cen + V(0.02, -0.01, 0.0), "let": cen + V(0.09, -0.06, 0.08)}[kind]
            st["hold"] = hold
            a_.hand("Left", hold + V(0, 0, 0.035), pole=(1.0, 0.2, -1.0), dir_world=(cen - a_.W(0.2, 0.2, 0.4)) if kind != "mouth" else fwd(a_.yaw) * -0.3 + V(0, 0, 1))
            a_.hand("Right", a_.W(0.6, -0.17, 0.48), pole=(-0.6, 0.0, -1.0), dir_world=fwd(a_.yaw) + Vector((0, 0, -0.9)))
            fingers(a_.arm, 0.85 if kind in ("grab", "mouth", "back") else 0.35)
        N.pose(fr, pg, yg, body, drop=0.04)
        N.face(fr, sleep=1.0, chew=0.8 if (chew and kind == "mouth" and u > 0.55) else 0.0)
        if kind in ("grab", "mouth", "back"):
            key_obj(piv, fr, st["hold"] + (rest - cen))
        else:
            key_obj(piv, fr, rest)
    # the fruit swings back on its stem after you let go
    piv.rotation_mode = "XYZ"
    f0 = F("grab", 0.84)
    for k, (dt, ang) in enumerate(((0, 0.0), (2, 24.0), (6, -16.0), (10, 10.0), (14, -6.0), (18, 3.0), (22, 0.0))):
        piv.rotation_euler = (math.radians(ang), math.radians(ang * 0.4), 0); piv.keyframe_insert("rotation_euler", frame=f0 + dt)
    piv.rotation_euler = (0, 0, 0); piv.keyframe_insert("rotation_euler", frame=1)
    rig["swap"](HA, F("grab", 0.58))

    # ---------------------------------------------------------------- find: coffee in hand, a bite in the tomato
    mug = rig["mug"]
    pf = V(-0.24, -0.5, 0.0)
    yf = yaw_to(pf, HA["centre"])
    for u, lean, tilt in ((0.0, 4, 0), (0.45, 16, 8), (1.0, 18, 12)):
        fr = F("find", u)
        st = {}

        def body(a_, lean=lean, tilt=tilt, st=st):
            stand(a_, (-14 - lean * 0.6, 4, tilt), "hang", lean=lean)
            a_.plant(GZ, 0.1, 0.05)
            g = a_.W(0.3, -0.16, 0.22 + 0.04 * lean / 18)
            st["g"] = g
            a_.hand("Right", g, pole=(-1.0, -0.3, -1.0), dir_world=left(a_.yaw) * 1.0 + V(0, 0, -0.2))
            a_.hand("Left", a_.W(0.08, 0.2, -0.02), pole=(1.0, 0.5, -0.6), dir_world=V(0, 0, -1))
            fingers(a_.arm, 0.75)
        N.pose(fr, pf, yf, body, drop=0.02)
        N.face(fr, baffled=min(1.0, u * 2.2), drowsy=0.5)
        if u == 0.45:
            rig["find_face"] = N.head_world() + fwd(yf) * 0.06
        key_obj(mug, fr, st["g"], grip_quat(V(0, 0, 1), left(yf)))

    # ---------------------------------------------------------------- fence: hammer on the shoulder
    ham = rig["hammer"]
    pe = V(0.05, -0.58, 0.0)
    ye = yaw_to(pe, (1.6, -3.4))
    for u, nod in ((0.0, 0), (0.4, 6), (0.55, -4), (0.7, 6), (1.0, 2)):
        fr = F("fence", u)
        st = {}

        def body(a_, nod=nod, st=st):
            stand(a_, (nod, 8, 0), "hang", lean=-3)
            a_.plant(GZ, 0.13, 0.04, 0.2)
            g = a_.W(0.12, -0.24, 0.62)
            st["g"] = g
            a_.hand("Right", g, pole=(-1.0, -0.6, -0.6), dir_world=V(0, 0, 1) + fwd(a_.yaw) * 0.3)
            a_.hand("Left", a_.W(0.02, 0.2, 0.03), pole=(1.0, 0.8, 0.0), dir_world=fwd(a_.yaw) * 0.4 + left(a_.yaw) * -0.5 + V(0, 0, -1))
            fingers(a_.arm, 0.9)
        D.pose(fr, pe, ye, body)
        D.face(fr, smug=1.0)
        key_obj(ham, fr, st["g"], grip_quat(-fwd(ye) * 0.8 + V(0, 0, 0.6) - left(ye) * 0.3, left(ye)))

    # ---------------------------------------------------------------- anyway: glaring at the scarecrow
    hand_fruit = rig["anyway_fruit"]
    pa = V(0.0, 0.44, 0.0)
    for u, lean in ((0.0, 0), (0.5, 8), (1.0, 10)):
        fr = F("anyway", u)
        st = {}

        def body(a_, lean=lean, st=st):
            stand(a_, (8, 0, -6), "hang", lean=lean)
            a_.plant(GZ, 0.12, 0.05)
            g = a_.W(0.32, 0.27, 0.5)
            st["g"] = g
            a_.hand("Left", g + V(0, 0, -0.04), pole=(1.0, -0.5, -0.6), dir_world=fwd(a_.yaw) * 0.6 + V(0, 0, 1))
            a_.hand("Right", a_.W(0.02, -0.2, 0.03), pole=(-1.0, 0.8, 0.0), dir_world=fwd(a_.yaw) * 0.4 + left(a_.yaw) * 0.5 + V(0, 0, -1))
            fingers(a_.arm, 0.7)
        N.pose(fr, pa, 180.0, body)
        N.face(fr, glare=1.0)
        key_obj(hand_fruit, fr, st["g"] + V(0, 0, 0.03), Euler((0, 0, math.radians(90))).to_quaternion())

    # ---------------------------------------------------------------- moat: digging (wide shot)
    spade = rig["spade"]
    pm = V(-2.3, -3.28, 0.0)
    ym = 175.0
    for i, u in enumerate([k / 8 for k in range(9)]):
        fr = F("moat", u)
        kind = ("scoop", "lift", "toss")[i % 3]
        st = {}

        def body(a_, kind=kind, st=st):
            fw, lf = fwd(a_.yaw), left(a_.yaw)
            if kind == "scoop":
                spine(a_.arm, 32, 0, 0); G = a_.W(0.42, -0.1, 0.36); B = a_.hips_w + fw * 0.9 + V(0, 0, -a_.hips_w.z - 0.1)
            elif kind == "lift":
                spine(a_.arm, 16, 0, 0); G = a_.W(0.32, -0.15, 0.48); B = a_.hips_w + fw * 0.85 + V(0, 0, -a_.hips_w.z + 0.5)
            else:
                spine(a_.arm, 8, -40, 0); G = a_.W(0.25, 0.1, 0.55); B = a_.hips_w + lf * 0.9 + fw * 0.3 + V(0, 0, -a_.hips_w.z + 0.7)
            a_.plant(GZ, 0.16, 0.12)
            head(a_.arm, -14, 0, 0)
            ax = (B - G).normalized()
            st["G"], st["ax"] = G, ax
            a_.hand("Right", G, pole=(-1.0, 0.2, -1.0), dir_world=ax)
            a_.hand("Left", G + ax * 0.5, pole=(1.0, -0.2, -1.0), dir_world=ax)
            fingers(a_.arm, 0.95)
        D.pose(fr, pm, ym, body, drop=0.12 if kind == "scoop" else 0.05)
        D.face(fr, strain=0.6)
        key_obj(spade, fr, st["G"], grip_quat(st["ax"], st["ax"].cross(V(0, 0, 1))))

    # ---------------------------------------------------------------- vault: punching the code in
    pv = V(-1.62, -2.0, 0.0)
    kp = V(-1.62, Y.WY0 - Y.WT / 2 - 0.05, 1.27)
    door_c = V(0.0, -1.9, 1.15)
    for u, kind in ((0.0, "watch"), (0.4, "watch"), (0.5, "aim"), (0.56, "poke"), (0.62, "aim"), (0.67, "poke"), (0.72, "aim"),
                    (0.77, "poke"), (0.85, "aim"), (1.0, "smug")):
        fr = F("vault", u)

        def body(a_, kind=kind):
            dd = math.degrees(fwd(a_.yaw).to_2d().angle_signed((door_c - a_.hips_w).to_2d()))
            if kind == "watch":
                stand(a_, (0, dd * 0.6, 0), "hang", lean=-2, twist=dd * 0.3)
            elif kind == "smug":
                stand(a_, (2, dd * 0.75, 0), "hips", lean=-4, twist=dd * 0.3)
            else:
                stand(a_, (-6, 0, 0), "hang", lean=4)
                p = kp + V(0.03 * (u * 40 % 3 - 1), -0.01 if kind == "poke" else -0.09, 0.02)
                a_.hand("Right", p, pole=(-1.0, -0.4, -1.0), dir_world=V(0, 1, 0.2))
                fingers(a_.arm, 0.4)
            a_.plant(GZ, 0.1, 0.04)
        D.pose(fr, pv, 180.0, body)
        D.face(fr, **({"calm": 0.6} if kind != "smug" else {"smug": 1.0}))

    # ---------------------------------------------------------------- morning: drowsy, then the bite; the mug drops
    pmn = V(-0.3, 0.6, 0.0)
    ymn = yaw_to(pmn, HC["centre"])
    drop_u = 0.64
    for u, ph in ((0.0, 0.0), (0.42, 0.0), (0.55, 1.0), (0.62, 1.0), (0.75, 1.2), (1.0, 1.2)):
        fr = F("morning", u)
        st = {}

        def body(a_, ph=ph, st=st):
            stand(a_, (-12 - 6 * min(ph, 1), 0, 4), "hang", lean=6 + 8 * min(ph, 1))
            a_.plant(GZ, 0.11, 0.05)
            g = a_.W(0.3, -0.17, 0.2 + 0.05 * min(ph, 1))
            st["g"] = g
            if ph <= 1.0:
                a_.hand("Right", g, pole=(-1.0, -0.3, -1.0), dir_world=left(a_.yaw) + V(0, 0, -0.2))
            else:
                a_.hand("Right", a_.W(0.33, -0.2, 0.05), pole=(-1.0, -0.3, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.4))
            a_.hand("Left", a_.W(0.08, 0.2, -0.02), pole=(1.0, 0.5, -0.6), dir_world=V(0, 0, -1))
            fingers(a_.arm, 0.75 if ph <= 1 else 0.2)
        N.pose(fr, pmn, ymn, body)
        N.face(fr, **({"drowsy": 1.0} if ph == 0 else {"shock": 0.9}))
        if u == 0.55:
            rig["morning_face"] = N.head_world() + fwd(ymn) * 0.06
        if u <= drop_u:
            key_obj(rig["mug2"], fr, st["g"], grip_quat(V(0, 0, 1), left(ymn)))
    # the mug falls and tips over
    g0 = rig["mug2"].location.copy()
    fd0 = F("morning", drop_u)
    floor = V(g0.x + 0.05, g0.y - 0.02, 0.05)
    for dt, loc, rx in ((5, floor + V(0, 0, 0.02), 30), (7, floor + V(0, 0, 0.06), 60), (10, floor + V(0.04, 0, -0.01), 90), (40, floor + V(0.04, 0, -0.01), 90)):
        key_obj(rig["mug2"], fd0 + dt, loc, grip_quat(V(0, -math.sin(math.radians(rx)), math.cos(math.radians(rx))), left(ymn)))

    # ---------------------------------------------------------------- camera: on the ladder, aiming the camera
    lad = rig["ladder_stand"]
    yc = yaw_to(lad, rig["cam1_at"])
    for u, kind in ((0.0, "fix"), (0.3, "fix2"), (0.55, "fix"), (0.7, "back"), (1.0, "back")):
        fr = F("camera", u)

        def body(a_, kind=kind):
            spine(a_.arm, 4, 0, 0); legs_stand(a_.arm, 0.08)
            a_.plant(lad.z, 0.1, 0.0)
            c = rig["cam1_at"]
            if kind in ("fix", "fix2"):
                o = 0.03 if kind == "fix2" else 0.0
                a_.hand("Right", c + V(-0.06, 0.08 + o, 0.02), pole=(-1.0, -0.3, -1.0), dir_world=fwd(a_.yaw))
                a_.hand("Left", c + V(-0.1, -0.05, 0.12 - o), pole=(1.0, -0.3, -1.0), dir_world=fwd(a_.yaw))
                head(a_.arm, 14, 0, 0); fingers(a_.arm, 0.6)
            else:
                arms(a_, "hang"); head(a_.arm, 6, 0, 0)
                a_.hand("Right", a_.W(0.34, -0.15, 0.62), pole=(-1.0, -0.3, -1.0), dir_world=V(0, 0, 1))
                fingers(a_.arm, 0.9)
        D.pose(fr, lad, yc, body)
        D.face(fr, **({"strain": 0.3} if kind != "back" else {"smug": 1.0}))

    # ---------------------------------------------------------------- footage: shuffling in through the gate, arms out
    path = [V(0.02, -1.75, 0.0), V(0.0, -1.2, 0.0), V(-0.12, -0.7, 0.0), V(-0.3, -0.32, 0.0), V(-0.34, -0.12, 0.0)]
    nk = 9
    lens_ = [0.0]
    for a_, b_ in zip(path, path[1:]):
        lens_.append(lens_[-1] + (b_ - a_).length)
    L = lens_[-1]

    def at(dist):
        for i in range(len(path) - 1):
            if dist <= lens_[i + 1] or i == len(path) - 2:
                k = (dist - lens_[i]) / max(1e-6, lens_[i + 1] - lens_[i])
                return path[i].lerp(path[i + 1], min(1, k)), (path[i + 1] - path[i])
    for k in range(nk + 1):
        u = 0.82 * k / nk
        fr = F("footage", u)
        p, d = at(L * k / nk)
        yaw = math.degrees(math.atan2(d.x, -d.y)) if k < nk else yaw_to(p, HD["centre"])
        lead = "Left" if k % 2 == 0 else "Right"

        def body(a_, lead=lead):
            legs_stand(a_.arm, 0.06)
            spine(a_.arm, 4, 0, 0)
            for side, sg in (("Left", 1), ("Right", -1)):
                st_ = 0.12 if side == lead else -0.1
                q = Vector((a_.hips_w.x, a_.hips_w.y, GZ + 0.085)) + fwd(a_.yaw) * st_ + left(a_.yaw) * sg * 0.1
                a_.foot(side, q, (0, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))
            arms(a_, "zombie")
            head(a_.arm, -6, 0, 10)
        N.pose(fr, p, yaw, body, drop=0.03)
        N.face(fr, sleep=1.0)
    # reaching for the tomato at the end of the shot
    for u, kind in ((0.92, "reach"), (1.0, "grab")):
        fr = F("footage", u)

        def body(a_, kind=kind):
            legs_stand(a_.arm, 0.06); a_.plant(GZ, 0.1, 0.04)
            spine(a_.arm, 12, 0, 0)
            a_.hand("Right", a_.W(0.6, -0.17, 0.48), pole=(-0.6, 0.0, -1.0), dir_world=fwd(a_.yaw) + Vector((0, 0, -0.9)))
            a_.hand("Left", HD["centre"] + V(0.05 if kind == "grab" else 0.1, -0.04, 0.04), pole=(1.0, 0.2, -1.0),
                    dir_world=HD["centre"] - a_.W(0.1, 0.2, 0.4))
            fingers(a_.arm, 0.85 if kind == "grab" else 0.3)
            head(a_.arm, -10, 0, 8)
        N.pose(fr, path[-1], yaw_to(path[-1], HD["centre"]), body, drop=0.03)
        N.face(fr, sleep=1.0)

    # ---------------------------------------------------------------- you: the bite on CAM 2
    pd = path[-1]
    yd = 0.5 * (yaw_to(pd, HD["centre"]) + yaw_to(pd, rig["cam2_eye"]))     # turned a little towards CAM 2
    pivd, restd, cend = HD["pivot"], HD["pivot_rest"], HD["centre"]
    key_obj(pivd, 1, restd)
    key_obj(pivd, F("footage", 0.99), restd)
    for u, kind, chew in ((0.0, "hold", 0), (0.12, "mouth", 0), (0.22, "mouth", 1), (0.32, "mouth", 0), (0.42, "mouth", 1), (0.52, "mouth", 0),
                          (0.62, "mouth", 1), (0.72, "mouth", 0), (0.82, "mouth", 1), (1.0, "mouth", 0)):
        fr = F("you", u)
        st = {}

        def body(a_, kind=kind, st=st):
            legs_stand(a_.arm, 0.06); a_.plant(GZ, 0.1, 0.04)
            spine(a_.arm, 6, 0, 0)
            head(a_.arm, -4, 0, 8)
            m_ = a_.head_world() + fwd(a_.yaw) * 0.11 + left(a_.yaw) * -0.03 + Vector((0, 0, -0.08))
            hold = cend + V(0.05, -0.01, 0.0) if kind == "hold" else m_ + fwd(a_.yaw) * 0.03 + V(0, 0, -0.01)
            st["hold"] = hold
            a_.hand("Left", hold + V(0, 0, -0.04), pole=(1.0, -0.2, -1.0), dir_world=V(0, 0, 1) + fwd(a_.yaw) * 0.6)
            a_.hand("Right", a_.W(0.6, -0.17, 0.48), pole=(-0.6, 0.0, -1.0), dir_world=fwd(a_.yaw) + Vector((0, 0, -0.9)))
            fingers(a_.arm, 0.85)
            st["face"] = a_.head_world() + fwd(a_.yaw) * 0.05
        N.pose(fr, pd, yd, body, drop=0.03)
        N.face(fr, sleep=1.0, chew=0.9 * chew)
        key_obj(pivd, fr, st["hold"] + (restd - cend))
        if u == 0.12:
            rig["you_face"] = st["face"] + V(0, 0, 0.02)
    rig["swap"](HD, F("you", 0.2))

    # ---------------------------------------------------------------- gag: the footage, then your pocket
    seat = rig["seat"]
    yg2 = 180.0
    pt = rig["pocket_tomato"]
    held = rig["held_tomato"]
    for u, kind in ((0.0, "watch"), (0.28, "watch"), (0.38, "down"), (0.5, "reach"), (0.6, "pull"), (0.72, "up"), (0.86, "stare"), (1.0, "stare")):
        fr = F("gag", u)
        st = {}

        def body(a_, kind=kind, st=st):
            for side, sg in (("Left", 1), ("Right", -1)):
                p = a_.hips_w + fwd(a_.yaw) * 0.45 + left(a_.yaw) * sg * 0.13
                a_.foot(side, Vector((p.x, p.y, 0.105)), (0, -1, -0.25), pole=(sg * 0.1, -1.0, 0.8))
            spine(a_.arm, 10 if kind == "watch" else 4, 0, 0)
            bpy.context.view_layer.update()
            pw = pt.matrix_world.translation.copy()
            st["pocket"] = pw
            tbl = rig["table_top"]
            a_.hand("Left", a_.W(0.36, 0.17, tbl + 0.04 - a_.hips_w.z), pole=(1.0, -0.2, -1.0), dir_world=fwd(a_.yaw))
            if kind == "watch":
                a_.hand("Right", a_.W(0.36, -0.17, tbl + 0.04 - a_.hips_w.z), pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw)); head(a_.arm, -14, 0, 0)
            elif kind == "down":
                a_.hand("Right", a_.W(0.34, -0.17, tbl + 0.04 - a_.hips_w.z), pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw)); head(a_.arm, -34, 6, 0)
            elif kind in ("reach", "pull"):
                h_ = pw + V(0, 0, 0.03 if kind == "reach" else 0.06) + fwd(a_.yaw) * (0.02 if kind == "reach" else 0.07)
                st["h"] = h_
                a_.hand("Right", h_, pole=(-1.0, -0.6, -0.5), dir_world=V(0, 0, -1) if kind == "reach" else V(0, 0, 1))
                head(a_.arm, -36, 8, 0)
            else:
                h_ = a_.W(0.38, -0.09, 0.3)
                st["h"] = h_
                a_.hand("Right", h_ + V(0, 0, -0.04), pole=(-1.0, -0.5, -0.6), dir_world=V(0, 0, 1) + fwd(a_.yaw) * 0.3)
                head(a_.arm, -12 if kind == "up" else -9, 0, 4)
            fingers(a_.arm, 0.8 if kind in ("pull", "up", "stare") else 0.4)
        N.pose(fr, seat, yg2, body, seated=True)
        expr = {"watch": {"shock": 1.0}, "down": {"baffled": 0.7}, "reach": {"baffled": 0.8}, "pull": {"baffled": 0.9},
                "up": {"shock": 1.0}, "stare": {"shock": 0.8, "baffled": 0.4}}[kind]
        N.face(fr, **expr)
        if kind in ("pull", "up", "stare"):
            key_obj(held, fr, st["h"] + V(0, 0, 0.035))
        if u == 0.0:
            bpy.context.view_layer.update()
            rig["gag_face"] = N.head_world() + fwd(yg2) * 0.06
    rig["pull_frame"] = F("gag", 0.6)
