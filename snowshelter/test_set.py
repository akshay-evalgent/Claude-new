"""Check renders of the snow set: python3 -I test_set.py"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "nobody3d"), os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import field as F
import actor as A


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = F.build_all()
    cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.clip_end = 3000
    cam = bpy.data.objects.new("Cam", cd); S.link(cam); sc.camera = cam
    A.render_settings(270, 480, 12)
    out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
    M = F.M
    R["tun"].scale = (1, 1.7, 1)
    views = [("ext", False, (1.5, -6.5, 1.7), M + Vector((0, 0, 1.0)), 30),
             ("cut", True, (-5.2, 0.3, 1.4), M + Vector((0, -0.2, 0.9)), 30),
             ("cutclose", True, (-2.2, 1.0, 0.9), M + Vector((0.4, 0.5, 0.6)), 24)]
    for k, (tag, cut, loc, tgt, lens) in enumerate(views):
        R["mods"]["sec"].show_render = cut; R["mods"]["sec"].show_viewport = cut
        for s_, surf, n in R["sticks"]:
            s_.hide_render = cut and surf.x < M.x - 0.05
        sc.frame_set(k + 1)
        cd.lens = lens; cam.location = loc; cam.rotation_euler = A.look_at(loc, tgt)
        sc.render.filepath = os.path.join(out, f"set_{k}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    print("done")


if __name__ == "__main__":
    main()
