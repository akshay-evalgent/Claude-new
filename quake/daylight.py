"""Daylight: a partly cloudy sky (Poly Haven "kloofendal_48d_partly_cloudy_puresky") turned so its sun stands
over the bay to the south-south-west (down the hill, -Y), with the sun clamped out of the picture and a sun
lamp in its place for crisp, clean shadows."""
import math, os
import bpy
from mathutils import Vector

import sets as S

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
HDRI = "kloofendal_48d_partly_cloudy_puresky"
SUN_TEX_AZ, SUN_EL = 145.7, 47.9      # where the sun is in the picture (azimuth from +X towards +Y), degrees
SUN_AZ = -108.0                       # where we want it in the world
ROT = SUN_TEX_AZ - SUN_AZ


def world(sc, strength=1.0, clamp=18.0):
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(A, "hdri", HDRI + ".hdr"), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(ROT))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs["Vector"])
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MINIMUM"
    vm.inputs[1].default_value = (clamp, clamp, clamp)
    nt.links.new(env.outputs["Color"], vm.inputs[0]); nt.links.new(vm.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun, S.collection("Lights"))
    sun.data.energy = 4.2
    sun.data.color = (1.0, 0.93, 0.84)
    sun.data.angle = math.radians(0.6)
    d = Vector((math.cos(math.radians(SUN_EL)) * math.cos(math.radians(SUN_AZ)),
                math.cos(math.radians(SUN_EL)) * math.sin(math.radians(SUN_AZ)), math.sin(math.radians(SUN_EL))))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return {"world": w, "bg": bg.inputs["Strength"], "sun": sun, "dir": d}
