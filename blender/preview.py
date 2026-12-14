import bpy, math, os, sys
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("PREVIEW_OUT", str(HERE / "previews")))
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(HERE / "room.blend"))
scene = bpy.context.scene

g = bpy.data.objects["glass"]
m = bpy.data.materials.new("glass_preview")
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new('ShaderNodeOutputMaterial')
tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images["glass"]
tr = nt.nodes.new('ShaderNodeBsdfTransparent')
em = nt.nodes.new('ShaderNodeEmission')
em.inputs["Strength"].default_value = float(os.environ.get("GLASS_EMIT", "1.2"))
add = nt.nodes.new('ShaderNodeAddShader')
nt.links.new(tex.outputs["Color"], tr.inputs["Color"])
nt.links.new(tex.outputs["Color"], em.inputs["Color"])
nt.links.new(tr.outputs[0], add.inputs[0])
nt.links.new(em.outputs[0], add.inputs[1])
nt.links.new(add.outputs[0], out.inputs["Surface"])
g.data.materials[0] = m

world = scene.world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.72, 0.66, 1)
bg.inputs["Strength"].default_value = 0.6

sd = bpy.data.lights.new("sun", 'SUN')
sd.energy = 7.0
sd.angle = math.radians(1.0)
sd.color = (1.0, 0.95, 0.86)
sun = bpy.data.objects.new("sun", sd)
scene.collection.objects.link(sun)
d = Vector((0.55, 0.65, -0.52)).normalized()
sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

fill = bpy.data.lights.new("fill", 'AREA')
fill.energy = 1500
fill.size = 6
fo = bpy.data.objects.new("fill", fill)
scene.collection.objects.link(fo)
fo.location = (0, -2, 8)
fo.rotation_euler = (0, 0, 0)

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get("SAMPLES", "40"))
scene.cycles.use_denoising = True
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = float(os.environ.get("EXPOSURE", "0.6"))
scene.render.image_settings.file_format = 'JPEG'

for cam in ("arrival_camera", "reading_camera"):
    scene.camera = bpy.data.objects[cam]
    scene.render.filepath = str(OUT / f"{cam}.jpg")
    bpy.ops.render.render(write_still=True)
print("RENDERED")
