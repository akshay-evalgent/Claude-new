"""Check renders of the block: python3 -I test_city.py OUT_DIR [view ...] [--cars]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lightning"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import city as C

VIEWS = {
    "front": ((3.2, -3.6, 1.55), (3.2, 9.0, 3.2), 20),
    "wide": ((-3.0, -10.0, 6.5), (4.0, 6.0, 1.0), 22),
    "spot": ((9.5, 1.6, 1.4), (2.0, 5.0, 0.6), 24),
    "street": ((-14.0, 0.5, 1.7), (12.0, 3.0, 2.0), 22),
    "south": ((3.0, 7.5, 1.7), (2.0, -10.0, 3.0), 20),
}


def main():
    out = sys.argv[1]; args = sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    M = C.materials()
    R = C.build_block(M)
    if "--cars" in args:
        import cars
        K = cars.build_all(M)
        K["you"]["root"].location = (3.2, C.LANE_Y, 0); K["you"]["root"].rotation_euler = (0, 0, math.pi)
        K["stranger"]["root"].location = (0, 0, -40)
    h = C.model("fire_hydrant", S.collection("Props"), C.HYDRANT, 90, 1.0)
    for o in h.children_recursive:
        if "aged" in o.name:
            o.hide_render = True
    w, facs = C.world({"overcast": ("kloofendal_overcast_puresky", 1.0, 0)})
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    sc.render.resolution_x, sc.render.resolution_y = 360, 640
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0
    for v in [a for a in args if not a.startswith("--")] or list(VIEWS):
        loc, tgt, lens = VIEWS[v]
        cam = bpy.data.objects.new("Cam_" + v, bpy.data.cameras.new("Cam_" + v)); S.link(cam)
        cam.data.lens = lens; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        sc.render.filepath = os.path.join(out, v + ".png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
