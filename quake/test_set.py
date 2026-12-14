"""Look-dev renders of the set without the cast: python3 -I test_set.py [view ...] [--lift balls|springs]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato"), os.path.join(HERE, "..", "outside")]
import bpy
from mathutils import Vector

import sets as S
import hill as HL
import house as HS
import props as PR
import screens as SC
import daylight as DL

V = lambda *a: Vector(a)
OUT = os.path.join(os.environ["QS_SCRATCH"], "lookdev")


def build(lift=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    PM = SC.all_images()
    HILL = HL.build_all()
    H = HS.build("House", HILL["M"], HL.HOUSE_C, 0.0, (1.25, 1.62, 1.9), (0.55, 0.08, 0.07), PM)
    Hn = HS.build("Next", HILL["M"], HL.NEXT_C, 180.0, (1.85, 1.6, 1.15), (0.1, 0.2, 0.32), PM)
    P = PR.build_all(H, Hn, PM)
    H["root"].location.z += lift
    P["truck"]["root"].location = (-40.0, -3.5, 0.0)
    DL.world(sc)
    return H, Hn, P


def cam(name, loc, look, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
    cd.clip_start = 0.02; cd.clip_end = 20000
    o = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


C = HL.HOUSE_C
VIEWS = {
    "up": (V(1.5, -60.0, HL.Z_BOT + 1.7), V(0.0, 5.0, 4.0), 30),
    "down": (V(2.6, 1.2, 1.75), V(0.0, -60.0, HL.Z_BOT + 4.0), 24),
    "front": (V(-5.5, -6.0, 1.6), C + V(0, -3, 3.5), 24),
    "tv": (C + V(-1.6, -4.2, 1.75), C + V(-1.8, -0.2, 1.3), 24),
    "sofa": (C + V(-1.5, -0.8, 1.7), C + V(-1.8, -5.2, 1.2), 22),
    "units": (V(-2.6, 0.4, 0.55), C + V(-3.2, -3.0, 0.4), 22),
    "shelf": (C + V(-1.6, -2.6, 1.6), C + V(-3.3, -1.7, 1.4), 26),
    "fridge": (C + V(1.6, -2.6, 1.5), C + V(3.2, -0.7, 1.4), 26),
    "plant": (C + V(0.6, -3.4, 1.4), C + V(-0.42, -4.72, 0.9), 26),
    "bottom": (V(-2.0, HL.Y_BOT + 14.0, HL.zg(HL.Y_BOT + 14.0) + 1.7), HL.NEXT_C + V(0, 5, 3), 24),
    "side": (V(-30.0, -25.0, 12.0), V(0.0, -25.0, -2.0), 20),
}


def main():
    args = sys.argv[1:]
    lift = 0.0
    if "--lift" in args:
        i = args.index("--lift"); lift = PR.LIFT_BALLS if args[i + 1] == "balls" else PR.LIFT_SPRINGS; del args[i:i + 2]
    H, Hn, P = build(lift)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 16
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = 432, 768
    os.makedirs(OUT, exist_ok=True)
    for name in args or list(VIEWS):
        loc, look, lens = VIEWS[name]
        sc.camera = cam("Cam_" + name, loc, look, lens)
        sc.view_settings.exposure = 0.6 if name in ("tv", "sofa") else 0.0
        sc.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
    print("done")


if __name__ == "__main__":
    main()
