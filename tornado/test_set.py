"""Look-dev renders of the set under the storm: python3 -I test_set.py OUT_DIR [view ...] [--res W H --samples N]"""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato"), os.path.join(HERE, "..", "outside")]
import bpy
from mathutils import Vector

import sets as S
import plains as PL
import twister as TW
import storm_light as SL

VIEWS = {
    "front": ((9.0, -16.0, 2.6), (0.0, 20.0, 2.4), 20),
    "aerial": ((48.0, -38.0, 34.0), (2.0, 18.0, 0.0), 24),
    "bath": ((5.0, 23.3, 1.55), (7.2, 23.1, 1.1), 16),
    "chair": ((-1.2, 14.6, 1.7), (-3.5, -20.0, 4.0), 22),
    "next": ((6.0, 6.0, 2.0), (22.0, 22.0, 1.5), 22),
}


def arg(flag, n=1, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        return sys.argv[i + 1:i + 1 + n] if n > 1 else sys.argv[i + 1]
    return default


if __name__ == "__main__":
    out_dir = sys.argv[1]
    views = [a for a in sys.argv[2:] if a in VIEWS] or list(VIEWS)
    W, H = (int(v) for v in (arg("--res", 2) or (360, 640)))
    samples = int(arg("--samples", 1, 8))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    t0 = time.time()
    set_ = PL.build_all()
    tw_coll = S.collection("Storm")
    tor, ctl = TW.tornado(tw_coll)
    tor.location = (-70.0, 140.0, 0.0)
    ctl["spin"].default_value = 2.0
    deck, glow = TW.cloud_deck(tw_coll, (0.0, 0.0))
    SL.storm_world(sc)
    print("built in", round(time.time() - t0, 1), "s")
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.link(cam, tw_coll); sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24; cam.data.clip_end = 20000; cam.data.clip_start = 0.05
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.volume_biased = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "AgX"
    os.makedirs(out_dir, exist_ok=True)
    for v in views:
        loc, tgt, lens = VIEWS[v]
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out_dir, v + ".png")
        t = time.time(); bpy.ops.render.render(write_still=True); print("RENDER", v, round(time.time() - t, 1), "s")
