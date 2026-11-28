"""Actor + poses for "They Named Me Nobody".

The Actor class, stand(), key_xf(), bone_world(), fwd()/left()/yaw_to() and the camera look-at are the
ones from ../doghouse/shots.py (and render_settings() from ../doghouse/scene.py), lifted here so this film
does not import the doghouse timeline. Everything builds on ../quicksand/anim.py: hands and feet go to
world targets and two-bone IK solves the limbs.

New poses for this story: cheer, laugh, laugh_cry, tap_head, yell, shrug, sit_edge, guard, carry, walk.
"""
import math
import bpy
from mathutils import Vector, Quaternion

import anim
from anim import hand_to, foot_to, spine, head, shoulders, fingers, rot, aim, arms_hang, legs_stand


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


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def look_at(loc, tgt, roll=0.0):
    d = (Vector(tgt) - Vector(loc)).normalized()
    q = d.to_track_quat("-Z", "Y")
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return q.to_euler()


class Actor(anim.Character):
    """(from doghouse/shots.py) pose(fr, loc, yaw, body): loc = floor point under the feet, or the hips
    with seated=True. yaw 0 faces -Y."""

    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.hip = self.arm.data.bones["mixamorig:Hips"].head_local.z

    def pose(self, fr, loc, yaw, body, seated=False, pitch=0.0):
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
        """World point fx ahead of the hips, lx to the character's left, at height z."""
        p = self.hips_w + fwd(self.yaw) * fx + left(self.yaw) * lx
        p.z = z
        return p

    def head_w(self):
        return bone_world(self.arm, "mixamorig:Head").translation

    def scale(self):
        """Body size relative to an adult (kids are ~0.8)."""
        return self.hip / anim.HIP_H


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


def attach(obj, arm, bone, local_loc=(0, 0, 0), local_rot=(0, 0, 0)):
    """Parent a prop to a bone with a fixed offset in the bone's space (bone Y runs along the bone)."""
    obj.parent = arm; obj.parent_type = "BONE"; obj.parent_bone = bone
    obj.location = local_loc; obj.rotation_euler = local_rot


def render_settings(w, h, samples):
    """(from doghouse/scene.py) Cycles, OIDN, AgX Medium High Contrast."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.cycles.volume_bounces = 1
    sc.cycles.sample_clamp_indirect = 6.0; sc.cycles.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = True


# ============================================================================= poses
# Each takes the actor (already placed) plus a phase t in seconds where it animates.
def stand(a, look=(0, 0), arms="hang", lean=0, sway=0, spread=0.07):
    """(from doghouse/shots.py)"""
    legs_stand(a.arm, spread)
    spine(a.arm, lean, sway, 0)
    if arms == "hang":
        arms_hang(a.arm, 0.0)
        fingers(a.arm, 0.5)
    elif arms == "hips":
        for side, sg in (("Left", 1), ("Right", -1)):
            a.hand(side, a.W(0.02, sg * 0.2 * a.scale(), a.hips_w.z + 0.03), pole=(sg * 1.0, 0.8, 0.0),
                   dir_world=fwd(a.yaw) * 0.4 + left(a.yaw) * (-sg * 0.5) + Vector((0, 0, -1)))
        fingers(a.arm, 0.6)
    head(a.arm, look[0], look[1], 0)


def idle(a, t=0.0, look=(0, 0), ph=0.0):
    """Standing with breathing and a little weight shift."""
    b = math.sin(1.6 * t + ph)
    stand(a, look=(look[0] + 1.5 * b, look[1] + 4 * math.sin(0.6 * t + ph)), lean=2 + b, sway=2 * math.sin(0.7 * t + ph))


def cheer(a, t=0.0, look=(12, 0), ph=0.0):
    """Both arms up, fists pumping."""
    s = a.scale()
    legs_stand(a.arm, 0.09)
    spine(a.arm, -6, 3 * math.sin(4 * t + ph), 0)
    pump = 0.06 * s * math.sin(9 * t + ph)
    for side, sg in (("Left", 1), ("Right", -1)):
        p = a.W(0.05, sg * 0.32 * s, a.hips_w.z + (0.98 + 0.06) * s * 1.02 + pump * sg)
        a.hand(side, p, pole=(sg * 1.0, 0.2, 0.3), dir_world=Vector((0, 0, 1)) + left(a.yaw) * sg * 0.2)
    fingers(a.arm, 1.3)
    head(a.arm, look[0], look[1], 0)


def laugh(a, t=0.0, look=(14, 0), ph=0.0, k=1.0):
    """Head back, shoulders shaking, hands on the belly."""
    s = a.scale()
    h = math.sin(13 * t + ph)
    legs_stand(a.arm, 0.08)
    spine(a.arm, -10 * k + 3 * h, 0, 0)
    shoulders(a.arm, up=0.08 + 0.05 * h)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.17 * s, sg * 0.12 * s, a.hips_w.z + 0.12 * s), pole=(sg * 1.0, 0.4, -0.6),
               dir_world=-left(a.yaw) * sg + Vector((0, 0, -0.3)))
    fingers(a.arm, 0.4)
    head(a.arm, look[0] * k + 3 * h, look[1], 0)


def laugh_cry(a, t=0.0, ph=0.0):
    """Laughing so hard he wipes a tear with the back of his right hand."""
    laugh(a, t, look=(10, 10), ph=ph, k=1.2)
    s = a.scale()
    eye = a.head_w() + fwd(a.yaw) * 0.09 * s + left(a.yaw) * (-0.04 * s) + Vector((0, 0, 0.02))
    wipe = 0.015 * math.sin(6 * t)
    a.hand("Right", eye + left(a.yaw) * wipe, pole=(-1.0, 0.0, -1.0), dir_world=left(a.yaw) + Vector((0, 0, 0.5)))


def tap_head(a, t=0.0, ph=0.0):
    """Index finger to the temple: 'smart'. Left hand on the hip."""
    s = a.scale()
    idle(a, t, look=(4, -12), ph=ph)
    temple = a.head_w() + left(a.yaw) * (-0.085 * s) + fwd(a.yaw) * 0.08 * s + Vector((0, 0, 0.04 * s))
    tap = 0.012 * max(0.0, math.sin(7 * t))
    a.hand("Right", temple - left(a.yaw) * tap, pole=(-1.0, 0.2, -0.6), dir_world=Vector((0, 0, 1)) + left(a.yaw) * 0.5)
    a.hand("Left", a.W(0.02, 0.2 * s, a.hips_w.z + 0.03), pole=(1.0, 0.8, 0.0),
           dir_world=fwd(a.yaw) * 0.4 - left(a.yaw) * 0.5 + Vector((0, 0, -1)))
    fingers(a.arm, 1.0)


def yell(a, t=0.0, ph=0.0):
    """Hands cupped around the mouth, leaning into it."""
    s = a.scale()
    push = max(0.0, math.sin(4 * t))
    legs_stand(a.arm, 0.1)
    spine(a.arm, -4 - 4 * push, 0, 0)
    head(a.arm, 8 + 4 * push, 0, 0)
    mouth = a.head_w() + fwd(a.yaw) * 0.14 * s + Vector((0, 0, -0.02))
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, mouth + left(a.yaw) * sg * 0.055 * s, pole=(sg * 1.0, 0.0, -0.8),
               dir_world=-left(a.yaw) * sg * 0.6 + fwd(a.yaw) * 0.6 + Vector((0, 0, 0.3)))
    fingers(a.arm, 0.5)


def shrug(a, t=0.0, ph=0.0, k=1.0):
    """Palms up, shoulders raised, head tilted."""
    s = a.scale()
    legs_stand(a.arm, 0.08)
    spine(a.arm, 0, 0, 0)
    shoulders(a.arm, up=0.25 * k)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.28 * s, sg * 0.36 * s, a.hips_w.z + 0.18 * s), pole=(sg * 1.0, 0.0, -1.0),
               dir_world=fwd(a.yaw) * 0.4 + left(a.yaw) * sg * 0.8 + Vector((0, 0, 0.1)))
    fingers(a.arm, 0.15)
    head(a.arm, 2, 0, 12 * k)


def sit_edge(a, t=0.0, floor_z=0.0, ph=0.0):
    """Sitting on a ledge (the actor is placed seated, hips at the ledge), shins hanging, elbows on
    knees, head down."""
    s = a.scale()
    b = math.sin(1.2 * t + ph)
    spine(a.arm, 26 + b, 0, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        knee_fwd = 0.45 * s
        ankle = a.hips_w + fwd(a.yaw) * (knee_fwd + 0.05) + left(a.yaw) * (sg * 0.13 * s)
        ankle.z = a.hips_w.z - 0.42 * s
        a.foot(side, ankle, (0, -1, -0.5), pole=(sg * 0.1, -1.0, 0.4))
        a.hand(side, a.W(0.36 * s, sg * 0.1 * s, a.hips_w.z + 0.08 * s), pole=(sg * 1.0, 0.3, -1.0),
               dir_world=fwd(a.yaw) + Vector((0, 0, -0.6)))
    fingers(a.arm, 0.6)
    head(a.arm, -28 + 1.5 * b, 0, 0)


def guard(a, t=0.0, look=(0, 0), ph=0.0, lantern=True):
    """Spear upright in the right hand, lantern hanging from the left."""
    s = a.scale()
    stand(a, look=(look[0], look[1] + 3 * math.sin(0.5 * t + ph)), spread=0.1)
    a.hand("Right", a.W(0.22 * s, -0.22 * s, a.hips_w.z + 0.22 * s), pole=(-1.0, 0.3, -1.0), dir_world=fwd(a.yaw) * 0.3 + Vector((0, 0, 1)))
    if lantern:
        a.hand("Left", a.W(0.2 * s, 0.22 * s, a.hips_w.z + 0.08 * s), pole=(1.0, 0.3, -1.0), dir_world=Vector((0, 0, -1)))
    fingers(a.arm, 1.2)


def walk(a, t, rate=1.0, look=(0, 0), carry=False, floor=None):
    """In-place walk cycle; move the actor's loc yourself (about 1.1 m/s at rate 1 for an adult).
    floor(world point) -> z of the surface under a foot (steps, stage); default: the actor's own floor."""
    base_z = a.hips_w.z - a.hip
    s = a.scale()
    c = 2 * math.pi * 0.9 * rate * t
    sw = math.sin(c)
    spine(a.arm, 5 + (6 if carry else 0), -4 * sw, -4 if carry else 0)
    for side, sg, off in (("Left", 1, 0.0), ("Right", -1, math.pi)):
        ph = math.sin(c + off)
        lift = max(0.0, math.sin(c + off + 1.3)) * 0.12 * s
        ankle = a.hips_w + fwd(a.yaw) * (0.22 * s * ph) + left(a.yaw) * (sg * 0.1 * s)
        ankle.z = (floor(ankle) if floor else base_z) + anim.ANKLE_H * s + lift
        a.foot(side, ankle, (0, -1, -0.28 + 0.4 * max(0.0, -ph)))
    for side, sg, off in (("Left", 1, math.pi), ("Right", -1, 0.0)):
        if carry and side == "Right":
            continue
        swing = math.sin(c + off)
        aim(a.arm, f"{side}Arm", (0.14 * sg, 0.3 * swing, -1))
        aim(a.arm, f"{side}ForeArm", (0.08 * sg, 0.25 * swing - 0.35, -1))
        aim(a.arm, f"{side}Hand", (0.05 * sg, 0.2 * swing - 0.4, -1))
    if carry:   # heavy sack hanging from the right hand, arm straight, leaning away from it
        aim(a.arm, "RightArm", (-0.28, 0.04, -1))
        aim(a.arm, "RightForeArm", (-0.22, 0.02, -1))
        aim(a.arm, "RightHand", (-0.15, 0.0, -1))
    fingers(a.arm, 1.0 if carry else 0.7)
    head(a.arm, look[0], look[1], 0)


def climb(a, t, rate=1.0):
    """Going up steps toward the camera: knees higher, leaning in."""
    walk(a, t, rate)
    spine(a.arm, 14, 0, 0)
