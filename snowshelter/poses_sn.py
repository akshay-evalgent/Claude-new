"""Poses for "How A Pile Of Snow Becomes A Shelter", on top of ../nobody3d/actor.py (IK hands/feet to
world targets). dig() and tool_at() follow ../doghouse/shots.py."""
import math
from mathutils import Vector

import actor as A
from actor import fwd, left, head, spine, fingers, legs_stand, shoulders, aim

SPADE = (-0.5, 0.6)       # rusted_spade_01: blade end, handle end (local z), as in ../doghouse/shots.py


def tool_at(root, fr, p_lo, p_hi, lo_z, hi_z):
    """Key a tool so its local z = lo_z sits at p_lo and its local +Z points at p_hi (doghouse/shots.py)."""
    d = (Vector(p_hi) - Vector(p_lo)).normalized()
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = d.to_track_quat("Z", "Y")
    root.location = Vector(p_lo) - d * lo_z
    root.keyframe_insert("location", frame=fr); root.keyframe_insert("rotation_quaternion", frame=fr)


def dig(a, down, blade, handle):
    """Shovelling (doghouse/shots.py dig_pose): both hands on the handle, bent over when the blade is down."""
    legs_stand(a.arm, 0.14, 0.18); spine(a.arm, 24 if down else 8, 0 if down else -16, 0)
    mid = Vector(blade).lerp(Vector(handle), 0.55)
    a.hand("Right", handle, pole=(-1.0, 0.3, -1.0))
    a.hand("Left", mid, pole=(1.0, 0.2, -1.0))
    fingers(a.arm, 1.3)
    head(a.arm, -24 if down else -6, 0, 0)


def cold(a, t, look=(0, 0)):
    """Hugging himself, shoulders up, shivering."""
    sh = math.sin(t * 31) * 0.006
    legs_stand(a.arm, 0.08, 0.04)
    spine(a.arm, 10, 0, 0)
    shoulders(a.arm, up=0.3)
    for side, sg in (("Left", 1), ("Right", -1)):           # arms crossed tight, hands tucked at the ribs
        p = a.W(0.2, -sg * 0.1, a.hips_w.z + 0.38 + (0.04 if sg > 0 else 0.0)) + Vector((0, 0, sh))
        a.hand(side, p, pole=(sg * 1.0, 0.0, -1.0), dir_world=-left(a.yaw) * sg)
    fingers(a.arm, 0.9)
    head(a.arm, -6 + look[0], look[1], 0)


def push_stick(a, target, push=1.0):
    """Right hand on a stick end, pushing it into the mound; left hand braced on the snow."""
    A.stand(a, look=(0, 0), lean=12)
    a.hand("Right", Vector(target), pole=(-1.0, 0.2, -0.8))
    a.hand("Left", a.W(0.45, 0.25, a.hips_w.z + 0.15), pole=(1.0, 0.2, -1.0), dir_world=fwd(a.yaw))
    fingers(a.arm, 1.1)
    head(a.arm, 5, -8, 0)


def kneel(a, t, hand_l, hand_r, look=(-10, 0)):
    """Kneeling (placed seated, hips ~0.55 m up), shins flat behind, hands on targets (digging)."""
    spine(a.arm, 30, 0, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        foot = a.hips_w - fwd(a.yaw) * 0.42 + left(a.yaw) * sg * 0.14
        foot.z = a.hips_w.z - 0.5
        a.foot(side, foot, tuple(-fwd(a.yaw) + Vector((0, 0, -0.2))), pole=(sg * 0.1, -1.0, -0.2))
    a.hand("Left", Vector(hand_l), pole=(1.0, 0.0, -1.0))
    a.hand("Right", Vector(hand_r), pole=(-1.0, 0.0, -1.0))
    fingers(a.arm, 0.7)
    head(a.arm, look[0], look[1], 0)


def sit(a, t, arms="crossed", look=(0, 0), feet=0.45):
    """Sitting (placed seated on a stump or bench edge), feet on the floor below."""
    spine(a.arm, 6, 0, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        ankle = a.hips_w + fwd(a.yaw) * feet + left(a.yaw) * sg * 0.14
        ankle.z = a.hips_w.z - 0.42 + 0.07
        a.foot(side, ankle, (0, -1, -0.45))
        if arms == "crossed":
            p = a.W(0.2, -sg * 0.1, a.hips_w.z + 0.38)
            a.hand(side, p, pole=(sg * 1.0, 0.0, -1.0), dir_world=-left(a.yaw) * sg)
        else:
            a.hand(side, a.W(0.28, sg * 0.16, a.hips_w.z + 0.08), pole=(sg * 1.0, 0.2, -1.0), dir_world=fwd(a.yaw))
    fingers(a.arm, 0.8)
    head(a.arm, look[0], look[1], 0)


def lie(a, floor_z, arms="head", look=(0, 0)):
    """On his back (placed seated with pitch -90), legs straight, hands behind the head or on the belly."""
    up = a.M.to_3x3() @ Vector((0, 0, 1))
    side_v = a.M.to_3x3() @ Vector((1, 0, 0))
    for side, sg in (("Left", 1), ("Right", -1)):
        foot = a.hips_w - up * 0.86 + side_v * sg * 0.12
        foot.z = floor_z + 0.08
        a.foot(side, foot, tuple(-up + Vector((0, 0, 0.7))), pole=tuple(Vector((0, 0, 1))))
        if arms == "head":
            hd = a.hips_w + up * 0.62
            a.hand(side, hd + side_v * sg * 0.1 - Vector((0, 0, 0.05)), pole=tuple(side_v * sg + up * 0.6),
                   dir_world=-side_v * sg)
        elif arms == "cover":
            hd = a.hips_w + up * 0.6
            a.hand(side, hd + Vector((0, 0, 0.16)) + side_v * sg * 0.06, pole=tuple(side_v * sg + Vector((0, 0, 0.8))),
                   dir_world=-side_v * sg)
        else:
            a.hand(side, a.hips_w + up * 0.12 + side_v * sg * 0.12 + Vector((0, 0, 0.12)), pole=tuple(side_v * sg),
                   dir_world=-side_v * sg)
    fingers(a.arm, 0.5)
    head(a.arm, look[0], look[1], 0)
