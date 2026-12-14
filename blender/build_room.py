import bpy, bmesh, math, os, sys
from pathlib import Path
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODELS = ROOT / "public" / "models"
TEXTURES = ROOT / "public" / "textures"
MODELS.mkdir(parents=True, exist_ok=True)
TEXTURES.mkdir(parents=True, exist_ok=True)

HALF_W = 6.0
HALF_D = 9.0
EAVE = 6.0
RIDGE = 10.0
WALL_T = 0.3
FRONT_T = 0.8

SIDE_Z = (4.2, 5.6)
SIDE_Y = (-7.5, 7.5)
SIDE_N = 10
SIDE_MULLION = 0.25

FRONT_Z = (6.3, 7.3)
FRONT_X = (-3.5, 3.5)
FRONT_N = 5
FRONT_MULLION = 0.2

NICHE_HALF_W = 3.0
NICHE_SPRING = 4.0
NICHE_RISE = 1.2
NICHE_DEPTH = 0.5

ATLAS_GRID = 4
ATLAS_CELL = 256

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip('#')
    return tuple(srgb_to_lin(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def link(ob):
    scene.collection.objects.link(ob)
    return ob


def mesh_from(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return link(bpy.data.objects.new(name, me))


def box(name, x0, x1, y0, y1, z0, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_from(name, v, f)


def prism(name, outline_xz, y0, y1):
    n = len(outline_xz)
    v = [(x, y0, z) for x, z in outline_xz] + [(x, y1, z) for x, z in outline_xz]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    ob = mesh_from(name, v, f)
    recalc_outside(ob)
    return ob


def recalc_outside(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def boolean_cut(target, cutter):
    m = target.modifiers.new("cut", 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.solver = 'EXACT'
    m.object = cutter
    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    objs[0].data.name = name
    return objs[0]


def panel_spans(a, b, n, mullion):
    w = ((b - a) - (n - 1) * mullion) / n
    return [(a + i * (w + mullion), a + i * (w + mullion) + w) for i in range(n)]


gable = [(-HALF_W - WALL_T, 0), (HALF_W + WALL_T, 0), (HALF_W + WALL_T, EAVE - 0.2),
         (0, RIDGE + 0.3), (-HALF_W - WALL_T, EAVE - 0.2)]
front = prism("front_wall", gable, HALF_D, HALF_D + FRONT_T)
back = prism("back_wall", gable, -HALF_D - WALL_T, -HALF_D)
left = box("left_wall", -HALF_W - WALL_T, -HALF_W, -HALF_D, HALF_D, 0, EAVE + 0.3)
right = box("right_wall", HALF_W, HALF_W + WALL_T, -HALF_D, HALF_D, 0, EAVE + 0.3)

arch = [(-NICHE_HALF_W, -0.1), (NICHE_HALF_W, -0.1)]
for i in range(25):
    t = math.pi * i / 24
    arch.append((NICHE_HALF_W * math.cos(t), NICHE_SPRING + NICHE_RISE * math.sin(t)))
cutter = prism("niche_cutter", arch, HALF_D - 0.1, HALF_D + NICHE_DEPTH)
boolean_cut(front, cutter)

front_cutters = [box(f"fc{i}", x0, x1, HALF_D - 0.1, HALF_D + FRONT_T + 0.1, FRONT_Z[0], FRONT_Z[1])
                 for i, (x0, x1) in enumerate(panel_spans(*FRONT_X, FRONT_N, FRONT_MULLION))]
boolean_cut(front, join(front_cutters, "front_cutter"))

for wall, sx in ((left, -1), (right, 1)):
    xs = (HALF_W - 0.2, HALF_W + WALL_T + 0.2)
    cs = [box(f"sc{i}", sx * xs[1] if sx < 0 else xs[0], -xs[0] if sx < 0 else xs[1], y0, y1, SIDE_Z[0], SIDE_Z[1])
          for i, (y0, y1) in enumerate(panel_spans(*SIDE_Y, SIDE_N, SIDE_MULLION))]
    boolean_cut(wall, join(cs, "side_cutter"))

walls = join([front, back, left, right], "room_walls")

me = walls.data
bm = bmesh.new()
bm.from_mesh(me)
niche_faces = []
for f in bm.faces:
    c = f.calc_center_median()
    if HALF_D + 0.001 < c.y < HALF_D + NICHE_DEPTH + 0.01 and abs(c.x) < NICHE_HALF_W + 0.01 and c.z < NICHE_SPRING + NICHE_RISE + 0.05:
        niche_faces.append(f)
bmesh.ops.split(bm, geom=niche_faces)
bm.to_mesh(me)
bm.free()
bpy.ops.object.select_all(action='DESELECT')
walls.select_set(True)
bpy.context.view_layer.objects.active = walls
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.object.mode_set(mode='OBJECT')
for v in me.vertices:
    v.select = False
for e in me.edges:
    e.select = False
for p in me.polygons:
    c = p.center
    sel = (HALF_D + 0.001 < c.y < HALF_D + NICHE_DEPTH + 0.01 and abs(c.x) < NICHE_HALF_W + 0.01
           and c.z < NICHE_SPRING + NICHE_RISE + 0.05)
    p.select = sel
    if sel:
        for vi in p.vertices:
            me.vertices[vi].select = True
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='SELECTED')
bpy.ops.object.mode_set(mode='OBJECT')
niche = [o for o in bpy.context.selected_objects if o is not walls][0]
niche.name = "niche"
niche.data.name = "niche"

floor = mesh_from("room_floor", [
    (-HALF_W, -HALF_D, 0), (HALF_W, -HALF_D, 0), (HALF_W, HALF_D, 0),
    (NICHE_HALF_W, HALF_D, 0), (NICHE_HALF_W, HALF_D + NICHE_DEPTH, 0),
    (-NICHE_HALF_W, HALF_D + NICHE_DEPTH, 0), (-NICHE_HALF_W, HALF_D, 0), (-HALF_W, HALF_D, 0),
], [(0, 1, 2, 3, 4, 5, 6, 7)])

roof = mesh_from("roof", [
    (-HALF_W, -HALF_D, EAVE), (0, -HALF_D, RIDGE), (0, HALF_D, RIDGE), (-HALF_W, HALF_D, EAVE),
    (HALF_W, -HALF_D, EAVE), (0, -HALF_D, RIDGE), (0, HALF_D, RIDGE), (HALF_W, HALF_D, EAVE),
], [(0, 3, 2, 1), (4, 5, 6, 7)])

beam_parts = []
slope_len = math.hypot(HALF_W, RIDGE - EAVE)
for sx in (-1, 1):
    d = Vector((-sx * HALF_W, 0, RIDGE - EAVE)).normalized()
    n = Vector((d.z, 0, -d.x)).normalized()
    n = -n if n.z > 0 else n
    for y in (-6.75, -2.25, 2.25, 6.75):
        p0 = Vector((sx * HALF_W, y, EAVE))
        p1 = p0 + d * slope_len
        hw, dep = 0.16, 0.45
        corners = []
        for p in (p0, p1):
            for oy in (-hw, hw):
                for od in (0.0, dep):
                    corners.append(tuple(p + Vector((0, oy, 0)) + n * od))
        v = [corners[i] for i in (0, 2, 6, 4, 1, 3, 7, 5)]
        f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        b = mesh_from(f"beam_{sx}_{y}", v, f)
        recalc_outside(b)
        beam_parts.append(b)
ridge_beam = box("ridge_beam", -0.2, 0.2, -HALF_D, HALF_D, RIDGE - 0.5, RIDGE)
beam_parts.append(ridge_beam)
beams = join(beam_parts, "beams")

centre = Vector((0, 0, EAVE / 2))
for ob in (floor, roof):
    m = ob.data
    for p in m.polygons:
        if p.normal.dot(centre - p.center) < 0:
            p.flip()
    m.update()

glass_quads, glass_uvs = [], []
cell = 1.0 / ATLAS_GRID
k = 0


def atlas_uv(i):
    cx, cy = i % ATLAS_GRID, i // ATLAS_GRID
    u0, v0 = cx * cell, 1 - (cy + 1) * cell
    pad = 0.004
    return [(u0 + pad, v0 + pad), (u0 + cell - pad, v0 + pad), (u0 + cell - pad, v0 + cell - pad), (u0 + pad, v0 + cell - pad)]


for sx in (-1, 1):
    x = sx * (HALF_W + WALL_T / 2)
    for (y0, y1) in panel_spans(*SIDE_Y, SIDE_N, SIDE_MULLION):
        if sx < 0:
            q = [(x, y0, SIDE_Z[0]), (x, y1, SIDE_Z[0]), (x, y1, SIDE_Z[1]), (x, y0, SIDE_Z[1])]
        else:
            q = [(x, y1, SIDE_Z[0]), (x, y0, SIDE_Z[0]), (x, y0, SIDE_Z[1]), (x, y1, SIDE_Z[1])]
        glass_quads.append(q)
        glass_uvs.append(atlas_uv(k % (ATLAS_GRID * ATLAS_GRID)))
        k += 1
yf = HALF_D + FRONT_T / 2
for (x0, x1) in panel_spans(*FRONT_X, FRONT_N, FRONT_MULLION):
    glass_quads.append([(x1, yf, FRONT_Z[0]), (x0, yf, FRONT_Z[0]), (x0, yf, FRONT_Z[1]), (x1, yf, FRONT_Z[1])])
    glass_uvs.append(atlas_uv(k % (ATLAS_GRID * ATLAS_GRID)))
    k += 1

gv, gf = [], []
for q in glass_quads:
    base = len(gv)
    gv += q
    gf.append((base, base + 1, base + 2, base + 3))
glass = mesh_from("glass", gv, gf)
guv = glass.data.uv_layers.new(name="UVMap")
for pi, poly in enumerate(glass.data.polygons):
    for corner, li in enumerate(poly.loop_indices):
        guv.data[li].uv = glass_uvs[pi][corner]
for p in glass.data.polygons:
    if p.normal.dot(Vector((0, 0, p.center.z)) - p.center) < 0:
        p.flip()

B, V, G, R, Y = '#1F3FA8', '#5B2A91', '#1E8C4A', '#C8202F', '#E8B21F'
PAL = [B, V, G, R, Y]
rng = np.random.default_rng(7)
size = ATLAS_GRID * ATLAS_CELL
atlas = np.zeros((size, size, 4), dtype=np.float32)
yy, xx = np.mgrid[0:ATLAS_CELL, 0:ATLAS_CELL].astype(np.float32)
lead_lin = np.array(hex_lin('#1A120C')[:3], dtype=np.float32)
for ci in range(ATLAS_GRID * ATLAS_GRID):
    cx_ = rng.uniform(0.2, 0.8) * ATLAS_CELL
    cy_ = rng.uniform(0.2, 0.8) * ATLAS_CELL
    start = rng.uniform(0, 360)
    n_w = int(rng.integers(5, 8))
    cuts = np.sort(rng.uniform(0, 360, n_w - 1))
    bounds = np.concatenate([[0.0], cuts, [360.0]])
    cols = [PAL[int(i)] for i in rng.permutation(np.resize(np.arange(5), n_w))]
    ang = (np.degrees(np.arctan2(yy - cy_, xx - cx_)) - start) % 360
    rad = np.hypot(yy - cy_, xx - cx_)
    img = np.zeros((ATLAS_CELL, ATLAS_CELL, 3), dtype=np.float32)
    for wi in range(n_w):
        mask = (ang >= bounds[wi]) & (ang < bounds[wi + 1])
        img[mask] = hex_lin(cols[wi])[:3]
    edge = np.zeros_like(ang, dtype=bool)
    for bd in bounds[:-1]:
        dist = np.abs(((ang - bd + 180) % 360) - 180) * np.pi / 180 * rad
        edge |= dist < 2.2
    split_y = rng.uniform(0.35, 0.65) * ATLAS_CELL
    edge |= np.abs(yy - split_y) < 2.5
    edge |= (xx < 6) | (xx > ATLAS_CELL - 7) | (yy < 6) | (yy > ATLAS_CELL - 7)
    img[edge] = lead_lin
    gx, gy = ci % ATLAS_GRID, ci // ATLAS_GRID
    row0 = size - (gy + 1) * ATLAS_CELL
    atlas[row0:row0 + ATLAS_CELL, gx * ATLAS_CELL:(gx + 1) * ATLAS_CELL, :3] = img[::-1]
atlas[..., 3] = 1.0
glass_img = bpy.data.images.new("glass", size, size, alpha=False, float_buffer=False)
glass_img.colorspace_settings.name = 'sRGB'
lin = atlas[..., :3]
srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, None), 1 / 2.4) - 0.055)
atlas[..., :3] = srgb
glass_img.pixels.foreach_set(atlas.ravel())
glass_img.filepath_raw = str(TEXTURES / "glass.webp")
glass_img.file_format = 'WEBP'
glass_img.save()
glass_img.pack()

timber_w = 512
tx = np.arange(timber_w)
board = (tx % 32)
tcol = np.where(board < 2, 0.0, 1.0)
noise = rng.normal(0, 0.035, timber_w)
base = np.array(hex_lin('#6A4A34')[:3])
dark = np.array(hex_lin('#3E2A1D')[:3])
rowc = np.outer(tcol * (1 + noise), base) + np.outer(1 - tcol, dark)
rowc = np.clip(rowc, 0, 1)
timber = np.zeros((64, timber_w, 4), dtype=np.float32)
timber[..., :3] = rowc[None, :, :]
timber[..., 3] = 1
timber[..., :3] = np.where(timber[..., :3] <= 0.0031308, timber[..., :3] * 12.92, 1.055 * np.power(timber[..., :3], 1 / 2.4) - 0.055)
timber_img = bpy.data.images.new("timber", timber_w, 64, alpha=False)
timber_img.pixels.foreach_set(timber.ravel())
timber_img.pack()

room = [walls, niche, floor, roof, beams]
for ob in room:
    m = ob.data
    if "UVMap" not in m.uv_layers:
        m.uv_layers.new(name="UVMap")
    uv0 = m.uv_layers["UVMap"]
    for poly in m.polygons:
        nrm = poly.normal
        ax = max(range(3), key=lambda i: abs(nrm[i]))
        for li in poly.loop_indices:
            co = m.vertices[m.loops[li].vertex_index].co
            if ob is roof:
                u, v = co.y / 2.0, math.hypot(co.x, co.z - EAVE) / 2.0
            elif ax == 0:
                u, v = co.y / 2.0, co.z / 2.0
            elif ax == 1:
                u, v = co.x / 2.0, co.z / 2.0
            else:
                u, v = co.x / 2.0, co.y / 2.0
            uv0.data[li].uv = (u, v)
    m.uv_layers.new(name="Lightmap")
    m.uv_layers["Lightmap"].active = True

bpy.ops.object.select_all(action='DESELECT')
for ob in room:
    ob.select_set(True)
bpy.context.view_layer.objects.active = walls
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01, scale_to_bounds=False)
bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=0.01)
bpy.ops.object.mode_set(mode='OBJECT')
for ob in room:
    ob.data.uv_layers["UVMap"].active_render = True
    ob.data.uv_layers["Lightmap"].active = True

ao_img = bpy.data.images.new("room_ao", 1024, 1024, alpha=False)
ao_img.colorspace_settings.name = 'Non-Color'

grp = bpy.data.node_groups.new("glTF Material Output", 'ShaderNodeTree')
grp.interface.new_socket("Occlusion", in_out='INPUT', socket_type='NodeSocketFloat')
grp.nodes.new('NodeGroupInput')


def make_mat(name, hexcol, rough, base_img=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if base_img:
        uvb = nt.nodes.new('ShaderNodeUVMap')
        uvb.uv_map = "UVMap"
        tb = nt.nodes.new('ShaderNodeTexImage')
        tb.image = base_img
        nt.links.new(uvb.outputs["UV"], tb.inputs["Vector"])
        nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = hex_lin(hexcol)
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "Lightmap"
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = ao_img
    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = grp
    nt.links.new(sep.outputs["Red"], g.inputs["Occlusion"])
    nt.nodes.active = tex
    return m


mats = {
    "walls": make_mat("mat_wall", "#EEE6D6", 0.95),
    "niche": make_mat("mat_niche", "#F3ECDE", 0.95),
    "floor": make_mat("mat_floor", "#6B5646", 0.85),
    "roof": make_mat("mat_timber", None, 0.8, timber_img),
    "beams": make_mat("mat_beam", "#D6CBB8", 0.9),
}
for key, ob in (("walls", walls), ("niche", niche), ("floor", floor), ("roof", roof), ("beams", beams)):
    ob.data.materials.clear()
    ob.data.materials.append(mats[key])

mg = bpy.data.materials.new("mat_glass")
mg.use_nodes = True
nt = mg.node_tree
bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
tg = nt.nodes.new('ShaderNodeTexImage')
tg.image = glass_img
nt.links.new(tg.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 2.0
glass.data.materials.append(mg)

world = bpy.data.worlds.new("World")
scene.world = world
world.light_settings.distance = 3.0
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get("AO_SAMPLES", "2048"))
scene.render.bake.margin = 8

bpy.ops.object.select_all(action='DESELECT')
for ob in room:
    ob.select_set(True)
bpy.context.view_layer.objects.active = walls
bpy.ops.object.bake(type='AO', margin=8, use_clear=True)


def smooth_ao(img, radius=4, spatial=1.5, tonal=0.2, passes=1):
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    ao = px[:, :, 0].copy()
    for _ in range(passes):
        padded = np.pad(ao, radius, mode='edge')
        total = np.zeros_like(ao)
        weights = np.zeros_like(ao)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                near = padded[radius + dy:radius + dy + h, radius + dx:radius + dx + w]
                weight = np.exp(-(dx * dx + dy * dy) / (2 * spatial ** 2) - (near - ao) ** 2 / (2 * tonal ** 2))
                total += near * weight
                weights += weight
        ao = total / weights
    px[:, :, :3] = ao[:, :, None]
    img.pixels.foreach_set(px.ravel())
    img.update()


smooth_ao(ao_img)
ao_img.pack()
for ob in room:
    ob.data.uv_layers["UVMap"].active = True


def add_cam(name, loc, pitch_deg):
    c = bpy.data.cameras.new(name)
    c.lens_unit = 'FOV'
    c.sensor_fit = 'VERTICAL'
    c.angle = math.radians(40)
    o = link(bpy.data.objects.new(name, c))
    o.location = loc
    o.rotation_euler = (math.radians(90 + pitch_deg), 0, 0)
    return o


reading_cam = add_cam("reading_camera", (0, 1.5, 2.8), 0)
arrival_cam = add_cam("arrival_camera", (0, -6.0, 1.7), 12)
scene.camera = reading_cam

for ob in room + [glass]:
    ob.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "room.blend"), compress=True)

bpy.ops.object.select_all(action='DESELECT')
for ob in room + [glass]:
    ob.select_set(True)
bpy.context.view_layer.objects.active = walls
bpy.ops.export_scene.gltf(filepath=str(MODELS / "room.glb"), export_format='GLB', use_selection=True,
                          export_image_format='WEBP', export_image_quality=95, export_cameras=False, export_lights=False,
                          export_texcoords=True, export_normals=True, export_apply=True)
print("BUILT", MODELS / "room.glb")
