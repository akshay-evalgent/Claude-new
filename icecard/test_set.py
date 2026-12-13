"""Look-dev: build the set, kitchen and props (no cast, no animation) and render a few fixed views.
  python3 -I test_set.py [view ...] [--res W H --samples N]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato"), os.path.join(HERE, "..", "outside")]
import bpy
from mathutils import Vector

import sets as S
import backyard as BY
import kitchen as KI
import props as PR
import daylight as DL

SCRATCH = os.environ["QS_SCRATCH"]
V = lambda *a: Vector(a)        # noqa: E731
VIEWS = {   # name: (camera, target, lens)
    "yard": (V(-2.5, 1.2, 2.4), V(3.0, 12.8, 0.8), 24),
    "house": (V(6.5, 13.5, 2.0), V(0.0, 0.0, 3.0), 22),
    "kitchen": (V(3.6, -4.4, FL_ := 1.55), V(1.0, -0.5, 1.4), 22),
    "freezer": (V(4.0, -3.3, 1.75), V(5.1, -3.35, 0.9), 26),
    "fence": (V(-1.0, 8.0, 1.7), V(3.0, 17.5, 2.0), 22),
    "shed": (V(1.2, 8.6, 1.5), V(3.0, 12.8, 1.2), 28),
    "shed_in": (V(2.25, 13.55, 1.75), V(3.3, 12.2, 0.5), 18),
    "window": (V(2.7, -3.6, 1.5), V(2.7, 12.0, 1.0), 26),
}


def cam_at(name, p, t, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); S.link(c, S.collection("Cams"))
    c.location = p
    c.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens; c.data.sensor_width = 36
    return c


def main():
    args = sys.argv[1:]
    w_, h_, smp = 360, 640, 16
    if "--res" in args:
        i = args.index("--res"); w_, h_ = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
    if "--samples" in args:
        i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    SET = BY.build_all()
    M = SET["M"]
    K = KI.build_all(M)
    P = PR.build_all(M, K)
    # park the movable props where they can be judged
    P["card"].location = (2.6, -2.6, KI.CT + 0.002)
    P["tub"]["root"].location = (3.4, -0.5, KI.CT)
    P["ice"]["root"].location = K["freezer"]["inside"] + V(0.1, 0.0, 0.0)
    P["letter"].location = (2.3, -2.9, KI.CT + 0.001)
    P["mug"].location = (2.9, -2.8, KI.CT)
    P["phone"]["body"].location = (2.0, -2.7, KI.CT + 0.005)
    K["freezer"]["hinge"].rotation_euler = (0, math.radians(-80), 0)
    K["freezer"]["light"].data.energy = 3.0
    P["jackhammer"]["root"].location = (3.2, 12.6, BY.SLAB_T)
    P["rubble"].scale = (1, 1, 1)
    P["pour"]["fill"].scale = (0.001,) * 3
    P["pour"]["stream"].hide_render = True
    for o in SET["ground"]["slab_lawn"] + [SET["ground"]["hole_lid"], SET["ground"]["hole_floor"], SET["forms"]]:
        o.hide_render = True
    DL.world(sc)
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = smp
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 6
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w_, h_
    out = os.path.join(SCRATCH, "lookdev"); os.makedirs(out, exist_ok=True)
    for name in args or list(VIEWS):
        p, t, lens = VIEWS[name]
        sc.camera = cam_at("Cam_" + name, p, t, lens)
        sc.view_settings.exposure = 0.6 if name in ("kitchen", "freezer", "window", "shed_in") else 0.0
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
    print("done")


if __name__ == "__main__":
    main()
