"""What everyone does in each shot, and a camera per shot. Positions are in the street's world space
(see house.py and street.py: your front wall at y = -13 facing +Y, the street along X at y = 0)."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, arms_hang, legs_stand
import house as HS
import street as ST
import fort as FT
from timeline import FPS, SHOTS, SHOT, END, f

FL = HS.FL


# ============================================================================= timing / maths
def F(name, u):
    t0, t1, _ = SHOT[name]
    a, b = f(t0), f(t1) - 1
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
    """Piecewise through [(u, value)] (Vector or float), eased between keys."""
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, a), (u1, b) in zip(pts, pts[1:]):
        if u <= u1:
            k = ease((u - u0) / max(1e-6, u1 - u0))
            return a.lerp(b, k) if isinstance(a, Vector) else a + (b - a) * k
    return pts[-1][1]


def polyline(pts):
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)

    def at(dist):
        dist = max(0.0, min(L[-1], dist))
        for i in range(len(pts) - 1):
            if dist <= L[i + 1] or i == len(pts) - 2:
                k = (dist - L[i]) / max(1e-6, L[i + 1] - L[i])
                return pts[i].lerp(pts[i + 1], k), (pts[i + 1] - pts[i]).normalized()
    return at, L[-1]


# ============================================================================= cameras
def cam_plan(rig):
    """name -> (lens or fn(u), fn(u) -> (loc, look[, focus point]), fstop, shake)."""
    you_face = rig.get("tv_face", V(-2.45, -16.45, 1.6))
    shut_face = rig.get("shut_face", V(-3.5, -13.95, 1.62))
    fr_face = rig.get("fridge_face", V(-5.25, -20.5, 1.62))
    slip_face = rig.get("slip_face", V(3.3, -5.3, 1.62))
    stair_face = rig.get("stair_face", V(1.25, -15.6, 2.85))
    rope_at = rig.get("rope_at", lambda u: V(2.4, -8.0, 1.0))
    flue = rig["flue_top"]
    lady = rig.get("lady_see", V(0.1, -9.8, 1.4))

    def knock(u):
        if u < 0.5:
            return lerp((-0.42, -18.35, 1.5), (-0.38, -18.0, 1.5), u), V(0.25, -13.2, 1.55)
        c = stair_face + V(-0.25, 0.85, -0.08)
        return lerp(c, c + V(0.02, -0.08, 0.0), (u - 0.5) * 2), stair_face + V(0, 0, -0.02), stair_face

    see_end = lady + V(0.22, 1.75, 0.42)

    def street(u):
        k = ease(u)
        # the feed swings round and climbs: the mail carrier big at the mailbox, the jogger down the middle of the
        # road, the mower beyond, all in frame
        loc = seg(u, [(0.0, see_end), (0.35, V(2.4, -7.6, 4.0)), (1.0, V(3.2, -8.6, 5.4))])
        look = seg(u, [(0.0, lady + V(0, 0, -0.08)), (0.12, lady + V(0, 0, -0.12)), (0.45, V(1.9, 3.0, 0.3)), (1.0, V(1.6, 4.4, 0.2))])
        return loc, look
    return {
        "tv": (24, lambda u: (lerp((-1.15, -16.02, 1.86), (-1.32, -16.04, 1.82), u), V(-5.77, -16.12, 1.42), V(-5.77, -16.1, 1.62)), 2.8, 0.06),
        "shut": (22, lambda u: (lerp((-2.05, -15.3, 1.74), (-2.15, -15.2, 1.72), u), V(-3.75, -13.3, 1.72), V(-3.6, -13.4, 1.72)), 4.0, 0.08),
        "boards": (19, lambda u: (lerp((1.6, 2.2, 2.0), (1.4, 1.6, 2.05), u), V(-0.6, -13.0, 3.2)), None, 0.06),
        "fridge": (17, lambda u: (lerp((-5.22, -19.26, 1.84), (-5.22, -19.28, 1.84), u), V(-5.22, -20.6, 1.5), fr_face), 2.8, 0.0),
        "rope": (26, lambda u: (rope_at(u) + V(3.0, 2.9, 0.45), rope_at(u) + V(0.0, 0.25, 0.2)), None, 0.1),
        "slip": (42, lambda u: (lerp(slip_face + V(0.18, 0.78, -0.02), slip_face + V(0.15, 0.68, -0.02), ease(u)), slip_face + V(0, 0, -0.03), slip_face), 2.8, 0.07),
        "tunnel": (19, lambda u: (lerp((12.6, -2.6, 5.4), (12.2, -3.2, 5.1), u), V(4.6, -11.0, 0.9)), None, 0.04),
        "foil": (16, lambda u: (lerp((2.5, 5.6, 2.0), (2.5, 5.0, 2.05), u), V(2.5, -14.0, 3.9)), None, 0.04),
        "spikes": (20, lambda u: (lerp((1.9, -9.4, 2.55), (1.85, -9.5, 2.5), u), V(-0.8, -12.4, 5.7)), None, 0.05),
        "flood": (20, lambda u: (lerp((-1.6, 3.0, 1.5), (-1.55, 2.6, 1.5), u), V(0.6, -13.0, 3.3)), None, 0.05),
        "sirens": (26, lambda u: (lerp((5.6, -5.2, 6.2), (5.4, -5.4, 6.25), u), V(0.4, -18.0, 8.7)), None, 0.05),
        "knock": (20, knock, None, 0.05),
        "drone": (30, lambda u: (lerp((-3.0, -16.9, 9.3), (-3.1, -17.0, 9.55), u), seg(u, [(a_, p_ + V(0, 0, 0.05)) for a_, p_ in rig["drone_up"]]) * 0.75 + V(-6.3, -20.0, 10.0) * 0.25), None, 0.05),
        "see": (18, lambda u: (lerp(V(1.05, -6.1, 3.45), see_end, ease(min(1.0, u * 1.15))), lady + V(0, 0, -0.35 + 0.27 * ease(u))), None, 0.12),
        "street": (18, street, None, 0.12),
        "house": (lambda u: 17.0 + 6.0 * ease(u), lambda u: (lerp((0.3, 9.6, 1.6), (0.3, 9.2, 1.7), ease(u)), V(-0.5, -13.0, 3.7)), None, 0.05),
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
        cd.clip_start = 0.01; cd.clip_end = 800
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
        self.ground = V(loc).z if not seated else FL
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

    def plant(self, spread=0.12, stagger=0.06, out=0.0, lead=None, stride=0.0, lift=0.0):
        """Both feet on the ground under the hips; with lead ("Left"/"Right") one foot is stride/2 ahead
        and the other stride/2 behind (lift raises the trailing heel)."""
        for side, sg, st in (("Left", 1, stagger), ("Right", -1, -stagger)):
            if lead is not None:
                st = stride / 2 if side == lead else -stride / 2
            z = self.ground + 0.085 + (lift if (lead is not None and side != lead) else 0.0)
            p = Vector((self.hips_w.x, self.hips_w.y, z)) + fwd(self.yaw) * st + left(self.yaw) * sg * spread
            self.foot(side, p, (sg * out, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))

    def head_world(self):
        bpy.context.view_layer.update()
        m = self.arm.matrix_world @ self.arm.pose.bones["mixamorig:Head"].matrix
        return m.translation

    def face_world(self):
        return self.head_world() + fwd(self.yaw) * 0.07 + V(0, 0, 0.07)


def arms(a, kind):
    if kind == "hang":
        arms_hang(a.arm, 0.0); fingers(a.arm, 0.45)
    elif kind == "feel":            # blind: both hands out in front, feeling the air
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.55, sg * 0.2, 0.42), pole=(sg * 0.8, 0.0, -1.0), dir_world=fwd(a.yaw) + Vector((0, 0, -0.2)))
        fingers(a.arm, 0.2)
    elif kind == "jog":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.2, sg * 0.2, 0.2), pole=(sg * 0.6, -0.8, -0.6), dir_world=fwd(a.yaw) * 0.6 + V(0, 0, 0.6))
        fingers(a.arm, 0.7)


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


def walk(a, shot, pts, u0, u1, n, body_fn, face=None, drop=0.02, stride=0.4, lift=0.04, yaw_fn=None):
    """n+1 poses along the polyline pts between shot fractions u0 and u1, leading with alternate feet."""
    at, L = polyline(pts)
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        p, d = at(L * k / n)
        yaw = math.degrees(math.atan2(d.x, -d.y)) if yaw_fn is None else yaw_fn(k, p, d)
        lead = "Left" if k % 2 == 0 else "Right"

        def body(a_, lead=lead, k=k):
            legs_stand(a_.arm, 0.05)
            a_.plant(0.1, lead=lead, stride=stride, lift=lift)
            body_fn(a_, k)
        a.pose(F(shot, u), p, yaw, body, drop=drop)
        if face:
            a.face(F(shot, u), **face)


# ============================================================================= performance
def perform(rig):
    Y, L, Mc, J, Mw = rig["you"], rig["lady"], rig["mail"], rig["jog"], rig["mow"]

    # ---------------------------------------------------------------- tv: on the sofa, the late movie
    seat = rig["seat"]
    ys = -90.0
    for u, lean, expr in ((0.0, -6, {"calm": 0.6}), (0.5, -2, {"dread": 0.5}), (1.0, 6, {"dread": 1.0})):
        fr = F("tv", u)

        def body(a_, lean=lean):
            for side, sg in (("Left", 1), ("Right", -1)):
                p = a_.hips_w + fwd(a_.yaw) * 0.46 + left(a_.yaw) * sg * 0.14
                a_.foot(side, Vector((p.x, p.y, FL + 0.1)), (0, -1, -0.25), pole=(sg * 0.1, -1.0, 0.8))
            spine(a_.arm, lean, 0, 0)
            head(a_.arm, -2, 0, 0)
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, a_.W(0.34, sg * 0.15, 0.02), pole=(sg * 1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.3))
            fingers(a_.arm, 0.55)
        Y.pose(fr, seat, ys, body, seated=True)
        Y.face(fr, **expr)
        if u == 0.5:
            rig["tv_face"] = Y.face_world()

    # ---------------------------------------------------------------- shut: a shadow on the curtain, curtains yanked shut
    ps = V(-3.52, -13.98, 0.5)
    open_w, cy = rig["curtain_edges"]
    keys = [(0.0, "watch"), (0.22, "watch"), (0.3, "flinch"), (0.42, "reach"), (0.52, "yank"), (0.6, "shut"), (0.8, "shut"), (1.0, "shut")]
    for u, kind in keys:
        fr = F("shut", u)

        def body(a_, kind=kind):
            legs_stand(a_.arm, 0.06); a_.plant(0.11, 0.05)
            if kind == "watch":
                spine(a_.arm, 2, 0, 0); head(a_.arm, 4, 8, 0); arms(a_, "hang")
            elif kind == "flinch":
                spine(a_.arm, -6, -6, 0); head(a_.arm, 2, 14, -4); arms(a_, "hang")
                a_.hand("Left", a_.W(0.18, 0.2, 0.3), pole=(1.0, -0.3, -0.8), dir_world=V(0, 0, 1))
            else:
                if kind == "reach":
                    lx, rx = open_w
                    spine(a_.arm, 6, 0, 0); head(a_.arm, 2, 0, 0)
                elif kind == "yank":
                    lx, rx = ps.x - 0.06, ps.x + 0.06
                    spine(a_.arm, 10, 0, 0); head(a_.arm, -8, 0, 0)
                else:
                    lx, rx = ps.x - 0.05, ps.x + 0.05
                    spine(a_.arm, 14, 0, 0); head(a_.arm, -18, -6, 6)
                for side, x in (("Left", lx), ("Right", rx)):
                    sg = 1 if side == "Left" else -1
                    a_.hand(side, V(x, cy - 0.06, 1.72), pole=(sg * 1.0, 0.0, -1.0), dir_world=V(0, 1, 0.2))
                fingers(a_.arm, 0.9)
        Y.pose(fr, ps, 180.0, body)
        Y.face(fr, **{"watch": {"dread": 0.8}, "flinch": {"scared": 1.0}, "reach": {"scared": 1.0},
                      "yank": {"squeeze": 1.0}, "shut": {"squeeze": 1.0}}[kind])
        if u == 0.3:
            rig["shut_face"] = Y.face_world()

    # the lady passes outside, between the street light and the window (only her shadow is seen)
    lp = [V(-7.4, -11.75, 0.0), V(-0.6, -11.7, 0.0)]
    walk(L, "shut", lp, 0.0, 1.0, 9, lambda a_, k: (spine(a_.arm, 4, 0, 0), arms(a_, "feel"), head(a_.arm, 4, 0, 0)),
         {"calm": 0.6}, stride=0.42)

    # ---------------------------------------------------------------- boards: hammering outside the living-room window
    ham = rig["hammer"]
    pb = V(-3.35, -12.38, 0.0)
    board = V(-3.35, HS.YF + 0.11, 1.95)
    for i, u in enumerate([k / 10 for k in range(11)]):
        fr = F("boards", u)
        up = i % 2 == 0
        st = {}

        def body(a_, up=up, st=st):
            stand(a_, (12, 0, 0), "hang", lean=-6 if up else 2)
            a_.plant(0.13, 0.05)
            a_.hand("Left", board + V(0.3, 0.02, -0.05), pole=(1.0, -0.6, -0.3), dir_world=V(0, -1, 0.2))
            g = a_.W(0.12, -0.3, 0.92) if up else board + V(-0.14, 0.13, -0.08)
            st["g"] = g
            a_.hand("Right", g, pole=(-1.0, -0.4, -0.8), dir_world=(V(0, 0.2, 1) if up else V(0, -1, -0.1)))
            fingers(a_.arm, 0.9)
        Y.pose(fr, pb, 0.0, body)
        Y.face(fr, strain=0.7) if "strain" in rig["expr"] else Y.face(fr, dread=0.4)
        ax = V(0, 0.4, 1).normalized() if up else V(0, -1, 0.15).normalized()
        key_obj(ham, fr, st["g"], grip_quat(ax, V(-1, 0, 0)))

    # ---------------------------------------------------------------- fridge: the door opens on one jar of pickles
    hinge = rig["fridge"]["hinge"]
    x0, x1 = HS.FRIDGE[0], HS.FRIDGE[1]
    pf = V(-5.22, -20.58, 0.5)
    w = x1 - x0
    hp = hinge.location.copy()

    def handle_at(ang):
        a = math.radians(ang)
        loc = V(w - 0.055, -0.085, 1.2)
        return hp + V(loc.x * math.cos(a) - loc.y * math.sin(a), loc.x * math.sin(a) + loc.y * math.cos(a), loc.z)
    door = [(0.0, 0.0), (0.12, -40.0), (0.24, -98.0), (0.3, -104.0)]
    for u, ang in door:
        hinge.rotation_euler = (0, 0, math.radians(ang)); hinge.keyframe_insert("rotation_euler", frame=F("fridge", u))
    for u, kind in ((0.0, "pull"), (0.12, "pull"), (0.24, "pull"), (0.36, "look"), (0.62, "slump"), (1.0, "slump")):
        fr = F("fridge", u)
        ang = {0.0: 0.0, 0.12: -40.0, 0.24: -98.0}.get(u, -104.0)

        def body(a_, kind=kind, ang=ang):
            legs_stand(a_.arm, 0.06); a_.plant(0.11, 0.04)
            if kind == "pull":
                spine(a_.arm, 4, 6, 0); head(a_.arm, -2, 0, 0)
                a_.hand("Right", handle_at(ang), pole=(-1.0, -0.4, -1.0), dir_world=V(0, 0, -1))
                a_.hand("Left", a_.W(0.04, 0.2, 0.0), pole=(1.0, 0.6, -0.4), dir_world=V(0, 0, -1))
                fingers(a_.arm, 0.8)
            else:
                spine(a_.arm, 14 if kind == "look" else 20, 0, 0)
                head(a_.arm, -10 if kind == "look" else -16, 0, 0 if kind == "look" else 8)
                a_.hand("Left", handle_at(-104.0) + V(0.02, 0.06, 0.15), pole=(1.0, -0.2, -1.0), dir_world=V(0, 0, 1))
                a_.hand("Right", a_.W(0.08, -0.2, -0.02), pole=(-1.0, 0.6, -0.4), dir_world=V(0, 0, -1))
                fingers(a_.arm, 0.6)
        Y.pose(fr, pf, 180.0, body)
        Y.face(fr, **({"calm": 0.6} if kind == "pull" else {"dread": 0.6, "worry": 0.8} if "worry" in rig["expr"] else {"dread": 0.9}))
        if u == 0.36:
            rig["fridge_face"] = Y.face_world()

    # ---------------------------------------------------------------- rope: blindfolded, along the rope to the mailbox
    rpts = rig["rope_pts"]

    def rope_point(t):                    # t along the rope 0..1
        i = min(len(rpts) - 2, int(t * (len(rpts) - 1)))
        k = t * (len(rpts) - 1) - i
        return rpts[i].lerp(rpts[i + 1], k)
    rd = (rpts[-1] - rpts[0]); rd.z = 0; rd.normalize()
    rl = V(-rd.y, rd.x, 0)                # left of the rope's direction
    t0r, t1r = 0.4, 0.86
    nr = 9

    def path_pt(t):
        p = rope_point(t) + rl * 0.34
        return V(p.x, p.y, 0.0)
    rope_keys = []
    for k in range(nr + 1):
        u = k / nr
        t = t0r + (t1r - t0r) * u
        p = path_pt(t)
        yaw = math.degrees(math.atan2(rd.x, -rd.y))
        lead = "Left" if k % 2 == 0 else "Right"
        rp = rope_point(min(1.0, t + 0.06))

        def body(a_, lead=lead, rp=rp, k=k):
            legs_stand(a_.arm, 0.05)
            a_.plant(0.1, lead=lead, stride=0.36, lift=0.05)
            spine(a_.arm, 6, 0, 0); head(a_.arm, 10, -6 + 4 * (k % 2), 4)
            a_.hand("Right", rp + V(0, 0, 0.03), pole=(-1.0, -0.2, -0.8), dir_world=rd + V(0, 0, -0.4))
            a_.hand("Left", a_.W(0.58, 0.16, 0.44 + 0.04 * (k % 2)), pole=(0.8, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.2))
            fingers(a_.arm, 0.55)
        Y.pose(F("rope", u), p, yaw, body, drop=0.03)
        Y.face(F("rope", u), dread=0.7)
        rope_keys.append((u, p))

    def rope_at(u):
        for (ua, pa), (ub, pb_) in zip(rope_keys, rope_keys[1:]):
            if u <= ub:
                return pa.lerp(pb_, (u - ua) / max(1e-6, ub - ua)) + V(0, 0, 1.0)
        return rope_keys[-1][1] + V(0, 0, 1.0)
    rig["rope_at"] = rope_at

    # ---------------------------------------------------------------- slip: at the mailbox, the blindfold slides off one eye
    bag = rig["bag"]
    psl = V(3.32, -5.32, 0.0)
    piv = Y.data["blind_pivot"]
    piv.rotation_mode = "QUATERNION"
    base = piv.matrix_basis.copy()

    def slip(fr, amt):
        P = Matrix.Translation((0.075, 0.0, 0.0))                # your left temple, in the band's frame
        R = Euler((math.radians(-4 * amt), math.radians(24 * amt), 0.0)).to_matrix().to_4x4()
        piv.matrix_basis = base @ Matrix.Translation((0, 0, -0.004 * amt)) @ P @ R @ P.inverted()
        piv.keyframe_insert("location", frame=fr); piv.keyframe_insert("rotation_quaternion", frame=fr)
    slip(1, 0.0)
    for u, amt in ((0.0, 0.0), (0.18, 0.0), (0.3, 0.55), (0.36, 1.0), (1.0, 1.0)):
        slip(F("slip", u), amt)
    slip(F("slip", 1.0) + 1, 0.0)
    for u, kind in ((0.0, "hold"), (0.2, "hold"), (0.34, "see"), (0.48, "see"), (0.58, "clap"), (0.8, "clap"), (1.0, "clap")):
        fr = F("slip", u)
        st = {}

        def body(a_, kind=kind, st=st):
            legs_stand(a_.arm, 0.06); a_.plant(0.11, 0.05)
            g = a_.W(0.16, 0.24, 0.12)
            st["bag"] = g
            a_.hand("Left", g, pole=(1.0, 0.2, -0.6), dir_world=fwd(a_.yaw) * 0.3 + V(0, 0, -1))
            if kind == "hold":
                spine(a_.arm, 2, 0, 0); head(a_.arm, 6, 0, 0)
                a_.hand("Right", ST.MAILBOX + V(-0.08, -0.06, 0.95), pole=(-1.0, -0.3, -0.8), dir_world=V(0, 0, -1))
            elif kind == "see":
                spine(a_.arm, -4, 0, 0); head(a_.arm, 4, 4, 0)
                a_.hand("Right", a_.W(0.3, -0.25, 0.3), pole=(-1.0, -0.3, -0.8), dir_world=V(0, 0, 1))
            else:
                spine(a_.arm, 8, 0, 0); head(a_.arm, -6, -3, 0)
                fw = a_.head_world()
                eye = fw + fwd(a_.yaw) * 0.11 - left(a_.yaw) * 0.035 + V(0, 0, 0.07)
                a_.hand("Right", eye + fwd(a_.yaw) * 0.03, pole=(-1.0, -0.25, -0.8), dir_world=V(0, 0, 1) + left(a_.yaw) * 0.25)
            fingers(a_.arm, 0.5 if kind != "clap" else 0.15)
        Y.pose(fr, psl, 180.0, body)
        Y.face(fr, **{"hold": {"calm": 0.5}, "see": {"scared": 1.0}, "clap": {"wince_r": 1.0, "scared": 0.4}}[kind])
        if u == 0.34:
            rig["slip_face"] = Y.face_world()
        key_obj(bag, fr, st["bag"] + V(0, 0, -0.2), Euler((0, 0, math.radians(180))).to_quaternion())

    # ---------------------------------------------------------------- knock: frozen on the stairs
    s_ = HS.STAIR
    k_ = 4
    pst = V((s_["x0"] + s_["x1"]) / 2 + 0.05, s_["y0"] - s_["run"] * (k_ + 0.45), FL + s_["rise"] * (k_ + 1))
    for u, kind in ((0.0, "hold"), (0.48, "hold"), (0.52, "flinch"), (0.62, "hold2"), (0.66, "flinch"), (1.0, "hold2")):
        fr = F("knock", u)

        def body(a_, kind=kind):
            legs_stand(a_.arm, 0.06)
            for side, sg in (("Left", 1), ("Right", -1)):
                p = Vector((a_.hips_w.x, a_.hips_w.y, pst.z + 0.085)) + left(a_.yaw) * sg * 0.11 + fwd(a_.yaw) * (0.02 if side == "Left" else -0.04)
                a_.foot(side, p, (0, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))
            spine(a_.arm, -8 if kind == "flinch" else 2, 0, 0)
            head(a_.arm, -4 if kind != "flinch" else 4, 0, 0)
            a_.hand("Right", V(s_["x0"] + 0.035, a_.hips_w.y + 0.05, pst.z + 0.98), pole=(-1.0, 0.0, -1.0), dir_world=V(0, 1, -0.4))
            a_.hand("Left", a_.W(0.2, 0.12, 0.38 if kind == "flinch" else 0.28), pole=(1.0, -0.4, -0.8), dir_world=V(0, 0, 1))
            fingers(a_.arm, 0.9)
        Y.pose(fr, pst, 180.0, body, drop=0.02)
        Y.face(fr, **({"scared": 1.0} if kind == "flinch" else {"dread": 1.0}))
        if u == 0.48:
            rig["stair_face"] = Y.face_world()

    # ---------------------------------------------------------------- see: the lady at your door turns to the drone
    env = rig["envelope"]
    pl = V(0.12, -9.75, 0.0)
    for u, yaw, look in ((0.0, 2.0, 2), (0.3, 2.0, 4), (0.62, 165.0, 22), (1.0, 172.0, 30)):
        fr = F("see", u)
        st = {}

        def body(a_, look=look, st=st):
            stand(a_, (look, 0, 0), "hang", lean=-2)
            a_.plant(0.1, 0.04)
            g = a_.W(0.24, -0.16, 0.12)
            st["g"] = g
            a_.hand("Right", g, pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.6))
            fingers(a_.arm, 0.7)
        L.pose(fr, pl, yaw, body)
        L.face(fr, calm=0.8)
        key_obj(env, fr, st["g"] + V(0, 0, -0.03), grip_quat(fwd(yaw), V(0, 0, 1)))
        if u == 0.0:
            rig["lady_see"] = L.head_world()
    # she stays put, face up to the drone, while the feed pulls away at the start of "street"
    for fr in (F("street", 0.0), F("street", 0.35), F("street", 1.0)):
        st = {}

        def body(a_, st=st):
            stand(a_, (30, 0, 0), "hang", lean=-2)
            a_.plant(0.1, 0.04)
            g = a_.W(0.24, -0.16, 0.12)
            st["g"] = g
            a_.hand("Right", g, pole=(-1.0, -0.2, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.6))
            fingers(a_.arm, 0.7)
        L.pose(fr, pl, 172.0, body)
        L.face(fr, calm=0.8)
        key_obj(env, fr, st["g"] + V(0, 0, -0.03), grip_quat(fwd(172.0), V(0, 0, 1)))

    # ---------------------------------------------------------------- street: the neighbours, every one blindfolded
    # mail carrier at your mailbox, feeling for it
    mb = ST.MAILBOX
    pm = mb + V(-0.05, 0.62, ST.ROAD_Z)
    for u, kind in ((0.0, "feel"), (0.3, "feel2"), (0.55, "touch"), (1.0, "touch")):
        fr = F("street", u)

        def body(a_, kind=kind):
            stand(a_, (24, 0, 4), "hang", lean=4)          # face tipped up, blindfold to the drone
            a_.plant(0.12, 0.05)
            if kind == "touch":
                a_.hand("Right", mb + V(0.04, 0.18, 1.05), pole=(-1.0, 0.0, -1.0), dir_world=V(0, -1, -0.3))
                a_.hand("Left", mb + V(-0.12, 0.2, 1.1), pole=(1.0, 0.0, -1.0), dir_world=V(0, -1, -0.3))
            else:
                o = 0.06 if kind == "feel2" else -0.06
                for side, sg in (("Left", 1), ("Right", -1)):
                    a_.hand(side, a_.W(0.55, sg * 0.2 + o, 0.45), pole=(sg * 0.8, 0.0, -1.0), dir_world=fwd(a_.yaw))
            fingers(a_.arm, 0.25)
        Mc.pose(fr, pm, 0.0, body)
        Mc.face(fr, calm=0.6)
    # jogger down the middle of the road, arms out
    jp = [V(-6.5, 2.0, ST.ROAD_Z), V(4.5, 2.0, ST.ROAD_Z)]
    walk(J, "street", jp, 0.0, 1.0, 10, lambda a_, k: (spine(a_.arm, 8, 0, 0), arms(a_, "feel"), head(a_.arm, 6, 0, 0)),
         {"calm": 0.4}, drop=0.06, stride=0.9, lift=0.12)
    # mower man, mowing a crooked stripe on the lawn across the street
    mow = rig["mower"]
    mpath = [V(-6.0, 9.4, 0.0), V(-4.6, 9.0, 0.0), V(-3.2, 9.7, 0.0), V(-1.9, 9.2, 0.0)]

    def mow_body(a_, k):
        spine(a_.arm, 10, 0, 0); head(a_.arm, 6, 0, 0)
        for side, sg in (("Left", 1), ("Right", -1)):
            a_.hand(side, a_.W(0.5, sg * 0.2, 0.0), pole=(sg * 1.0, 0.0, -1.0), dir_world=fwd(a_.yaw) + V(0, 0, -0.5))
        fingers(a_.arm, 0.95)
        h = a_.W(0.5, 0.0, 0.0)
        th = math.radians(a_.yaw)
        o = h + fwd(a_.yaw) * 0.86
        key_obj(mow, a_.cur_frame, V(o.x, o.y, 0.0), Euler((0, 0, th)).to_quaternion())
    Mw.cur_frame = 0
    at, Lm = polyline(mpath)
    for k in range(9):
        u = k / 8
        p, d = at(Lm * k / 8)
        yaw = math.degrees(math.atan2(d.x, -d.y))
        lead = "Left" if k % 2 == 0 else "Right"
        fr = F("street", u)
        Mw.cur_frame = fr

        def body(a_, lead=lead, k=k):
            legs_stand(a_.arm, 0.05)
            a_.plant(0.1, lead=lead, stride=0.45, lift=0.04)
            mow_body(a_, k)
        Mw.pose(fr, p, yaw, body, drop=0.04)
        Mw.face(fr, calm=0.5)

    # ---------------------------------------------------------------- house: the lady walks home, the jogger runs past
    lw = [V(0.12, -6.7, 0.0), V(0.15, -4.25, 0.0), V(0.2, -3.3, ST.ROAD_Z)]
    walk(L, "house", lw, 0.0, 1.0, 9, lambda a_, k: (spine(a_.arm, 4, 0, 0), arms(a_, "feel"), head(a_.arm, 4, 2 * (k % 2) - 1, 0)),
         {"calm": 0.6}, stride=0.38)
    jp2 = [V(-6.5, ST.WALK_Y - 0.7, 0.0), V(4.5, ST.WALK_Y - 0.7, 0.0)]
    # off to the right of the frame until she runs in (keeps her from sliding back across the shot after the cut)
    walk(J, "house", [V(-7.5, ST.WALK_Y - 0.7, 0.0), V(-6.6, ST.WALK_Y - 0.7, 0.0)], 0.0, 0.2, 1,
         lambda a_, k: (spine(a_.arm, 8, 0, 0), arms(a_, "feel"), head(a_.arm, 6, 0, 0)), {"calm": 0.4}, drop=0.06, stride=0.95, lift=0.12)
    walk(J, "house", jp2, 0.22, 1.0, 9, lambda a_, k: (spine(a_.arm, 8, 0, 0), arms(a_, "feel"), head(a_.arm, 6, 0, 0)),
         {"calm": 0.4}, drop=0.06, stride=0.95, lift=0.12)
    mw2 = [mb + V(0.4, 0.75, ST.ROAD_Z), mb + V(4.0, 0.8, ST.ROAD_Z)]
    walk(Mc, "house", mw2, 0.0, 1.0, 9, lambda a_, k: (spine(a_.arm, 4, 0, 0), arms(a_, "feel"), head(a_.arm, 4, 0, 0)),
         {"calm": 0.5}, stride=0.42)
