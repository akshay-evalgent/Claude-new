"""Poses for "They Voted Me Out", on top of ../nobody3d/actor.py."""
import math
from mathutils import Vector

import actor as A
from actor import fwd, left, head, spine, fingers, legs_stand, shoulders, aim


def vote(a, t=0.0, look=(4, 0), ph=0.0, k=1.0, away=0.0):
    """Right hand straight up. k blends from hand-at-side (0) to arm fully up (1); away turns the head."""
    s = a.scale()
    A.idle(a, t, look=(look[0], look[1] + away), ph=ph)
    top = a.W(0.05 * s, -0.2 * s, a.hips_w.z + (0.15 + 1.0 * k) * s * 1.05)
    a.hand("Right", top, pole=(-1.0, 0.3, -0.2), dir_world=Vector((0, 0, 1)) - left(a.yaw) * 0.1)
    fingers(a.arm, 0.15)


def read_scroll(a, t=0.0, look=(-14, 0)):
    """Holding the list open in front of the chest with both hands, reading."""
    s = a.scale()
    A.stand(a, look=look)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.32 * s, sg * 0.18 * s, a.hips_w.z + 0.45 * s), pole=(sg * 1.0, 0.2, -1.0),
               dir_world=Vector((0, 0, 1)) + left(a.yaw) * sg * 0.3)
    fingers(a.arm, 0.9)


def hold_out(a, t=0.0, look=(-18, 0)):
    """Holding something out in front with both hands, looking down at it."""
    s = a.scale()
    A.stand(a, look=look, lean=6)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.38 * s, sg * 0.1 * s, a.hips_w.z + 0.18 * s), pole=(sg * 1.0, 0.0, -1.0),
               dir_world=fwd(a.yaw) + left(a.yaw) * (-sg) * 0.8)
    fingers(a.arm, 0.8)


def whistling(a, t=0.0):
    """Hands in pockets, bobbing, head swaying to the tune."""
    s = a.scale()
    b = math.sin(t * 6.0)
    A.stand(a, look=(8, 10 * math.sin(t * 2.0)), sway=3 * b)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.06 * s, sg * 0.19 * s, a.hips_w.z - 0.08 * s), pole=(sg * 1.0, 0.6, -0.3),
               dir_world=Vector((0, 0, -1)) - fwd(a.yaw) * 0.3)
    fingers(a.arm, 1.2)


def wave(a, t=0.0, look=(4, 0)):
    """Big friendly wave with the right hand."""
    s = a.scale()
    A.idle(a, t, look=look)
    sw = math.sin(t * 9) * 0.12 * s
    a.hand("Right", a.W(0.1 * s, -0.42 * s + sw, a.hips_w.z + 0.98 * s), pole=(-1.0, 0.2, -0.3), dir_world=Vector((0, 0, 1)))
    fingers(a.arm, 0.0)


def arms_open(a, t=0.0, look=(10, 0)):
    """Welcoming: both arms out wide, palms up."""
    s = a.scale()
    A.stand(a, look=look)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.3 * s, sg * 0.6 * s, a.hips_w.z + 0.42 * s), pole=(sg * 1.0, 0.0, -1.0),
               dir_world=fwd(a.yaw) * 0.3 + left(a.yaw) * sg + Vector((0, 0, 0.3)))
    fingers(a.arm, 0.1)
