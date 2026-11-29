"""Check renders of the five places: python3 -I test_sets.py"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "nobody3d"), os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import sets_vo as V_
import actor as A


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    R = V_.build_all()
    cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.clip_end = 3000
    cam = bpy.data.objects.new("Cam", cd); S.link(cam); sc.camera = cam
    A.render_settings(270, 480, 12)
    out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
    k = 0
    for place, (hdri, rot, *_r, origin) in V_.PLACES.items():
        if place == "home":
            continue
        S.box(f"Marker_{place}", origin + Vector((-0.15, -0.15, 0)), origin + Vector((0.15, 0.15, 1.8)), S.flat("m", (0.8, 0.2, 0.2), 0.5))
        for view, loc, tgt in (("fwd", (0.4, -3.5, 1.5), (0, 3, 1.2)), ("back", (0.4, 3.5, 1.5), (0, -3, 1.2))):
            k += 1
            V_.light_key(R["W"], k, place)
            for p, g in R["grounds"].items():
                g.hide_render = p != place
            sc.frame_set(k)
            cam.location = origin + Vector(loc); cd.lens = 26
            cam.rotation_euler = A.look_at(cam.location, origin + Vector(tgt))
            sc.render.filepath = os.path.join(out, f"place_{place}_{view}.png")
            bpy.ops.render.render(write_still=True)
    print("done", R["W"]["suns"])


if __name__ == "__main__":
    main()
