"""Check renders of the street (and the displays): python3 -I test_street.py [view ...] [--frame N] [--res W H]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "lightning")]
import bpy
from mathutils import Vector
import sets as S
import bulbs as B
import street as ST_
import displays as DS
from timeline import f, BLACKOUT

VIEWS = {  # name: (camera, target, lens)
    "wide": ((3.0, -8.5, 3.0), (2.0, 10.0, 3.5), 22),
    "you": ((9.0, -6.5, 2.4), (8.5, 10.0, 3.6), 24),
    "nb": ((-9.0, -6.5, 2.2), (-9.5, 10.0, 3.2), 24),
    "aerial": ((4.0, -26.0, 22.0), (2.0, 6.0, 0.0), 24),
    "across": ((4.0, 8.0, 2.0), (4.0, -12.0, 3.5), 22),
    "porch": ((-8.0, 6.6, 1.8), (-10.0, 11.0, 2.4), 28),
    "yard": ((6.0, -2.5, 2.2), (6.5, 9.0, 1.8), 22),
    "drive": ((16.0, 1.0, 2.0), (16.0, 10.0, 1.8), 24),
    "snowman": ((2.5, 1.0, 1.0), (0.4, 9.3, 3.6), 22),
    "plug": ((7.25, 10.75, 0.8), (6.95, 11.4, 0.45), 35),
}


def main():
    args = sys.argv[1:]
    frame, w, h = 300, 360, 640
    if "--frame" in args:
        i = args.index("--frame"); frame = int(args[i + 1]); del args[i:i + 2]
    if "--res" in args:
        i = args.index("--res"); w, h = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    R = ST_.build_all(f(BLACKOUT))
    car = None
    if "--nocar" not in args:
        import car as CAR
        c = CAR.build_car("Car", (0.03, 0.07, 0.18), S.collection("Car"), rain=False)
        car = c["root"]; car.location = (16.0, 8.6, ST_.WALK_Z); car.rotation_euler = (0, 0, math.radians(-90))
    else:
        args.remove("--nocar")
    if "--nolights" not in args:
        D = DS.build_all(R, car)
    else:
        args.remove("--nolights")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 16
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.frame_set(frame)
    out = os.path.join(os.environ["QS_SCRATCH"], "test"); os.makedirs(out, exist_ok=True)
    for v in args or list(VIEWS):
        loc, tgt, lens = VIEWS[v]
        cd = bpy.data.cameras.new("Cam_" + v); cd.lens = lens; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_end = 500
        cam = bpy.data.objects.new("Cam_" + v, cd); S.link(cam)
        cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        sc.render.filepath = os.path.join(out, f"street_{v}_{frame}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
