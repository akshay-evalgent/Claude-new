"""Check renders of the sets: python3 -I test_sets.py [--res W H] [--samples N]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "nobody3d"), os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import shaft as H
import actor as A

VIEWS = [  # tag, shaft z of the car, hide near walls, camera, target, lens
    ("cutaway", H.LOBBY_Z, True, (-5.5, -0.3, 2.2), (0, 0, 1.6), 24),
    ("interior", H.LOBBY_Z, False, (-0.55, -0.7, 1.75), (0.5, 0.6, 1.2), 16),
    ("lobby", H.LOBBY_Z, False, (0.2, -5.6, 1.6), (0, 0, 1.3), 28),
    ("machine", H.LOBBY_Z, True, (-0.6, -0.6, 3.2), (0, 0.3, 12.0), 18),
    ("gear", 60.0, True, (-1.9, -0.55, -0.1), (-1.0, 0, -0.18), 40),
    ("stairs", H.LOBBY_Z, False, (7.2, -3.5, -1.6), (3.0, -3.5, -0.2), 26),
]


def main():
    args = sys.argv[1:]
    w, h, smp = 270, 480, 12
    if "--res" in args:
        i = args.index("--res"); w, h = int(args[i + 1]), int(args[i + 2])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = H.build_all()
    root = R["shaft"]["root"]
    for k, r in enumerate(R["car"]["ropes"]):
        r.scale = (1, 1, H.SHEAVE.z - H.LOBBY_Z - r.location.z)
    for d, x in zip(R["car"]["car_doors"] + R["lobby"]["landing_doors"], (-0.66, 0.66, -0.66, 0.66)):
        d.location.x = x
    cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.clip_start = 0.02; cd.clip_end = 1000
    cam = bpy.data.objects.new("Cam", cd); S.link(cam); sc.camera = cam
    A.render_settings(w, h, smp)
    out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
    for k, (tag, zc, cut, loc, tgt, lens) in enumerate(VIEWS):
        root.location.z = -zc
        R["car"]["near_wall"].hide_render = cut
        for r in R["car"]["ropes"]:
            r.scale.z = H.SHEAVE.z - zc - r.location.z
        cd.lens = lens; cam.location = loc; cam.rotation_euler = A.look_at(loc, tgt)
        sc.render.filepath = os.path.join(out, f"set_{k}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    print("done")


if __name__ == "__main__":
    main()
