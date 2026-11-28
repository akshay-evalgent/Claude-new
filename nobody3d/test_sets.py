"""Check renders of the sets: python3 -I test_sets.py [--res W H] [--samples N]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import square as Q
import actor as A

VIEWS = [  # tag, light, camera, target, lens
    ("wide", "day", (6.5, -21.0, 10.5), (0, -1.0, 1.6), 30),
    ("stagefront", "day", (0.0, -6.0, 1.7), (0, 0.5, 2.2), 30),
    ("crowdview", "day", (0.3, -0.6, 1.6), (0, -9, 2.2), 30),
    ("dusk", "dusk", (0.0, -7.5, 2.4), (0, -1.5, 1.4), 32),
    ("night", "night", (0.4, -2.0, 1.9), (0, -9, 1.9), 32),
    ("vault", "vault", tuple(Q.VAULT + Vector((1.4, -2.3, 1.0))), tuple(Q.VAULT + Vector((0, 0.6, 0.45))), 32),
]


def main():
    args = sys.argv[1:]
    w, h, smp = 270, 480, 12
    if "--res" in args:
        i = args.index("--res"); w, h = int(args[i + 1]), int(args[i + 2])
    if "--samples" in args:
        i = args.index("--samples"); smp = int(args[i + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = Q.build_all()
    cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.clip_end = 1000
    cam = bpy.data.objects.new("Cam", cd); S.link(cam); sc.camera = cam
    A.render_settings(w, h, smp)
    out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
    for k, (tag, light, loc, tgt, lens) in enumerate(VIEWS):
        fr = k + 1
        Q.light_key(R["W"], fr, light)
        for t in R["square"]["torches"]:
            t["light"].data.energy = 60.0 if light == "night" else 0.0
        sc.frame_set(fr)
        cd.lens = lens; cam.location = loc; cam.rotation_euler = A.look_at(loc, tgt)
        sc.render.filepath = os.path.join(out, f"set_{k}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    print("done")


if __name__ == "__main__":
    main()
