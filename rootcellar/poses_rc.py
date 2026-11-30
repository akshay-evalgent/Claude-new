"""Poses for "How A Hole In Your Yard Becomes A Fridge", on top of ../nobody3d/actor.py (IK hands and feet
to world targets) and ../snowshelter/poses_sn.py (dig, tool_at, kneel, sit).

New here: carrying something in both hands, setting a stone on a wall, wiping the brow, hands on hips,
touching the floor."""
import math
from mathutils import Vector

import actor as A
from actor import fwd, left, head, spine, fingers, legs_stand, shoulders
from poses_sn import SPADE, tool_at, dig, kneel, cold, sit  # noqa: F401  (re-exported)


def hold(a, center, half=0.17, lean=10, look=(-10, 0), along=None):
    """Both hands on the sides of something centred at `center` (a stone, a basket)."""
    legs_stand(a.arm, 0.12, 0.1 if lean < 20 else 0.35)
    spine(a.arm, lean, 0, 0)
    side = Vector(along) if along is not None else left(a.yaw)
    for s, sg in (("Left", 1), ("Right", -1)):
        a.hand(s, Vector(center) + side * sg * half, pole=(sg * 1.0, 0.2, -1.0), dir_world=-side * sg)
    fingers(a.arm, 0.8)
    head(a.arm, look[0], look[1], 0)


def wipe(a, t, k=1.0):
    """Wiping the brow with the back of the right wrist, left hand on the hip."""
    legs_stand(a.arm, 0.1, 0.0)
    spine(a.arm, -4, 0, 0)
    hd = a.head_w()
    sweep = math.sin(t * 6.0) * 0.06
    brow = hd + fwd(a.yaw) * 0.12 + Vector((0, 0, 0.08)) + left(a.yaw) * sweep
    rest = a.W(0.12, -0.22, a.hips_w.z - 0.12)
    a.hand("Right", rest.lerp(brow, k), pole=(-1.0, -0.3, -0.6), dir_world=left(a.yaw))
    a.hand("Left", a.W(-0.02, 0.2, a.hips_w.z + 0.04), pole=(1.0, -0.5, 0.0), dir_world=-fwd(a.yaw))
    fingers(a.arm, 0.8)
    head(a.arm, 8, 0, 0)


def hips(a, look=(0, 0), lean=-3):
    """Hands on hips, chest out: a job well done."""
    legs_stand(a.arm, 0.14, 0.0)
    spine(a.arm, lean, 0, 0)
    for s, sg in (("Left", 1), ("Right", -1)):
        a.hand(s, a.W(-0.02, sg * 0.2, a.hips_w.z + 0.05), pole=(sg * 1.0, -0.6, 0.0), dir_world=-fwd(a.yaw))
    fingers(a.arm, 0.6)
    head(a.arm, look[0], look[1], 0)


def arms_crossed(a, look=(0, 0)):
    legs_stand(a.arm, 0.12, 0.0)
    spine(a.arm, 0, 0, 0)
    for s, sg in (("Left", 1), ("Right", -1)):
        p = a.W(0.2, -sg * 0.1, a.hips_w.z + 0.38 + (0.04 if sg > 0 else 0.0))
        a.hand(s, p, pole=(sg * 1.0, 0.0, -1.0), dir_world=-left(a.yaw) * sg)
    fingers(a.arm, 0.8)
    head(a.arm, look[0], look[1], 0)


def touch_floor(a, floor_z, pat=0.0):
    """Kneeling (placed seated, hips low over the heels), leaning right over, the right palm flat on the
    floor and the left hand on the thigh."""
    spine(a.arm, 62, 0, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        foot = a.hips_w - fwd(a.yaw) * 0.25 + left(a.yaw) * sg * 0.15
        foot.z = floor_z + 0.06
        a.foot(side, foot, tuple(-fwd(a.yaw) + Vector((0, 0, -0.2))), pole=(sg * 0.1, -1.0, -0.2))
    a.hand("Left", a.W(0.25, 0.14, a.hips_w.z - 0.02), pole=(1.0, 0.0, -1.0), dir_world=fwd(a.yaw))
    a.hand("Right", a.W(0.46, -0.12, floor_z + 0.03 + pat), pole=(-1.0, 0.0, -1.0), dir_world=fwd(a.yaw))
    fingers(a.arm, 0.2)
    head(a.arm, -20, 0, 0)


def watch(a, look=(0, 0)):
    """Standing, relaxed, looking somewhere."""
    A.stand(a, look=look)
