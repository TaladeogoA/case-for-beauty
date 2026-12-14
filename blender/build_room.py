import bpy, bmesh, math, os
from mathutils import Vector

OUT = "/mnt/user-data/outputs/cfb-blender"
os.makedirs(OUT, exist_ok=True)

W, D, H = 8.0, 10.0, 7.0
AP = 2.5
WELL = 0.6

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex_lin(h):
    h = h.lstrip('#')
    return tuple(srgb_to_lin(int(h[i:i+2], 16)) for i in (0, 2, 4)) + (1.0,)

def make_obj(name, quads):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for q in quads:
        vs = [bm.verts.new(v) for v in q]
        bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob

x0, x1 = -W / 2, W / 2
y0, y1 = -D / 2, D / 2
a0, a1 = -AP / 2, AP / 2

floor = make_obj("room_floor", [[(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]])

walls = make_obj("room_walls", [
    [(x0, y1, 0), (x1, y1, 0), (x1, y1, H), (x0, y1, H)],
    [(x1, y0, 0), (x0, y0, 0), (x0, y0, H), (x1, y0, H)],
    [(x0, y0, 0), (x0, y1, 0), (x0, y1, H), (x0, y0, H)],
    [(x1, y1, 0), (x1, y0, 0), (x1, y0, H), (x1, y1, H)],
])

ceiling = make_obj("room_ceiling", [
    [(x0, y0, H), (x0, y1, H), (a0, a1, H), (a0, a0, H)],
    [(x0, y1, H), (x1, y1, H), (a1, a1, H), (a0, a1, H)],
    [(x1, y1, H), (x1, y0, H), (a1, a0, H), (a1, a1, H)],
    [(x1, y0, H), (x0, y0, H), (a0, a0, H), (a1, a0, H)],
])

T = H + WELL
aperture = make_obj("aperture", [
    [(a0, a1, H), (a1, a1, H), (a1, a1, T), (a0, a1, T)],
    [(a1, a0, H), (a0, a0, H), (a0, a0, T), (a1, a0, T)],
    [(a0, a0, H), (a0, a1, H), (a0, a1, T), (a0, a0, T)],
    [(a1, a1, H), (a1, a0, H), (a1, a0, T), (a1, a1, T)],
])

room = [floor, walls, ceiling, aperture]

centre = Vector((0, 0, H / 2))
for ob in room:
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    for f in bm.faces:
        c = f.calc_center_median()
        if ob is aperture:
            inward = Vector((-c.x, -c.y, 0))
        else:
            inward = centre - c
        if f.normal.dot(inward) < 0:
            f.normal_flip()
    bm.to_mesh(me)
    bm.free()
    me.update()

for ob in room:
    me = ob.data
    uv0 = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                u, v = co.y, co.z
            elif ax == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uv0.data[li].uv = (u / 2.0, v / 2.0)
    me.uv_layers.new(name="Lightmap")
    me.uv_layers["Lightmap"].active = True

bpy.ops.object.select_all(action='DESELECT')
for ob in room:
    ob.select_set(True)
bpy.context.view_layer.objects.active = walls
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02, scale_to_bounds=False)
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, margin_method='FRACTION', margin=0.02)
bpy.ops.object.mode_set(mode='OBJECT')
for ob in room:
    ob.data.uv_layers["UVMap"].active_render = True
    ob.data.uv_layers["Lightmap"].active = True

ao_img = bpy.data.images.new("room_ao", 1024, 1024, alpha=False)
ao_img.colorspace_settings.name = 'Non-Color'

grp = bpy.data.node_groups.new("glTF Material Output", 'ShaderNodeTree')
grp.interface.new_socket("Occlusion", in_out='INPUT', socket_type='NodeSocketFloat')
grp.nodes.new('NodeGroupInput')

def make_mat(name, hexcol, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_lin(hexcol)
    bsdf.inputs["Roughness"].default_value = rough
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "Lightmap"
    uvn.location = (-900, -400)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = ao_img
    tex.location = (-650, -400)
    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    sep.location = (-350, -400)
    nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = grp
    g.location = (-100, -400)
    nt.links.new(sep.outputs["Red"], g.inputs["Occlusion"])
    nt.nodes.active = tex
    return m

mat_lime = make_mat("mat_limewash", "#F3EEE6", 0.95)
mat_lat = make_mat("mat_laterite", "#A4553A", 0.9)
floor.data.materials.append(mat_lat)
for ob in (walls, ceiling, aperture):
    ob.data.materials.append(mat_lime)

world = bpy.data.worlds.new("World")
scene.world = world
world.light_settings.distance = 2.5

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 256
scene.render.bake.margin = 8
scene.render.bake.use_clear = True

bpy.ops.object.select_all(action='DESELECT')
for ob in room:
    ob.select_set(True)
bpy.context.view_layer.objects.active = walls
bpy.ops.object.bake(type='AO', margin=8, use_clear=True)

ao_img.filepath_raw = os.path.join(OUT, "room_ao.png")
ao_img.file_format = 'PNG'
ao_img.save()
ao_img.pack()

for ob in room:
    ob.data.uv_layers["UVMap"].active = True

cam = bpy.data.cameras.new("reading_camera")
cam.lens_unit = 'FOV'
cam.angle = math.radians(40)
cam_ob = bpy.data.objects.new("reading_camera", cam)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0, -2.5, 1.7)
cam_ob.rotation_euler = (math.radians(90), 0, 0)
scene.camera = cam_ob

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "room.blend"), compress=True)
print("SAVED")
