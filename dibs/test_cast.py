"""Check renders of the two characters in their winter gear: python3 -I test_cast.py OUT.png"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lightning"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import scene


def main():
    out = sys.argv[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    you, st = scene.cast()
    st["arm"].location = (0.9, 0, 0)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(S.A, "hdri", "kloofendal_overcast_puresky.hdr"))
    w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    S.box("Floor", (-5, -5, -0.01), (5, 5, 0), S.flat("F", (0.8, 0.8, 0.82), 0.8))
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    for tag, loc, tgt, lens, res in (("full", (0.45, -3.6, 1.2), (0.45, 0, 0.95), 35, (720, 640)),
                                     ("head", (0.1, -0.75, 1.72), (0.0, 0, 1.62), 50, (640, 640)),
                                     ("back", (-0.6, 0.7, 1.75), (0.0, 0, 1.6), 50, (640, 640))):
        cam = bpy.data.objects.new("C" + tag, bpy.data.cameras.new("C" + tag)); S.link(cam); sc.camera = cam
        cam.data.lens = lens; cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = out.replace(".png", f"_{tag}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
