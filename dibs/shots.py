"""The cast, what they do in each shot, and a moving camera per shot."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, rot, aim, arms_hang, legs_stand
import city as C
import fort as FT
from timeline import FPS, SHOTS, SHOT, END, f, s, w

RZ = 0.0               # road surface
WZ = C.CURB_Z + 0.02   # sidewalk / curb top


# ============================================================================= timing
def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def _ease(u):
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


# ============================================================================= cameras
def cam_plan(rig):
    hy = C.HYDRANT
    tw = FT.TOWER
    top = rig.get("tower_top", tw + Vector((0, 0, 3.6)))
    tk = rig.get("ticket_hold", Vector((0.25, 5.05, 1.25)))
    return {
        "dig": (22, lambda u, fr: (lerp((-3.7, 2.7, 2.05), (-3.4, 2.85, 1.95), u), lerp((1.1, 4.3, 0.75), (1.2, 4.35, 0.75), u)), None, 0.15),
        "chair": (24, lambda u, fr: (lerp((3.4, 0.35, 0.55), (3.4, 0.75, 0.6), _ease(u)), (3.3, 4.6, 1.15)), None, 0.12),
        "moved": (22, lambda u, fr: (lerp((-3.7, 0.2, 1.6), (-3.3, 0.45, 1.6), u), lerp((2.0, 4.7, 1.0), (2.3, 4.8, 1.0), u)), None, 0.15),
        "cone": (24, lambda u, fr: (lerp((6.2, 0.6, 1.0), (6.0, 0.8, 1.0), u), (2.4, 3.9, 0.5)), None, 0.1),
        "table": (24, lambda u, fr: (lerp((6.4, 0.2, 1.2), (6.3, 0.35, 1.2), u), (2.6, 4.0, 0.6)), None, 0.1),
        "couch": (22, lambda u, fr: (lerp((7.0, -0.9, 1.55), (6.8, -0.6, 1.5), u), (2.6, 4.2, 0.9)), None, 0.12),
        "pile": (22, lambda u, fr: (lerp((3.6, 0.2, 2.0), (3.9, 0.45, 1.95), u), (7.9, 5.8, 0.55)), None, 0.12),
        "wall": (22, lambda u, fr: (lerp((-3.0, -0.6, 3.1), (-2.7, -0.3, 2.95), u), (2.9, 3.9, 0.5)), None, 0.1),
        "gate": (24, lambda u, fr: (lerp((-0.9, -1.4, 1.15), (-0.75, -1.25, 1.12), u), (2.4, 2.6, 0.8)), None, 0.1),
        "tower": (22, lambda u, fr: (lerp((10.2, -1.9, 0.45), (10.0, -1.75, 0.5), u),
                                     lerp(tw + Vector((0, 0, 2.0)), tw + Vector((0, 0, 3.4)), _ease(u))), None, 0.12),
        "spray": (22, lambda u, fr: (lerp((-2.7, -1.5, 1.5), (-2.5, -1.3, 1.5), u), lerp((2.5, 2.2, 1.1), (2.8, 2.3, 1.15), u)), None, 0.15),
        "fortress": (20, lambda u, fr: (lerp((1.4, -2.7, 0.4), (3.4, -2.7, 2.1), _ease(u)), lerp((4.8, 3.2, 1.0), (6.9, 2.3, 3.8), _ease(u))), None, 0.08),
        "winter": (22, lambda u, fr: ((-1.2, -9.4, 7.6), (3.8, 4.2, 0.7)), None, 0.0),
        "melt": (22, lambda u, fr: (lerp((-4.6, -1.9, 2.4), (-4.3, -1.6, 2.2), u), (3.0, 3.8, 0.7)), None, 0.05),
        "hydrant": (30, lambda u, fr: (lerp((-0.55, 3.65, 0.8), (-0.4, 3.8, 0.76), u), hy + Vector((0, 0, 0.42))), 4.5, 0.1),
        "never": (26, lambda u, fr: never_cam(rig, u), None, 0.1),
    }


def never_cam(rig, u):
    """Over your right shoulder onto the ticket, then back and round to the street to see your face,
    the hydrant, the red curb and the car."""
    pn, yn = rig.get("never_at", (Vector((-0.05, 5.3, WZ)), 150.0))
    tk = rig.get("ticket_hold", pn + Vector((0, 0, 1.3)))
    fw, lf = fwd(yn), left(yn)
    a = pn + Vector((0, 0, 1.9)) - fw * 0.22 - lf * 0.5
    b = pn + fw * 2.9 - lf * 2.3 + Vector((0, 0, 1.45))
    k = _ease(min(1.0, max(0.0, (u - 0.3) / 0.62)))
    loc = a.lerp(b, k)
    tgt = tk.lerp(Vector((0.4, 4.9, 0.95)), k)
    return loc, tgt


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
        cd.clip_start = 0.02; cd.clip_end = 800
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        tgt = bpy.data.objects.new("Tgt_" + name, None); coll.objects.link(tgt)
        r = random.Random(sum(map(ord, name)))
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            loc, g = fn(u, fr)
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + ph[0]) + 0.5 * math.sin(t * 5.3 + ph[1]),
                          math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 4.1 + ph[3]),
                          math.sin(t * 2.6 + ph[4]) + 0.5 * math.sin(t * 6.2 + ph[5]))) * 0.012 * shake
            cam.location = Vector(loc) + jit; cam.keyframe_insert("location", frame=fr)
            tgt.location = Vector(g); tgt.keyframe_insert("location", frame=fr)
            cam.rotation_euler = _look(cam.location, g); cam.keyframe_insert("rotation_euler", frame=fr)
        if fstop:
            cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam


# ============================================================================= actor
class Actor(anim.Character):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0, drop=0.0):
        """loc is the ground point under the feet (or, seated, the hips); drop lowers the hips (crouch)."""
        self.begin(fr)
        hips = V(loc) + Vector((0, 0, self.hip - drop)) if not seated else V(loc)
        self.place(fr, hips, yaw, pitch, 0, self.hip)
        self.yaw = yaw
        self.hips_w = hips
        self.ground = V(loc).z if not seated else None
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

    def plant(self, ground_z, spread=0.13, stagger=0.08, out=0.0):
        """Both feet flat on the ground under the hips (left a little ahead)."""
        for side, sg, st in (("Left", 1, stagger), ("Right", -1, -stagger)):
            p = Vector((self.hips_w.x, self.hips_w.y, ground_z + 0.085)) + fwd(self.yaw) * st + left(self.yaw) * sg * spread
            self.foot(side, p, (sg * out, -1, -0.3), pole=(sg * 0.15, -1.0, 0.4))


def bone_world(arm, bone):
    bpy.context.view_layer.update()
    return arm.matrix_world @ arm.pose.bones[bone].matrix


# ============================================================================= body poses
def arms_pose(a, kind):
    if kind == "hang":
        arms_hang(a.arm, 0.0); fingers(a.arm, 0.5)
    elif kind == "hips":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.02, sg * 0.2, 0.03), pole=(sg * 1.0, 0.8, 0.0),
                   dir_world=fwd(a.yaw) * 0.4 + left(a.yaw) * (-sg * 0.5) + Vector((0, 0, -1)))
        fingers(a.arm, 0.6)
    elif kind == "crossed":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.2, -sg * 0.1, 0.36 + 0.03 * sg), pole=(sg * 1.0, -0.4, -1.0),
                   dir_world=left(a.yaw) * (-sg) + fwd(a.yaw) * 0.1)
        fingers(a.arm, 0.9)
    elif kind == "dust":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.28, sg * 0.05, 0.12 + 0.03 * sg), pole=(sg * 1.0, -0.2, -1.0),
                   dir_world=left(a.yaw) * (-sg) + Vector((0, 0, -0.3)))
        fingers(a.arm, 0.2)


def stand(a, look=(0, 0), arms="hang", lean=0, spread=0.08, twist=0):
    legs_stand(a.arm, spread)
    spine(a.arm, lean, twist, 0)
    arms_pose(a, arms)
    head(a.arm, look[0], look[1], 0)


def sit(a, floor_z, look=(0, 0), arms="crossed", lean=-6, knees=0.42):
    for side, sg in (("Left", 1), ("Right", -1)):
        p = a.hips_w + fwd(a.yaw) * knees + left(a.yaw) * sg * 0.14
        a.foot(side, Vector((p.x, p.y, floor_z + 0.085)), (0, -1, -0.25), pole=(sg * 0.1, -1.0, 0.8))
    spine(a.arm, lean, 0, 0)
    arms_pose(a, arms)
    head(a.arm, look[0], look[1], 0)


def look_quat(fwd_dir, up=Vector((0, 0, 1))):
    return fwd_dir.to_track_quat("-Z", "Y")


# ============================================================================= performance
def perform(rig):
    O, N = rig["you"], rig["stranger"]
    want = rig["want"]
    P = rig["P"]
    names = [n for n, *_ in SHOTS]
    RZg = 0.0

    # ---------------------------------------------------------------- dig: shovelling the car out
    shov = rig["shovel"]
    shov.rotation_mode = "QUATERNION"
    load = rig["load"]
    p0 = Vector((0.05, 3.45, 0.0))
    yaw0 = yaw_to(p0, (1.1, 5.5))
    hyd_t = C.HYDRANT + Vector((0.0, -0.05, 1.0))
    west_t = Vector((-0.9, 3.9, 0.95))
    keys = [(0.0, "scoop", None), (0.16, "lift", None), (0.3, "toss", west_t), (0.42, "scoop", None), (0.56, "lift", None),
            (0.68, "toss", hyd_t), (0.82, "scoop", None), (1.0, "lift", None)]
    for u, kind, tgt in keys:
        fr = F("dig", u)
        st = {}

        def body(a_, kind=kind, tgt=tgt, st=st):
            fw, lf = fwd(a_.yaw), left(a_.yaw)
            if kind == "scoop":
                spine(a_.arm, 34, 0, 0); a_.plant(RZg, 0.16, 0.12)
                G = a_.W(0.42, -0.12, 0.38); B = a_.hips_w + fw * 1.15 + Vector((0, 0, -a_.hips_w.z + 0.3))
                head(a_.arm, -18, 0, 0)
            elif kind == "lift":
                spine(a_.arm, 18, 0, 0); a_.plant(RZg, 0.16, 0.12)
                G = a_.W(0.3, -0.16, 0.5); B = a_.hips_w + fw * 1.05 + Vector((0, 0, -a_.hips_w.z + 0.75))
                head(a_.arm, -6, 0, 0)
            else:
                d = (tgt - a_.hips_w); d.z = 0; d.normalize()
                ang = math.degrees(fw.to_2d().angle_signed(d.to_2d()))
                spine(a_.arm, 8, -ang * 0.7, 0); a_.plant(RZg, 0.16, 0.12)
                G = a_.hips_w + d * 0.28 + Vector((0, 0, 0.55)) - lf * 0.05
                B = tgt + Vector((0, 0, 0.25))
                head(a_.arm, 4, -ang * 0.4, 0)
            ax = (B - G).normalized()
            G2 = G
            st["G"], st["ax"] = G2, ax
            a_.hand("Right", G2 + ax * 0.03, pole=(-1.0, 0.2, -1.0), dir_world=ax)
            a_.hand("Left", G2 + ax * 0.62, pole=(1.0, -0.2, -1.0), dir_world=ax)
            fingers(a_.arm, 0.95)
        O.pose(fr, p0, yaw0, body, drop=0.14 if kind == "scoop" else 0.06)
        O.face(fr, strain=0.6 if kind != "lift" else 0.3)
        G, ax = st["G"], st["ax"]
        shov.location = G; shov.keyframe_insert("location", frame=fr)
        side = ax.cross(Vector((0, 0, 1))).normalized()
        shov.rotation_quaternion = ax.to_track_quat("-Z", "Y"); shov.keyframe_insert("rotation_quaternion", frame=fr)
    # the load of snow on the blade: shown from each scoop to its toss
    load.parent = shov; load.location = (0, -0.12, -1.33)
    for fr, sc_ in ((1, 1.0), (F("dig", 0.3) - 1, 1.0), (F("dig", 0.3), 0.001), (F("dig", 0.42), 1.0),
                    (F("dig", 0.68) - 1, 1.0), (F("dig", 0.68), 0.001), (F("dig", 0.82), 1.0)):
        load.scale = (sc_,) * 3; load.keyframe_insert("scale", frame=fr)
    for fc in rig["fcurves"](load):
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"

    # ---------------------------------------------------------------- chair: setting it down in the spot
    chair = P["chair"]
    cpos = Vector((3.2, 3.85, 0.0))
    pc = Vector((3.75, 4.2, 0.0))
    for u, down, stood in ((0.0, 0.18, 0.0), (0.28, 0.0, 0.0), (0.45, 0.0, 0.6), (0.62, 0.0, 1.0), (1.0, 0.0, 1.0)):
        fr = F("chair", u)
        chair.location = cpos + Vector((0, 0, down)); chair.keyframe_insert("location", frame=fr)

        def body(a_, stood=stood, down=down):
            if stood < 1.0:
                spine(a_.arm, 40 * (1 - stood), 0, 0); a_.plant(RZg, 0.14, 0.1)
                for side, sg in (("Left", 1), ("Right", -1)):
                    a_.hand(side, cpos + Vector((0.05 * sg, 0.17 + 0.1 * sg, 0.86 + down)), pole=(sg * 1.0, 0.2, -1.0),
                            dir_world=Vector((0, -0.3, -1)))
                fingers(a_.arm, 0.8); head(a_.arm, -20 * (1 - stood), 0, 0)
            else:
                stand(a_, (-4, 16), "hips", lean=-4)
        O.pose(fr, pc + Vector((0.15 * stood, 0.0, 0)), yaw_to(pc, cpos) * (1 - stood) + 10.0 * stood, body, drop=0.2 * (1 - stood))
        O.face(fr, smug=stood)
    for fc in rig["fcurves"](chair):
        if fc.data_path == "location":
            for k in fc.keyframe_points:
                if F("chair", 0.0) <= k.co.x <= F("chair", 1.0):
                    k.interpolation = "BEZIER"

    # ---------------------------------------------------------------- cone, couch
    cone_at = rig["cone_at"]
    pk = cone_at + Vector((0.55, -0.45, 0.0))
    for u in (0.0, 1.0):
        def body(a_, u=u):
            spine(a_.arm, 38, 0, 0); a_.plant(RZg, 0.15, 0.1)
            a_.hand("Right", cone_at + Vector((0.0, 0.0, 0.62 + 0.06 * (1 - u))), pole=(-1.0, 0.2, -1.0), dir_world=Vector((0, 0, -1)))
            a_.hand("Left", a_.W(0.2, 0.25, -0.05), pole=(1.0, 0.3, -1.0), dir_world=Vector((0, 0, -1)))
            fingers(a_.arm, 0.9); head(a_.arm, -25, 0, 0)
        O.pose(F("cone", u), pk, yaw_to(pk, cone_at), body, drop=0.16)
        O.face(F("cone", u), calm=0.5)
    hs = Vector((3.05, 4.32, 0.5))
    for u in (0.0, 1.0):
        O.pose(F("couch", u), hs, 0.0, lambda a_, u=u: sit(a_, RZg, (2 + 2 * u, -8), "crossed", lean=-12), seated=True)
        O.face(F("couch", u), smug=1.0)

    # ---------------------------------------------------------------- wall: carrying a block
    blk = rig["block"]
    pw = Vector((0.6, 3.5, 0.0))
    for u in (0.0, 1.0):
        st = {}

        def body(a_, u=u, st=st):
            spine(a_.arm, 10 + 14 * u, 0, 0); a_.plant(RZg, 0.14, 0.1)
            c = a_.W(0.42 + 0.08 * u, 0.0, 0.08 - 0.2 * u)
            st["c"] = c
            for side, sg in (("Left", 1), ("Right", -1)):
                a_.hand(side, c + left(a_.yaw) * sg * 0.26, pole=(sg * 1.0, -0.2, -1.0), dir_world=left(a_.yaw) * -sg)
            fingers(a_.arm, 0.6); head(a_.arm, -10 - 10 * u, 0, 0)
        O.pose(F("wall", u), pw, yaw_to(pw, (-0.5, 4.2)), body, drop=0.05 + 0.08 * u)
        O.face(F("wall", u), strain=0.5)
        blk.location = st["c"] - Vector((0, 0, 0.16)); blk.keyframe_insert("location", frame=F("wall", u))
        blk.rotation_euler = (0, 0, math.radians(yaw_to(pw, (-0.5, 4.2)))); blk.keyframe_insert("rotation_euler", frame=F("wall", u))

    # ---------------------------------------------------------------- spray: the hose at night
    noz, tgt = rig["nozzle"], rig["spray_target"]
    ps = Vector((2.1, 1.0, 0.0))
    for u in (0.0, 0.5, 1.0):
        fr = F("spray", u)
        aim_pt = lerp((0.9, 2.7, 1.5), (4.6, 2.7, 1.45), u)
        tgt.location = aim_pt + Vector((0, 0, -0.1)); tgt.keyframe_insert("location", frame=fr)
        st = {}

        def body(a_, aim_pt=aim_pt, st=st):
            spine(a_.arm, 4, 0, 0); a_.plant(RZg, 0.16, 0.14)
            d = (aim_pt - a_.W(0.3, 0, 0.3)).normalized()
            n0 = a_.W(0.36, -0.06, 0.28)
            st["n"], st["d"] = n0, d
            a_.hand("Right", n0, pole=(-1.0, -0.1, -1.0), dir_world=d)
            a_.hand("Left", n0 + d * 0.13, pole=(1.0, -0.1, -1.0), dir_world=d)
            fingers(a_.arm, 0.9); head(a_.arm, 6, 0, 0)
        O.pose(fr, ps, yaw_to(ps, aim_pt), body)
        O.face(fr, strain=0.3)
        noz.location = st["n"] + st["d"] * 0.2; noz.keyframe_insert("location", frame=fr)
        noz.rotation_euler = st["d"].to_track_quat("Z", "Y").to_euler(); noz.keyframe_insert("rotation_euler", frame=fr)

    # ---------------------------------------------------------------- fortress: on the watchtower
    top = rig["tower_top"]
    hips = top + Vector((-0.1, -0.15 - 0.02, 0.46))
    for u in (0.0, 1.0):
        O.pose(F("fortress", u), hips, 20.0, lambda a_, u=u: sit(a_, top.z, (4 - 6 * u, -10 + 14 * u), "crossed", lean=-8), seated=True)
        O.face(F("fortress", u), smug=1.0)

    # ---------------------------------------------------------------- never: reading the ticket
    tick = rig["ticket"]
    tick.rotation_mode = "QUATERNION"
    pn = Vector((-0.05, 5.3, WZ))
    yn = yaw_to(pn, (1.0, 3.3))
    for u, look_up in ((0.0, 0.0), (0.4, 0.0), (0.62, 1.0), (1.0, 1.0)):
        fr = F("never", u)
        st = {}

        def body(a_, look_up=look_up, st=st):
            stand(a_, (0, 0), "hang", lean=6 - 6 * look_up)
            fw, lf = fwd(a_.yaw), left(a_.yaw)
            c = a_.W(0.32, -0.08, 0.32 - 0.06 * look_up)
            st["c"] = c
            a_.hand("Right", c - lf * 0.06 + Vector((0, 0, -0.08)), pole=(-1.0, -0.3, -1.0), dir_world=fw + Vector((0, 0, 0.6)))
            a_.hand("Left", c + lf * 0.06 + Vector((0, 0, -0.08)), pole=(1.0, -0.3, -1.0), dir_world=fw + Vector((0, 0, 0.6)))
            fingers(a_.arm, 0.7)
            head(a_.arm, -30 + 22 * look_up, 34 * look_up, 0)
        O.pose(fr, pn, yn, body)
        O.face(fr, **({"worry": 0.7} if not look_up else {"shock": 0.9}))
        c = st["c"]
        fw = fwd(yn)
        tick.location = c; tick.keyframe_insert("location", frame=fr)
        normal = (-fw + Vector((0, 0, 0.55))).normalized()
        tick.rotation_quaternion = (-normal).to_track_quat("Y", "Z"); tick.keyframe_insert("rotation_quaternion", frame=fr)
    rig["ticket_hold"] = tick.location.copy()
    rig["never_at"] = (pn, yn)
    want(O.parts_all, ["dig", "chair", "cone", "couch", "wall", "spray", "fortress", "never"])
    want([blk], ["wall"])
    want([noz] + list(noz.children_recursive) + [rig["hose"]], ["spray"])

    # ---------------------------------------------------------------- the stranger
    chair_w = chair
    psx = Vector((0.05, 2.75, 0.0))
    throw0, throw1 = F("moved", 0.38), F("moved", 0.62)
    pile = Vector((-0.35, 5.05, 0.62))
    for u, phase in ((0.0, 0.0), (0.25, 0.1), (0.38, 0.4), (0.5, 1.0), (0.7, 1.0), (1.0, 1.0)):
        fr = F("moved", u)
        st = {}

        def body(a_, phase=phase, st=st):
            fw, lf = fwd(a_.yaw), left(a_.yaw)
            if phase < 0.5:
                spine(a_.arm, 6 - 10 * phase, 0, 0); a_.plant(RZg, 0.14, 0.1)
                c = a_.W(0.55 + 0.1 * phase, 0.0, 0.25 + 0.4 * phase)
                st["c"] = c
                for side, sg in (("Left", 1), ("Right", -1)):
                    a_.hand(side, c + lf * sg * 0.24 + Vector((0, 0, 0.1)), pole=(sg * 1.0, -0.3, -1.0), dir_world=fw + Vector((0, 0, 0.5)))
                head(a_.arm, 4, 0, 0)
            else:
                stand(a_, (0, -15), "dust", lean=0)
                st["c"] = None
            fingers(a_.arm, 0.8)
        N.pose(fr, psx, yaw_to(psx, pile), body)
        N.face(fr, smug=0.7 if phase >= 1 else 0.2)
        if st["c"] is not None:
            chair_w.location = st["c"] + Vector((0, 0, -0.45)); chair_w.keyframe_insert("location", frame=fr)
            chair_w.rotation_euler = (math.radians(-10 * phase), 0, math.radians(yaw_to(psx, pile) + 180))
            chair_w.keyframe_insert("rotation_euler", frame=fr)
    for fr, loc, rot_ in ((F("moved", 0.47), lerp(chair_w.location, pile, 0.5) + Vector((0, 0, 0.5)), (40, -10, 60)),
                          (F("moved", 0.58), pile, (14, -8, 120)), (F("moved", 1.0), pile, (14, -8, 120))):
        chair_w.location = loc; chair_w.keyframe_insert("location", frame=fr)
        chair_w.rotation_euler = [math.radians(v) for v in rot_]; chair_w.keyframe_insert("rotation_euler", frame=fr)
    for fc in rig["fcurves"](chair_w):
        for k in fc.keyframe_points:
            if F("moved", 0.0) <= k.co.x <= F("moved", 1.0):
                k.interpolation = "BEZIER"
    pp = Vector((5.7, 2.55, 0.0))
    for u in (0.0, 1.0):
        N.pose(F("pile", u), pp, yaw_to(pp, (5.4, -1.0)), lambda a_, u=u: stand(a_, (2, 20 - 10 * u), "crossed", lean=-3))
        N.face(F("pile", u), smug=1.0)
    want(N.parts_all, ["moved", "pile"])
