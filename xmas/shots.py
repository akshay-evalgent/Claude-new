"""The cast, what they do in each shot, what is visible when, and a moving camera per shot."""
import math, random
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

import sets as S
import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, rot, aim, arms_hang, legs_stand
import street as ST_
from timeline import FPS, SHOTS, SHOT, END, f, s, w, NB_ON

LZ = ST_.LAWN_Z - 0.02      # feet in the snow
WZ = ST_.WALK_Z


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


# ============================================================================= actor
class Actor(anim.Character):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0):
        """seated: loc is the world position of the hips; else loc is the ground point under the feet."""
        self.begin(fr)
        self.place(fr, V(loc), yaw, pitch, 0, self.hip if seated else None)
        self.yaw = yaw
        self.hips_w = V(loc) if seated else V(loc) + Vector((0, 0, self.hip))
        self.floor = V(loc).z if not seated else None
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


def bone_world(arm, bone):
    bpy.context.view_layer.update()
    return arm.matrix_world @ arm.pose.bones[bone].matrix


# ============================================================================= body poses
def stand(a, look=(0, 0), arms="hang", lean=0, spread=0.08):
    legs_stand(a.arm, spread)
    spine(a.arm, lean, 0, 0)
    if arms == "hang":
        arms_hang(a.arm, 0.0)
        fingers(a.arm, 0.5)
    elif arms == "hips":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.02, sg * 0.2, 0.03), pole=(sg * 1.0, 0.8, 0.0),
                   dir_world=fwd(a.yaw) * 0.4 + left(a.yaw) * (-sg * 0.5) + Vector((0, 0, -1)))
        fingers(a.arm, 0.6)
    elif arms == "crossed":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.2, -sg * 0.1, 0.36 + 0.03 * sg), pole=(sg * 1.0, -0.4, -1.0),
                   dir_world=left(a.yaw) * (-sg) + fwd(a.yaw) * 0.1)
        fingers(a.arm, 0.9)
    elif arms == "tada":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.25, sg * 0.62, 0.5), pole=(sg * 0.6, -0.4, -1.0),
                   dir_world=left(a.yaw) * sg + Vector((0, 0, 0.5)) + fwd(a.yaw) * 0.3)
        fingers(a.arm, 0.15)
    elif arms == "shield":
        hd = bone_world(a.arm, "mixamorig:Head").translation
        a.hand("Right", hd + fwd(a.yaw) * 0.13 + Vector((0, 0, 0.09)) - left(a.yaw) * 0.02, pole=(-1.0, 0.2, -0.4),
               dir_world=fwd(a.yaw) * 0.3 + left(a.yaw) * 1.0)
        a.hand("Left", a.W(0.06, 0.24, -0.12), pole=(1.0, 0.3, -1.0), dir_world=Vector((0, 0, -1)))
        fingers(a.arm, 0.2)
    head(a.arm, look[0], look[1], 0)


def kneel(a, floor_z, lean=20, look=(-15, 0)):
    """Left foot planted forward, right knee down (hips_w set by pose(seated=True))."""
    a.foot("Left", a.hips_w + fwd(a.yaw) * 0.3 + left(a.yaw) * 0.14 + Vector((0, 0, floor_z - a.hips_w.z + 0.08)), (0, -1, -0.3))
    a.foot("Right", a.hips_w - fwd(a.yaw) * 0.34 + left(a.yaw) * -0.13 + Vector((0, 0, floor_z - a.hips_w.z + 0.1)),
           (0, -0.6, -1.0), pole=(-0.1, -0.8, -1.0))
    spine(a.arm, lean, 0, 0)
    head(a.arm, look[0], look[1], 0)


# ============================================================================= performance
def perform(rig):
    O, N = rig["you"], rig["nb"]
    D = rig["displays"]
    want = rig["want"]
    names = [n for n, *_ in SHOTS]

    def from_(name):
        return set(names[names.index(name):])

    # ---------------------------------------------------------------- the neighbour
    box = D["battery"].matrix_world.translation.copy()
    p1 = Vector((box.x + 0.42, box.y - 0.55, LZ))
    on = f(NB_ON)
    for fr, reach in ((F("one", 0.0), 0.7), (on - 6, 1.0), (on + 2, 1.0), (on + 14, 0.0), (F("one", 1.0), 0.0)):
        def body(a_, reach=reach):
            legs_stand(a_.arm, 0.1); spine(a_.arm, 4 * reach, 0, 0)
            if reach > 0:
                tgt = box + Vector((0.05, -0.09, 0.02))
                a_.hand("Right", a_.W(0.25, -0.15, 0.2).lerp(tgt, reach), pole=(-1.0, -0.2, -0.8), dir_world=Vector((-0.4, 1.0, 0.2)))
                a_.hand("Left", a_.W(0.04, 0.24, -0.12), pole=(1.0, 0.3, -1.0), dir_world=Vector((0, 0, -1)))
                fingers(a_.arm, 0.5)
                head(a_.arm, -8 * reach, 12 * reach, 0)
            else:
                stand(a_, (20, 0), "hips")
        N.pose(fr, p1, yaw_to(p1, box) if reach > 0 else yaw_to(p1, (-7.6, 4.6)), body)
        N.face(fr, **({"calm": 0.6} if reach > 0 else {"smug": 1.0}))
    p3 = Vector((-4.9, 8.95, LZ))
    for u in (0.0, 1.0):
        N.pose(F("reindeer", u), p3, yaw_to(p3, (-1.0, 3.0)), lambda a_: stand(a_, (3, 8), "crossed"))
        N.face(F("reindeer", u), smug=1.0)
    p5 = Vector((-16.0, 7.2, LZ))
    for u in (0.0, 1.0):
        N.pose(F("tree", u), p5, yaw_to(p5, (-8.0, 3.5)), lambda a_: stand(a_, (5, 0), "hips"))
        N.face(F("tree", u), smug=0.8)
    p13 = Vector((-1.0, 4.5, WZ))
    for u in (0.0, 1.0):
        N.pose(F("sync", u), p13, yaw_to(p13, (7.5, 12.0)), lambda a_: stand(a_, (6, 0), "shield", lean=-4))
        N.face(F("sync", u), strain=0.7)
    # on his porch with a mug of cocoa (the dark shots); the mug is keyed and his hand follows its handle
    pp = Vector((-9.7, 10.55, 0.6))
    mug = D["mug"]; mug.rotation_mode = "QUATERNION"
    for fr, sip, raise_ in ((F("except", 0.0), 0.0, 0.0), (F("battery", 0.0), 0.0, 0.0), (F("battery", 0.2), 1.0, 0.0),
                            (F("battery", 0.32), 1.0, 0.0), (F("battery", 0.45), 0.0, 0.0), (F("battery", 0.62), 0.0, 1.0),
                            (F("battery", 1.0), 0.0, 1.0)):
        held = {}

        def body(a_, sip=sip, raise_=raise_, held=held):
            legs_stand(a_.arm, 0.1); spine(a_.arm, -3, 0, 0)
            head(a_.arm, 4 - 8 * sip + 4 * raise_, 0, 6 * raise_)
            hd = bone_world(a_.arm, "mixamorig:Head").translation
            fw, lf = fwd(a_.yaw), left(a_.yaw)
            rest = a_.W(0.3, -0.1, 0.1)
            mouth = hd + fw * 0.13 - lf * 0.02 + Vector((0, 0, -0.13))
            up = a_.W(0.5, -0.14, 0.42)
            c = rest.lerp(mouth, sip).lerp(up, raise_)
            tilt = math.radians(42) * sip
            top = (Vector((0, 0, 1)) * math.cos(tilt) - fw * math.sin(tilt)).normalized()
            q = Vector((0, 0, 1)).rotation_difference(top) @ Quaternion((0, 0, 1), math.radians(a_.yaw) + math.pi)
            held["loc"], held["rot"] = c, q
            handle = c + (q @ Vector((0.045, 0, 0.05)))
            a_.hand("Right", handle - lf * 0.075 - fw * 0.01 + Vector((0, 0, -0.01)), pole=(-1.0, -0.6, -1.0),
                    dir_world=lf * 1.0 + fw * 0.15)
            a_.hand("Left", a_.W(0.05, 0.24, -0.1), pole=(1.0, 0.3, -1.0), dir_world=Vector((0, 0, -1)))
            fingers(a_.arm, 1.0)
        N.pose(fr, pp, yaw_to(pp, (-8.3, 7.6)), body)
        N.face(fr, **({"exhale": 0.6} if sip else {"smug": 1.0}))
        mug.location = held["loc"]; mug.keyframe_insert("location", frame=fr)
        mug.rotation_quaternion = held["rot"]; mug.keyframe_insert("rotation_quaternion", frame=fr)
    want(N.parts_all, {"one", "reindeer", "tree", "sync", "except", "battery"})
    want([o for o in D["mug"].children_recursive if o.type == "MESH"], {"except", "battery"})

    # ---------------------------------------------------------------- you
    p2 = Vector((9.4, 8.9, LZ))
    for u in (0.0, 1.0):
        O.pose(F("roof", u), p2, yaw_to(p2, (8.5, 14.0)), lambda a_: stand(a_, (22, 0), "hips"))
        O.face(F("roof", u), smug=0.8)
    p4 = Vector((3.0, 9.2, LZ))
    for u, ta in ((0.0, 0.0), (0.45, 1.0), (1.0, 1.0)):
        O.pose(F("herd", u), p4, yaw_to(p4, (10.0, 2.0)), lambda a_, ta=ta: stand(a_, (8, 0), "tada" if ta else "hang"))
        O.face(F("herd", u), smug=1.0 * ta)
    p9 = Vector((1.75, 7.45, LZ))
    for u in (0.0, 1.0):
        O.pose(F("snowman", u), p9, yaw_to(p9, (0.4, 9.3)), lambda a_, u=u: stand(a_, (18 + 22 * u, 0), "hips", lean=-6))
        O.face(F("snowman", u), smug=0.6)
    # the plug: kneeling on the walk in front of the stoop, the last plug into the last socket
    P = D["power"]
    sock = P["free"]
    plug = P["plug"]
    t_in = F("plug", 0.6)
    path = [(F("plug", 0.0), sock + Vector((0.16, -0.2, 0.14))), (F("plug", 0.35), sock + Vector((0.05, -0.06, 0.07))),
            (t_in - 3, sock + Vector((0.0, 0.0, 0.035))), (t_in, sock + Vector((0.0, 0.0, 0.0))), (END * FPS + 2, sock)]
    for fr, p in path:
        plug.location = p; plug.keyframe_insert("location", frame=fr)
    pk = Vector((7.72, 11.38, 0.42 + 0.5))
    for fr, p in path[:-1] + [(F("plug", 1.0), sock)]:
        grip = p + Vector((0.07, 0.02, 0.06)) if fr <= t_in else sock + Vector((0.16, 0.06, 0.14))

        def body(a_, grip=grip):
            kneel(a_, 0.42, 24, (-34, 0))
            a_.hand("Right", grip, pole=(-0.6, 1.0, -0.8), dir_world=Vector((-0.75, -0.2, -0.6)))
            a_.hand("Left", a_.W(0.3, 0.16, -0.05), pole=(1.0, 0.3, -0.6), dir_world=fwd(a_.yaw))
            fingers(a_.arm, 0.75)
        O.pose(fr, pk, yaw_to(pk, (6.6, 11.3)), body, seated=True)
        O.face(fr, smug=0.5)
    want(O.parts_all, {"roof", "herd", "snowman", "plug"})

    # ---------------------------------------------------------------- the displays appear in their shots
    want([D["nb_deer"], D["nb_deer_frame"]], from_("reindeer"))
    want([D["nb_tree"]], from_("tree"))
    want([D["roof"]], from_("roof"))
    want([D["herd"], D["herd_frame"], D["sleigh_frame"]], from_("herd"))
    want([D["trees"]], from_("trees"))
    want([D["fence"]], from_("fence"))
    want([D["mailbox"]], from_("mailbox"))
    want([D["snowman"], D["snowman_frame"]], from_("snowman"))
    want([D["arch1"], D["arch_frame1"]], from_("arch"))
    want([D["arches"], D["arch_frames"]], from_("tunnel"))
    if "car" in D:
        want([D["car"]], from_("car"))


# ============================================================================= cameras
def cam_plan(rig):
    D = rig["displays"]
    box = D["battery"].matrix_world.translation
    sock = D["power"]["free"]
    return {
        "one": (22, lambda u, fr: (lerp((-6.4, 4.6, 1.4), (-6.0, 3.4, 1.55), _ease(u)), lerp((-9.4, 9.8, 1.85), (-9.8, 10.0, 2.3), _ease(u))), None, 0.15),
        "roof": (20, lambda u, fr: (lerp((7.6, -5.0, 1.7), (7.6, -4.2, 1.8), u), (7.6, 12.0, 4.0)), None, 0.15),
        "reindeer": (24, lambda u, fr: (lerp((-4.9, 4.0, 1.4), (-5.05, 4.35, 1.35), u), (-5.7, 8.7, 1.3)), None, 0.15),
        "herd": (22, lambda u, fr: (lerp((12.6, 4.4, 2.75), (11.6, 4.5, 2.7), u), lerp((7.8, 8.0, 0.9), (6.6, 8.0, 0.9), u)), None, 0.15),
        "tree": (22, lambda u, fr: (lerp((-13.0, 3.9, 0.85), (-13.2, 4.2, 0.9), u), lerp((-14.6, 8.2, 2.1), (-14.6, 8.2, 2.7), _ease(u))), None, 0.15),
        "trees": (22, lambda u, fr: (lerp((5.0, 6.55, 1.45), (4.8, 6.75, 1.5), u), lerp((3.3, 10.5, 1.9), (3.5, 10.5, 2.1), u)), None, 0.12),
        "fence": (28, lambda u, fr: (lerp((-1.0, 4.9, 0.95), (-0.7, 4.95, 0.95), u), (8.0, 6.3, 0.95)), None, 0.1),
        "mailbox": (30, lambda u, fr: (lerp((11.75, 2.85, 1.05), (11.9, 3.05, 1.0), u), (12.9, 4.72, 0.82)), None, 0.12),
        "snowman": (22, lambda u, fr: (lerp((2.8, 1.7, 0.85), (3.1, 0.9, 0.95), _ease(u)), lerp((0.6, 9.3, 1.4), (0.5, 9.3, 3.7), _ease(u))), None, 0.15),
        "arch": (24, lambda u, fr: (lerp((16.0, 0.6, 1.5), (16.0, 1.2, 1.6), u), (16.0, 8.5, 2.0)), None, 0.12),
        "tunnel": (24, lambda u, fr: (lerp((16.0, 1.6, 2.6), (16.0, 4.7, 2.95), _ease(u)), (16.0, 13.0, 2.5)), None, 0.12),
        "car": (26, lambda u, fr: (lerp((13.9, 4.6, 1.0), (14.2, 4.9, 1.05), u), (16.0, 8.4, 0.85)), None, 0.12),
        "sync": (18, lambda u, fr: (lerp((-3.1, 1.05, 1.6), (-2.9, 1.3, 1.65), u), (6.5, 12.0, 3.0)), None, 0.2),
        "bulbs": (18, lambda u, fr: (lerp((24.0, -8.5, 15.0), (23.0, -8.0, 14.2), u), (0.0, 9.5, 0.5)), None, 0.08),
        "plug": (34, lambda u, fr: (lerp(sock + Vector((-0.3, -0.6, 0.36)), sock + Vector((-0.26, -0.53, 0.32)), u),
                                    lerp(sock + Vector((0.08, -0.04, 0.1)), sock + Vector((0.02, 0, 0.03)), _ease(u))), 4.0, 0.1),
        "dark": (16, lambda u, fr: (lerp((1.5, -7.8, 5.2), (1.5, -7.2, 5.0), u), (-1.0, 10.0, 3.3)), None, 0.1),
        "except": (22, lambda u, fr: ((-1.0, -2.2, 2.0), lerp((6.0, 11.0, 2.6), (-9.8, 10.2, 2.3), _ease(min(1.0, u * 1.25)))), None, 0.1),
        "battery": (30, lambda u, fr: (lerp((-8.55, 8.55, 1.6), (-8.45, 7.7, 1.75), _ease(min(1.0, u * 1.3))),
                                       lerp(box + Vector((0, 0, 0.0)), Vector((-9.55, 10.4, 1.8)), _ease(min(1.0, u * 1.3)))), 4.0, 0.12),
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
