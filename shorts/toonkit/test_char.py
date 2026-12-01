import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon
from toon import srgb
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
A = "/tmp/claude-0/-home-user-Claude-new/987a447a-a651-5201-81c1-1a7bd24cbdda/scratchpad/atlas"; os.makedirs(A, exist_ok=True)
hero = toon.make_character("hero", {"shirt": (60, 110, 200), "pants": (50, 50, 60), "hat": ("beanie", (200, 40, 40)), "face": {"brow": 0.03, "blush": True}, "shoes": (240, 240, 235)}, A)
boss = toon.make_character("boss", {"shirt": (230, 225, 210), "coat": (60, 70, 65), "tie": (210, 160, 40), "hat": ("cap", (70, 75, 70)), "glasses": True, "face": {"mustache": (90, 90, 95), "brow": 0.035}, "girth": 1.15}, A)
rival = toon.make_character("rival", {"shirt": (200, 140, 40), "plaid": (120, 60, 20), "hat": ("captain", (30, 40, 80)), "face": {"mustache": (110, 62, 30)}, "height": 1.05}, A)
for ch, x, e in ((hero, -0.9, "happy"), (boss, 0, "worried"), (rival, 0.9, "smug")):
    ch.root.location = (x, 0, 0); toon.rest_pose(ch, 1); toon.set_face(ch, 1, e, False, 1 if ch is hero else 0)
toon.arm(hero, "L", 1, (0.35, -0.15, 1.2))
toon.arm(rival, "R", 1, (-0.25, -0.2, 0.95))
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object
fl.data.materials.append(toon.mat("floor", srgb(150, 110, 75), 0.5))
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.abspath(os.path.join(os.path.dirname(__file__), "../assets/hdri/studio.hdr")))
w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
bpy.ops.object.light_add(type="AREA", location=(-2, -3, 3.5)); L = bpy.context.object; L.data.energy = 500; L.data.size = 3; L.data.color = (1, 0.85, 0.7)
L.rotation_euler = (math.radians(50), 0, math.radians(-35))
bpy.ops.object.camera_add(location=(0, -4.2, 1.2), rotation=(math.radians(86), 0, 0)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 35
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.frame_set(1); sc.render.filepath = "/tmp/claude-0/-home-user-Claude-new/987a447a-a651-5201-81c1-1a7bd24cbdda/scratchpad/char_test.png"
bpy.ops.render.render(write_still=True)
