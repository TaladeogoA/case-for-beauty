import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
MODELS = HERE.parent / "public" / "models"
MODELS.mkdir(parents=True, exist_ok=True)
QUICK = "--quick" in sys.argv

FLOOR_HEIGHT = 3.2
FLOOR_BASE = 0.45
FLOORS = 5
WING_FLOORS = 4
TREE = (-2.9, -3.2)

COLOURS = {
    "band": "#E6CF92",
    "wall": "#F0E8D6",
    "page_white": "#F0E8D6",
    "page_band": "#E6CF92",
    "inner": "#C9BDA6",
    "ceiling": "#D9D0BE",
    "column": "#6A3029",
    "column_upper": "#97695C",
    "tile": "#8F4B33",
    "door": "#3B2A27",
    "roof": "#7E2C27",
    "void": "#17120F",
    "kerb": "#D8CDB8",
    "rail": "#5B2A27",
    "chip": "#B49A86",
    "frame": "#E8E8E4",
    "glass": "#1A2730",
    "paving": "#A99A88",
    "lawn": "#5F7A33",
    "hedge": "#3E7030",
    "cardigan": "#7A563C",
    "pine": "#406024",
    "bark": "#5A4334",
}
STAIN = {"band": 0.42, "wall": 0.13, "page_band": 0.08}
SUN = {"direction": (-0.2, -0.98), "elevation": 23.5, "colour": (1, 0.79, 0.57), "energy": 5.4}
SKY = {"horizon": "#F6E4CA", "zenith": "#A3C2D7", "strength": 1.15}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("world")
rng = np.random.default_rng(7)


def floor_z(k):
    return FLOOR_BASE + k * FLOOR_HEIGHT


def linear(hex_colour):
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ) + (1.0,)


def flat_material(name, colour, roughness=0.85):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = linear(colour)
    shader.inputs["Roughness"].default_value = roughness
    return material


def noise_mix(material, scale, stretch, low, high, first, second, blend="MIX"):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = stretch
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 12
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = low
    ramp.color_ramp.elements[1].position = high
    ramp.color_ramp.elements[0].color = first
    ramp.color_ramp.elements[1].color = second
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    return ramp.outputs["Color"]


def surface_material(key):
    material = flat_material(f"src_{key}", COLOURS[key])
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    base = linear(COLOURS[key])
    dark = tuple(c * 0.9 for c in base[:3]) + (1,)
    colour = noise_mix(material, 1.0, (1, 1, 1), 0.3, 0.7, dark, base)
    if key in STAIN:
        depth = STAIN[key]
        tint = (1 - depth, 1 - depth * 1.05, 1 - depth * 1.15, 1)
        streaks = noise_mix(
            material, 1.6, (3.2, 3.2, 0.22), 0.33, 0.52, tint, (1, 1, 1, 1)
        )
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1
        links.new(colour, mix.inputs[6])
        links.new(streaks, mix.inputs[7])
        colour = mix.outputs[2]
    if key == "tile":
        brick = nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 1
        brick.inputs["Brick Width"].default_value = 0.62
        brick.inputs["Row Height"].default_value = 0.24
        brick.inputs["Mortar Size"].default_value = 0.012
        for socket, factor in (("Color1", 1.1), ("Color2", 0.82), ("Mortar", 0.35)):
            brick.inputs[socket].default_value = tuple(c * factor for c in base[:3]) + (1,)
        coords = nodes.new("ShaderNodeTexCoord")
        split = nodes.new("ShaderNodeSeparateXYZ")
        add = nodes.new("ShaderNodeMath")
        join = nodes.new("ShaderNodeCombineXYZ")
        links.new(coords.outputs["Object"], split.inputs[0])
        links.new(split.outputs[0], add.inputs[0])
        links.new(split.outputs[1], add.inputs[1])
        links.new(add.outputs[0], join.inputs[0])
        links.new(split.outputs[2], join.inputs[1])
        links.new(join.outputs[0], brick.inputs["Vector"])
        colour = brick.outputs["Color"]
    if key == "rail":
        colour = noise_mix(
            material, 26, (1, 1, 1), 0.645, 0.66, base, linear(COLOURS["chip"])
        )
    links.new(colour, shader.inputs["Base Color"])
    return material


class Part:
    def __init__(self, name):
        self.name = name
        self.verts, self.faces, self.keys = [], [], []

    def hexa(self, points, key, skip=()):
        start = len(self.verts)
        self.verts += [tuple(p) for p in points]
        sides = {
            "u0": (0, 1, 3, 2),
            "u1": (4, 6, 7, 5),
            "n0": (0, 4, 5, 1),
            "n1": (2, 3, 7, 6),
            "z0": (0, 2, 6, 4),
            "z1": (1, 5, 7, 3),
        }
        for side, face in sides.items():
            if side not in skip:
                self.faces.append(tuple(start + i for i in face))
                self.keys.append(key)

    def build(self, materials):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        order = list(dict.fromkeys(self.keys))
        for key in order:
            mesh.materials.append(materials[key])
        mesh.polygons.foreach_set("material_index", [order.index(k) for k in self.keys])
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(ob)
        return ob


class Wall:
    def __init__(self, start, end):
        self.origin = np.array(start, float)
        direction = np.array(end, float) - self.origin
        self.length = float(np.linalg.norm(direction))
        self.along = direction / self.length
        self.out = np.array([self.along[1], -self.along[0]])

    def point(self, u, n, z):
        x, y = self.origin + self.along * u + self.out * n
        return (x, y, z)

    def box(self, part, key, u, n, z, skip=()):
        points = [self.point(a, b, c) for a in u for b in n for c in z]
        part.hexa(points, key, skip)


court = Part("court")
rails = Part("rails")
rail_near = Part("rail_near")
screens = Part("screens")
glass = Part("glass")
page = Part("page_wall")
lawn = Part("lawn")
ground = Part("ground")

ENDS = ("u0", "u1")
CAPS = ("z0", "z1")


def ground_box(part, key, x, y, z, skip=("z0",)):
    part.hexa([(a, b, c) for a in x for b in y for c in z], key, skip)


def rail(wall, part, u0, u1, z, n=-0.06):
    for height in (0.12, 0.74, 0.92, 1.10):
        wall.box(part, "rail", (u0, u1), (n - 0.022, n + 0.022), (z + height - 0.02, z + height + 0.02), ENDS)
    for u in np.arange(u0 + 0.06, u1, 0.135):
        wall.box(part, "rail", (u - 0.011, u + 0.011), (n - 0.011, n + 0.011), (z + 0.1, z + 0.74), CAPS)
    for u in np.arange(u0, u1 + 0.01, 1.45):
        wall.box(part, "rail", (u - 0.024, u + 0.024), (n - 0.024, n + 0.024), (z, z + 1.1), CAPS)


def screen(wall, u0, u1, z0, z1, n, pitch=0.2, bar=0.055, depth=0.12):
    for u in np.arange(u0, u1 + 0.01, pitch):
        wall.box(screens, "frame", (u - bar / 2, u + bar / 2), (n - depth, n), (z0, z1), CAPS)
    for z in np.arange(z0, z1 + 0.01, pitch):
        wall.box(screens, "frame", (u0, u1), (n - depth, n), (z - bar / 2, z + bar / 2), ENDS)


def window(wall, u, z, width=2.2, height=1.25, columns=4, rows=3):
    wall.box(glass, "glass", (u, u + width), (-0.02, 0.012), (z, z + height), ("n0", "u0", "u1", "z0", "z1"))
    for i in range(columns + 1):
        x = u + width * i / columns
        wall.box(screens, "frame", (x - 0.025, x + 0.025), (0, 0.05), (z, z + height), ("n0",))
    for i in range(rows + 1):
        y = z + height * i / rows
        wall.box(screens, "frame", (u, u + width), (0, 0.05), (y - 0.025, y + 0.025), ("n0",))


def cylinder(part, key, x, y, radius, z0, z1, sides=32):
    start = len(part.verts)
    for z in (z0, z1):
        for i in range(sides):
            angle = 2 * math.pi * i / sides
            part.verts.append((x + radius * math.cos(angle), y + radius * math.sin(angle), z))
    for i in range(sides):
        j = (i + 1) % sides
        part.faces.append((start + i, start + j, start + sides + j, start + sides + i))
        part.keys.append(key)


def main_block():
    wall = Wall((-6.5, 0), (5, 0))
    end = wall.length
    top = floor_z(FLOORS)
    for k in range(FLOORS + 1):
        z = floor_z(k)
        is_roof = k == FLOORS
        wall.box(court, "band", (0, end), (-0.3, 0), (z - 0.72, z + (0.55 if is_roof else 0.08)))
        wall.box(court, "ceiling", (0, end), (-5, -0.3), (z - 0.3, z))
        if is_roof:
            wall.box(court, "ceiling", (0, end), (-5, -0.1), (z - 0.3, z - 0.05))
            continue
        above = z + FLOOR_HEIGHT
        rail(wall, rails, 0.05, 8.05, z)
        rail(wall, rails, 8.8, end, z)
        for u in ((0, 1.6), (2.6, 3.7), (5.2, 8.6)):
            wall.box(court, "inner", u, (-3.2, -3.0), (z, above))
        wall.box(court, "inner", (1.6, 2.6), (-3.2, -3.0), (z + 2.1, above))
        wall.box(court, "inner", (3.7, 5.2), (-3.2, -3.0), (z, z + 0.5))
        wall.box(court, "inner", (3.7, 5.2), (-3.2, -3.0), (z + 2.6, above))
        wall.box(court, "door", (6.2, 7.1), (-3.0, -2.97), (z, z + 2.1))
        screen(wall, 3.7, 5.2, z + 0.5, z + 2.6, -3.0)
        court.hexa(
            [
                wall.point(u, n, height)
                for u, step in ((0.5, z), (3.6, z + 1.6))
                for n in (-2.9, -1.7)
                for height in (step - 0.28, step)
            ],
            "inner",
        )
        wall.box(court, "inner", (8.4, 8.7), (-3.2, -0.3), (z, above))
        wall.box(court, "inner", (8.7, end), (-3.2, -3.0), (z, z + 0.9))
        wall.box(court, "inner", (8.7, end), (-3.2, -3.0), (z + 2.3, above))
    wall.box(court, "column", (8.05, 8.8), (-0.55, 0.12), (0, top - 0.1))
    wall.box(court, "inner", (-0.3, 0), (-5, 0), (0, top))
    eave = top + 0.4
    for (xa, ha), (xb, hb) in (((-7.2, 0.1), (-0.8, 2.3)), ((-0.8, 2.3), (5.6, 0.1))):
        court.hexa(
            [(x, y, z) for x, h in ((xa, ha), (xb, hb)) for y in (0.7, 0.9) for z in (eave, eave + h)],
            "door",
        )
    for a, b in (((-7.7, 0), (-0.8, 2.55)), ((-0.8, 2.55), (6.1, 0))):
        court.hexa(
            [(x, y, eave + h + d) for x, h in (a, b) for y in (0.1, 12) for d in (0, 0.12)],
            "roof",
        )


def page_side():
    wall = Wall((5, 0), (9.0, -5.3))
    end = wall.length
    top = floor_z(FLOORS)
    wall.box(page, "page_white", (0, end), (-0.3, 0), (0, top), CAPS)
    for k in range(FLOORS):
        z = (floor_z(k) - 0.72, floor_z(k) + 0.02)
        if k in (2, 3):
            wall.box(page, "page_band", (0, end), (-0.1, 0.05), z)
        else:
            wall.box(court, "band", (0, end), (-0.1, 0.05), z)
    wall.box(court, "band", (-0.3, end + 0.75), (-0.6, 0.62), (top - 0.35, top + 1.0))
    cylinder(court, "column_upper", 9.12, -5.45, 0.33, 4.4, top - 0.3)
    cylinder(court, "column", 9.12, -5.45, 0.335, 0, 4.4)

    side = Wall((9.3, -5.6), (15, -5.6))
    side.box(court, "wall", (0, side.length), (-0.3, 0), (0, top))
    side.box(court, "band", (0, side.length), (-0.4, 0.5), (top - 0.35, top + 1.0))
    for k in range(FLOORS):
        side.box(court, "band", (0, side.length), (-0.1, 0.05), (floor_z(k) - 0.72, floor_z(k) + 0.02))
        window(side, 0.5, floor_z(k) + 1.1)


def tower():
    wall = Wall((10.6, -7.2), (10.6, -12.2))
    end = wall.length
    wall.box(court, "tile", (0, end), (-5, 0), (9.6, 20.5))
    wall.box(court, "tile", (0, 0.45), (-5, 0), (0, 9.6))
    wall.box(court, "tile", (end - 0.45, end), (-5, 0), (0, 9.6))
    wall.box(court, "void", (0.45, end - 0.45), (-0.5, -0.4), (0, 9.6))
    screen(wall, 0.45, end - 0.45, 0.3, 9.6, -0.02, pitch=0.36, bar=0.15, depth=0.2)


def left_wing():
    wall = Wall((-6.5, -15), (-6.5, 0))
    top = floor_z(WING_FLOORS)
    for k in range(WING_FLOORS + 1):
        z = floor_z(k)
        is_roof = k == WING_FLOORS
        wall.box(court, "band", (0, wall.length), (-0.3, 0), (z - 0.72, z + (0.7 if is_roof else 0.08)))
        wall.box(court, "ceiling", (0, wall.length), (-2.8, -0.3), (z - 0.3, z))
        if is_roof:
            continue
        if k == 1:
            rail(wall, rails, 4.6, 10.4, z)
            rail(wall, rail_near, 10.4, 13.3, z)
            rail(wall, rails, 13.3, wall.length, z)
        else:
            rail(wall, rails, 4.6, wall.length, z)
        wall.box(court, "wall", (0, wall.length), (-3, -2.6), (z, z + FLOOR_HEIGHT))
        for u in (6.0, 10.8):
            wall.box(court, "column", (u, u + 1), (-2.6, -2.56), (z, z + 2.1))
    for u in (4.6, 9.8, 14.6):
        wall.box(court, "column", (u - 0.2, u + 0.2), (-0.42, 0.04), (0, top))

    bay = Wall((-6.2, -15), (-6.2, -10.4))
    bay.box(court, "wall", (0, bay.length), (-3, 0), (0, top))
    bay.box(court, "band", (0, bay.length), (-3, 0.15), (top - 0.4, top + 0.8))
    for k in range(WING_FLOORS):
        bay.box(court, "band", (0, bay.length), (0, 0.06), (floor_z(k) - 0.72, floor_z(k) + 0.02))
        window(bay, 1.1, floor_z(k) + 0.95, 2.4, 1.4)


def surroundings():
    ground_box(court, "band", (17, 24), (-24, -5.9), (0, 8.6))
    ground_box(court, "wall", (16.9, 17), (-24, -6), (0, 6.2))
    for y in np.arange(-23, -7, 2.6):
        ground_box(court, "door", (16.75, 16.9), (y, y + 1.7), (2.6, 5.4))
    ground_box(ground, "paving", (-40, 40), (-50, 25), (-0.2, 0), ("z0", "u0", "u1", "n0", "n1"))
    for (x0, x1), (y0, y1) in (((-5.0, 3.6), (-7.4, -0.75)), ((5.0, 9.6), (-13, -6.6))):
        ground_box(court, "kerb", (x0, x1), (y0, y1), (0, 0.16))
        ground_box(lawn, "lawn", (x0 + 0.15, x1 - 0.15), (y0 + 0.15, y1 - 0.15), (0.1, 0.19))


def cardigan():
    wall = Wall((-6.5, 0), (5, 0))
    columns, rows, width, drop = 14, 12, 0.5, 0.55
    top, verts = floor_z(1) + 1.10, []
    for j in range(rows + 1):
        t = j / rows * 2 - 1
        for i in range(columns + 1):
            a = i / columns - 0.5
            fold = 0.016 * math.sin(a * 19 + 1.2) * abs(t)
            length = drop if t < 0 else drop * 0.55
            offset = (0.075 + 0.015 * abs(t)) * math.tanh(-t * 8)
            verts.append(wall.point(5.7 + a * width * (1 + 0.1 * abs(t)), -0.06 + offset + fold, top + 0.035 - abs(t) * length))
    stride = columns + 1
    faces = [
        (j * stride + i, j * stride + i + 1, (j + 1) * stride + i + 1, (j + 1) * stride + i)
        for j in range(rows)
        for i in range(columns)
    ]
    mesh = bpy.data.meshes.new("cardigan")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(flat_material("mat_cardigan", COLOURS["cardigan"], 1.0))
    mesh.materials[0].use_backface_culling = False
    mesh.shade_smooth()
    ob = bpy.data.objects.new("cardigan", mesh)
    scene.collection.objects.link(ob)
    return ob


def unit(vectors):
    return vectors / (np.linalg.norm(vectors, axis=-1, keepdims=True) + 1e-9)


def needles(points, directions, lengths, radius):
    count = len(points)
    directions = unit(directions)
    a = unit(np.cross(directions, rng.normal(size=(count, 3))))
    b = unit(np.cross(directions, a))
    corners = [
        points + (a * math.cos(t) + b * math.sin(t)) * radius
        for t in (0, 2.0944, 4.18879)
    ]
    tips = points + directions * lengths[:, None]
    verts = np.stack(corners + [tips], 1).reshape(-1, 3)
    base = np.arange(count)[:, None] * 4
    faces = np.concatenate([base + np.array(f) for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3))], 1).reshape(-1, 3)
    return verts, faces


def curved_needles(points, directions, lengths, radius):
    count = len(points)
    directions = unit(directions)
    a = unit(np.cross(directions, rng.normal(size=(count, 3))))
    b = unit(np.cross(directions, a))
    lift = np.array([0, 0, 1.0]) * lengths[:, None]
    rings = [
        points + directions * lengths[:, None] * t + lift * rise + (a * math.cos(angle) + b * math.sin(angle)) * radius * width
        for t, rise, width in ((0, 0, 0.8), (0.5, 0.04, 1))
        for angle in (0, 2.0944, 4.18879)
    ]
    tips = points + directions * lengths[:, None] + lift * 0.25
    verts = np.stack(rings + [tips], 1).reshape(-1, 3)
    corners = [(i, (i + 1) % 3) for i in range(3)]
    pattern = [f for i, j in corners for f in ((i, j, j + 3), (i, j + 3, i + 3), (i + 3, j + 3, 6))]
    base = np.arange(count)[:, None] * 7
    return verts, np.concatenate([base + np.array(f) for f in pattern], 1).reshape(-1, 3)


def merge(chunks):
    verts, faces, offset = [], [], 0
    for v, f in chunks:
        verts.append(v)
        faces.append(f + offset)
        offset += len(v)
    return np.concatenate(verts), np.concatenate(faces)


def stick(path, radii):
    path = np.array(path)
    forward = unit(np.gradient(path, axis=0))
    side = unit(np.cross(forward, [0, 0, 1.0]))
    up = np.cross(side, forward)
    rings = [
        path + (side * math.cos(t) + up * math.sin(t)) * np.array(radii)[:, None]
        for t in (0, 2.0944, 4.18879)
    ]
    verts = np.stack(rings, 1).reshape(-1, 3)
    faces = []
    for i in range(len(path) - 1):
        for j in range(3):
            p, q = i * 3 + j, i * 3 + (j + 1) % 3
            faces += [(p, q, q + 3), (p, q + 3, p + 3)]
    return verts, np.array(faces)


def branch(angle, length, density, tufts, radius, reach, build):
    outward = np.array([math.cos(angle), math.sin(angle), 0])
    side = np.array([-outward[1], outward[0], 0])
    up = np.array([0, 0, 1.0])

    def along(t):
        t = np.atleast_1d(t)[:, None]
        lift = 0.10 * t - 0.16 * np.sin(t * math.pi) + 0.26 * t**3
        return outward * t * length + up * lift * length

    t = np.linspace(0.18, 1, density)
    points, directions, lengths = [], [], []
    taper = 0.55 * np.sin(np.clip(t, 0, 1) ** 0.8 * math.pi) + 0.55
    for sign in (-1, 1):
        points.append(along(t))
        directions.append(
            side * sign * rng.uniform(0.7, 1.1, (density, 1))
            + outward * rng.uniform(0.35, 0.8, (density, 1))
            + up * rng.uniform(0.3, 0.95, (density, 1))
        )
        lengths.append(reach * taper * rng.uniform(0.75, 1.2, density) * length)
    count = tufts
    points.append(along(rng.uniform(0.72, 1, count)))
    directions.append(outward + rng.normal(size=(count, 3)) * 0.42 + up * 0.55)
    lengths.append(rng.uniform(0.14, 0.27, count) * length)
    leaves = build(np.concatenate(points), np.concatenate(directions), np.concatenate(lengths), radius)
    wood = stick(along(np.linspace(0, 0.97, 5)), np.linspace(0.021, 0.006, 5))
    return leaves, wood


def shade(mesh, amounts):
    colours = mesh.color_attributes.new(name="Shade", type="FLOAT_COLOR", domain="POINT")
    values = np.ones((len(amounts), 4))
    values[:, :3] = np.clip(amounts, 0, 1)[:, None]
    colours.data.foreach_set("color", values.ravel())
    mesh.color_attributes.active_color = colours


def pine_object(name, leaves, wood=None):
    verts, faces = leaves
    indices = np.zeros(len(faces), dtype=int)
    if wood is not None:
        wood_verts, wood_faces = wood
        faces = np.concatenate([faces, wood_faces + len(verts)])
        verts = np.concatenate([verts, wood_verts])
        indices = np.concatenate([indices, np.ones(len(wood_faces), dtype=int)])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.materials.append(MATERIALS["pine"])
    mesh.materials.append(MATERIALS["bark"])
    mesh.polygons.foreach_set("material_index", indices)
    mesh.shade_smooth()
    if name == "pine_tip":
        shade(mesh, np.ones(len(verts)))
    else:
        reach = np.hypot(verts[:, 0], verts[:, 1])
        stride = 7 if name.startswith("pine_whorl") else 4
        root = np.arange(len(verts)) % stride < 3
        root[len(leaves[0]) :] = False
        shade(mesh, (0.2 + 0.95 * reach) * np.where(root, 0.35, 1))
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    return ob


def whorl(name, density, tufts, radius, reach, build=needles, shoots=0, branches=6):
    parts = [
        branch(
            2 * math.pi * i / branches + rng.normal() * 0.12,
            rng.uniform(0.72, 1.08),
            density,
            tufts,
            radius,
            reach,
            build,
        )
        for i in range(branches)
    ]
    leaves = [p[0] for p in parts]
    if shoots:
        angle = rng.uniform(0, 2 * math.pi, shoots)
        outward = np.stack([np.cos(angle), np.sin(angle), np.zeros(shoots)], 1)
        points = outward * rng.uniform(0.1, 0.65, shoots)[:, None]
        points[:, 2] = rng.uniform(-0.12, 0.12, shoots)
        directions = outward + rng.normal(size=(shoots, 3)) * 0.5 + [0, 0, 0.75]
        leaves.append(needles(points, directions, rng.uniform(0.12, 0.22, shoots), radius))
    return pine_object(name, merge(leaves), merge([p[1] for p in parts]))


def pine():
    objects = [whorl(f"pine_whorl_{letter}", 10, 9, 0.022, 0.31, curved_needles) for letter in "abc"]
    objects.append(whorl("pine_dense", 22, 30, 0.012, 0.25, shoots=170))

    count = 16
    directions = rng.normal(size=(count, 3)) * [0.45, 0.45, 0.15] + [0, 0, 1.0]
    tip = needles(np.zeros((count, 3)) + [0, 0, -0.02], directions, rng.uniform(0.14, 0.34, count), 0.011)
    objects.append(pine_object("pine_tip", tip))

    rings, sides = 9, 10
    heights = np.linspace(0, 1, rings)
    verts = [
        ((1 - h) ** 0.8 * math.cos(2 * math.pi * s / sides), (1 - h) ** 0.8 * math.sin(2 * math.pi * s / sides), h)
        for h in heights
        for s in range(sides)
    ]
    faces = [
        (r * sides + s, r * sides + (s + 1) % sides, (r + 1) * sides + (s + 1) % sides, (r + 1) * sides + s)
        for r in range(rings - 1)
        for s in range(sides)
    ]
    mesh = bpy.data.meshes.new("pine_trunk")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(MATERIALS["bark"])
    mesh.shade_smooth()
    trunk = bpy.data.objects.new("pine_trunk", mesh)
    scene.collection.objects.link(trunk)
    objects.append(trunk)
    return objects


def hedge():
    spots = [(x, -6.95) for x in np.arange(-4.5, 3.4, 0.62)]
    spots += [(3.1, y) for y in np.arange(-6.4, -1, 0.62)]
    spots += [(9.9, y) for y in np.arange(-12.4, -6, 0.8)]
    chunks = []
    for x, y in spots:
        size, count = rng.uniform(0.8, 1.4 if x > 9 else 1.05), 120
        out = unit(rng.normal(size=(count, 3)))
        out[:, 2] = np.abs(out[:, 2])
        points = out * [0.48, 0.48, 0.58] * size * rng.uniform(0.45, 1, (count, 1)) + [x, y, 0.18]
        chunks.append(needles(points, out + rng.normal(size=(count, 3)) * 0.5, rng.uniform(0.09, 0.18, count), 0.028))
    verts, faces = merge(chunks)
    mesh = bpy.data.meshes.new("hedge")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.materials.append(MATERIALS["hedge"])
    shade(mesh, 0.35 + 0.9 * verts[:, 2])
    ob = bpy.data.objects.new("hedge", mesh)
    scene.collection.objects.link(ob)
    return ob


def add_lights():
    elevation = math.radians(SUN["elevation"])
    x, y = np.array(SUN["direction"]) / np.linalg.norm(SUN["direction"]) * math.cos(elevation)
    light = bpy.data.lights.new("sun", "SUN")
    light.energy, light.color, light.angle = SUN["energy"], SUN["colour"], math.radians(0.6)
    sun = bpy.data.objects.new("sun", light)
    sun.rotation_euler = Vector((x, y, math.sin(elevation))).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)

    scene.world.use_nodes = True
    nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
    coords, split = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = linear(SKY["horizon"])
    ramp.color_ramp.elements[1].color = linear(SKY["zenith"])
    ramp.color_ramp.elements[1].position = 0.8
    links.new(coords.outputs["Generated"], split.inputs[0])
    links.new(split.outputs[2], ramp.inputs[0])
    links.new(ramp.outputs[0], nodes["Background"].inputs[0])
    nodes["Background"].inputs[1].default_value = SKY["strength"]
    return sun


def smooth(light, position, normal, reach=0.45):
    for step in (1, 2, 4, 8, 16):
        total = light.copy()
        weights = np.ones(light.shape[:2], dtype=np.float32)
        for dy in (-step, 0, step):
            for dx in (-step, 0, step):
                if not (dx or dy):
                    continue
                shift = ((dy, dx), (0, 1))
                distance = ((np.roll(position, *shift) - position) ** 2).sum(2)
                facing = (np.roll(normal, *shift) * normal).sum(2) > 0.9
                weight = np.exp(-distance / reach**2) * facing
                total += np.roll(light, *shift) * weight[..., None]
                weights += weight
        light = total / weights[..., None]
    return light


def pixels(image):
    values = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(image.size[1], image.size[0], 4)


def bake_pass(ob, label, size, samples, kind="DIFFUSE", parts=frozenset()):
    image = bpy.data.images.new(f"{ob.name}_{label}", size, size, float_buffer=True)
    for slot in ob.material_slots:
        nodes = slot.material.node_tree.nodes
        target = nodes.new("ShaderNodeTexImage")
        target.image = image
        nodes.active = target
    scene.cycles.samples = samples
    options = {"pass_filter": set(parts)} if parts else {}
    if kind == "NORMAL":
        options["normal_space"] = "OBJECT"
    bpy.ops.object.bake(type=kind, **options)
    return pixels(image)[..., :3]


def stored_image(name, linear_rgb):
    encoded = np.where(
        linear_rgb <= 0.0031308,
        linear_rgb * 12.92,
        1.055 * np.maximum(linear_rgb, 1e-6) ** (1 / 2.4) - 0.055,
    )
    size = linear_rgb.shape[0]
    image = bpy.data.images.new(name, size, size)
    image.pixels.foreach_set(np.dstack([np.clip(encoded, 0, 1), np.ones((size, size))]).astype(np.float32).ravel())
    image.pack()
    return image


def bake(ob, size, material_name, roughness, sun, samples, reach=0.45):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    ob.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0015)
    bpy.ops.object.mode_set(mode="OBJECT")

    scene.render.engine = "CYCLES"
    scene.render.bake.margin = 6
    colour = bake_pass(ob, "colour", size, 4, parts={"COLOR"})
    bounce = bake_pass(ob, "bounce", size, samples, parts={"INDIRECT"})
    sun.hide_render = True
    sky = bake_pass(ob, "sky", size, samples, parts={"DIRECT"})
    sun.hide_render = False
    position = bake_pass(ob, "position", size, 1, "POSITION")
    normal = bake_pass(ob, "normal", size, 1, "NORMAL") * 2 - 1
    glow = colour * smooth(bounce + sky, position, normal, reach)
    level = glow.mean(2, keepdims=True) + 1e-4
    glow *= np.clip((level / 0.3) ** 0.3, 0.3, 1.1)
    grey = glow.mean(2, keepdims=True)
    glow += (grey - glow) * 0.4 * np.clip(1 - grey / 0.08, 0, 1)
    strength = float(np.percentile(glow, 99.9))

    material = bpy.data.materials.new(material_name)
    material.use_nodes = True
    material.use_backface_culling = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Emission Strength"].default_value = strength
    for socket, label, values in (
        ("Base Color", "colour", colour),
        ("Emission Color", "light", glow / strength),
    ):
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = stored_image(f"{ob.name}_{label}_map", values)
        links.new(texture.outputs["Color"], shader.inputs[socket])
    blocker = nodes.new("ShaderNodeTexImage")
    blocker.image = stored_image(f"{ob.name}_no_ambient", np.zeros((4, 4, 3)))
    blocker.image.colorspace_settings.name = "Non-Color"
    group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    output = nodes.new("ShaderNodeGroup")
    output.node_tree = group
    links.new(blocker.outputs["Color"], output.inputs["Occlusion"])
    ob.data.materials.clear()
    ob.data.materials.append(material)


def export(path, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_image_format="WEBP",
        export_image_quality=90,
        export_vertex_color="ACTIVE",
    )


MATERIALS = {
    "pine": flat_material("mat_pine", COLOURS["pine"], 0.95),
    "bark": flat_material("mat_bark", COLOURS["bark"], 0.9),
    "hedge": flat_material("mat_hedge", COLOURS["hedge"], 0.6),
}
main_block()
page_side()
tower()
left_wing()
surroundings()

surfaces = {
    key: surface_material(key)
    for key in ("band", "wall", "inner", "ceiling", "column", "column_upper", "tile", "door", "roof", "void", "kerb", "rail", "page_white", "page_band")
}
court_ob = court.build(surfaces)
rail_near_ob = rail_near.build(surfaces)
page_ob = page.build(surfaces)
plain = [
    rails.build({"rail": flat_material("mat_rails", COLOURS["rail"], 0.5)}),
    screens.build({"frame": flat_material("mat_screens", COLOURS["frame"], 0.5)}),
    glass.build({"glass": flat_material("mat_glass", COLOURS["glass"], 0.12)}),
    lawn.build({"lawn": flat_material("mat_lawn", COLOURS["lawn"], 0.9)}),
    ground.build({"paving": flat_material("mat_ground", COLOURS["paving"], 0.95)}),
    cardigan(),
    hedge(),
]
sun = add_lights()
plain[1].hide_render = plain[2].hide_render = True
plain[2].data.materials[0].use_backface_culling = False
SAMPLES = 8 if QUICK else 24
bake(court_ob, 1024 if QUICK else 2048, "mat_court", 1.0, sun, SAMPLES)
bake(rail_near_ob, 1024, "mat_rail_near", 0.5, sun, SAMPLES)
bake(page_ob, 512, "mat_page", 0.9, sun, SAMPLES * 4, reach=1.6)
pine_parts = pine()

for ob in [court_ob, rail_near_ob, page_ob] + plain + pine_parts:
    ob.data.calc_loop_triangles()
    print("TRIS", ob.name, len(ob.data.loop_triangles))

export(MODELS / "court.glb", [court_ob, rail_near_ob, page_ob] + plain)
export(MODELS / "pine.glb", pine_parts)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "court.blend"), compress=True)
