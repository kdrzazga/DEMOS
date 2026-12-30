import math
import os
import random
import sys

import bmesh
import bpy

SWEETS_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(SWEETS_FOLDER, "..", "..", "..")))

from lib.modelling.shapes import TO_BLENDER, OcclusionBaker, Shape, catmull_rom, ellipsoid, merged, tube

DOMINATING, SUPPORT_ONE, SUPPORT_TWO = (0.0, 0.0), (1.0, 0.0), (0.0, 1.0)
WRAPPER_SLOTS = ("dominating", "support1", "support2")


def stripe_columns(stripes, steps=4, gap=0.05):
    columns = []
    for index, stripe in enumerate(stripes):
        for step in range(steps):
            columns.append(((index + gap + (1.0 - 2.0 * gap) * step / (steps - 1)) / len(stripes), stripe))
    return columns


def signed_power(value, power):
    return math.copysign(abs(value) ** power, value)


def rounded_block(center, radii, power, segments=24, rows=14):
    shape = Shape()
    rings = []
    for row in range(1, rows):
        latitude = math.pi * (row / rows - 0.5)
        ring = []
        for segment in range(segments):
            around = math.tau * segment / segments
            direction = (math.sin(around) * math.cos(latitude), math.sin(latitude), math.cos(around) * math.cos(latitude))
            size = sum(abs(part) ** power for part in direction) ** (-1.0 / power)
            ring.append(shape.add_point([center[axis] + direction[axis] * size * radii[axis] for axis in range(3)]))
        rings.append(ring)
    shape.join_rings(rings)
    shape.close_ring(rings[0], (center[0], center[1] - radii[1], center[2]))
    shape.close_ring(rings[-1], (center[0], center[1] + radii[1], center[2]))
    return shape


class SweetBuilder:
    def __init__(self):
        self.random_generator = random.Random(34)
        self.preview_colors = {"dominating": (0.85, 0.12, 0.16), "support1": (0.97, 0.95, 0.90),
                               "support2": (0.98, 0.78, 0.20), "stick": (0.96, 0.95, 0.92),
                               "chocolate": (0.27, 0.14, 0.07), "foil": (0.80, 0.82, 0.86)}
        self.occlusion = OcclusionBaker(0.10, 0.5, {})
        self.materials = {}
        self.pieces = {}

    def _material(self, slots):
        if slots not in self.materials:
            material = bpy.data.materials.new("sweet_" + "_".join(slots))
            material.use_nodes = True
            nodes, links = material.node_tree.nodes, material.node_tree.links
            surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
            surface.inputs["Roughness"].default_value = 0.35
            sockets = []
            for slot in slots:
                color = nodes.new("ShaderNodeRGB")
                color.outputs[0].default_value = (*(channel ** 2.2 for channel in self.preview_colors[slot]), 1.0)
                sockets.append(color.outputs[0])
            socket = sockets[0]
            for next_socket, attribute_name in zip(sockets[1:], ("weight", "second_weight")):
                attribute = nodes.new("ShaderNodeAttribute")
                attribute.attribute_name = attribute_name
                mix = nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                factor, first, second = (next(item for item in mix.inputs if item.enabled and item.identifier.startswith(name))
                                         for name in ("Factor", "A_", "B_"))
                links.new(attribute.outputs["Fac"], factor)
                links.new(socket, first)
                links.new(next_socket, second)
                socket = next(item for item in mix.outputs if item.enabled)
            links.new(socket, surface.inputs["Base Color"])
            self.materials[slots] = material
        return self.materials[slots]

    def _add_piece(self, part, name, shape, slots):
        mesh = bpy.data.meshes.new(part + "_" + name)
        mesh.from_pydata([TO_BLENDER @ point for point in shape.points], [], shape.faces)
        surface = bmesh.new()
        surface.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(surface, faces=surface.faces)
        surface.to_mesh(mesh)
        surface.free()
        mesh.shade_smooth()
        for attribute_name, values in (("shade", shape.shades), ("weight", shape.weights),
                                       ("second_weight", shape.second_weights)):
            mesh.attributes.new(attribute_name, "FLOAT", "POINT").data.foreach_set("value", values)
        mesh.materials.append(self._material(slots))
        piece = bpy.data.objects.new(part + "_" + name, mesh)
        piece["part"] = part
        piece["slot"], piece["mix_slot"], piece["second_mix_slot"] = slots + slots[:1] * (3 - len(slots))
        bpy.context.scene.collection.objects.link(piece)
        self.pieces.setdefault(part, []).append(piece)

    def _wrapped_core(self):
        core = Shape()
        columns = stripe_columns((DOMINATING, SUPPORT_ONE, DOMINATING, SUPPORT_TWO) * 2, 4)
        rows = 20
        rings = []
        for row in range(rows + 1):
            along = math.sin((row / rows - 0.5) * math.pi)
            bulk = max(0.0, 1.0 - abs(along) ** 2.8) ** 0.48
            radius = 0.030 + 0.170 * bulk
            crease = 0.05 * (1.0 - bulk)
            ring = []
            for fraction, stripe in columns:
                around = math.tau * (fraction + 0.16 * along)
                pleat = 1.0 + crease * math.cos(around * 12.0)
                ring.append(core.add_point((along * 0.255, math.cos(around) * radius * pleat, math.sin(around) * radius * pleat),
                                           0.80 + 0.20 * bulk, *stripe))
            rings.append(ring)
        core.join_rings(rings)
        core.close_ends(rings)
        return core

    def _twisted_end(self, side):
        fan = Shape()
        segments, rows, pleats = 54, 7, 9
        rings = []
        for lining in (0.0, 1.0):
            for step in range(rows + 1):
                along = step / rows if lining == 0.0 else 1.0 - step / rows
                spread = catmull_rom(((0.028,), (0.040,), (0.088,), (0.140,), (0.172,)), along * 4)[0] - lining * 0.007
                ring = []
                for segment in range(segments):
                    around = math.tau * segment / segments
                    fold = math.cos(around * pleats + along * 1.2)
                    radius = spread * (1.0 + 0.24 * along * fold)
                    zigzag = 0.010 * along ** 3 * math.cos(around * pleats * 2.0)
                    tip = DOMINATING if along < 0.60 else SUPPORT_TWO if along < 0.72 else SUPPORT_ONE
                    ring.append(fan.add_point((side * (0.245 + 0.225 * along + zigzag), math.cos(around) * radius,
                                               math.sin(around) * radius * 0.62), 0.82 + 0.18 * fold * along, *tip))
                rings.append(ring)
        fan.join_rings(rings)
        return fan

    def _build_candy(self):
        ends = merged([self._twisted_end(-1.0), self._twisted_end(1.0)])
        self._add_piece("candy", "core", self._wrapped_core(), WRAPPER_SLOTS)
        self._add_piece("candy", "ends", ends, WRAPPER_SLOTS)
        self._add_piece("plain_candy", "core", rounded_block((0.0, 0.0, 0.0), (0.350, 0.240, 0.150), 5.0, 72, 48), ("dominating",))
        wide_ends = merged([self._twisted_end(-1.0), self._twisted_end(1.0)])
        for point in wide_ends.points:
            point.x += math.copysign(0.086, point.x)
        self._add_piece("plain_candy", "ends", wide_ends, WRAPPER_SLOTS)

    def _wrapper_ring(self, wrapper, middle, half_width, half_depth, power, bend, stripe, shade, zigzag=0.0):
        segments = 48
        ring = []
        for segment in range(segments):
            around = math.tau * segment / segments
            sine, cosine = math.sin(around), math.cos(around)
            size = (abs(sine) ** power + abs(cosine) ** power) ** (-1.0 / power)
            height = cosine * size * half_width
            teeth = zigzag * (abs((height / half_width * 4.0) % 2.0 - 1.0) - 0.5)
            ring.append(wrapper.add_point((middle + bend * height + teeth, height, sine * size * half_depth), shade, *stripe))
        return ring

    def _build_choco_bar(self):
        bands = ((-0.415, -0.330, DOMINATING), (-0.330, -0.312, SUPPORT_TWO), (-0.312, -0.285, DOMINATING),
                 (-0.285, -0.020, SUPPORT_ONE), (-0.020, 0.007, DOMINATING), (0.007, 0.025, SUPPORT_TWO),
                 (0.025, 0.120, DOMINATING))
        wrapper = Shape()
        rings = [self._wrapper_ring(wrapper, middle, 0.158, depth, 5.0, 0.0, SUPPORT_TWO, shade, zigzag)
                 for middle, depth, shade, zigzag in ((-0.500, 0.0035, 0.95, 0.020), (-0.485, 0.0050, 0.75, 0.0),
                                                      (-0.470, 0.0045, 1.0, 0.0), (-0.455, 0.0055, 0.75, 0.0),
                                                      (-0.440, 0.0080, 1.0, 0.0))]
        rings.append(self._wrapper_ring(wrapper, -0.428, 0.153, 0.026, 4.0, 0.0, DOMINATING, 0.80))
        for start, end, stripe in bands:
            steps = max(2, round((end - start) / 0.035))
            for step in range(steps + 1):
                middle = start + 0.002 + (end - start - 0.004) * step / steps
                slant = 0.20 * max(0.0, 1.0 - abs(middle + 0.15) / 0.24)
                puff = 0.004 * math.sin((middle + 0.42) / 0.54 * math.pi)
                rings.append(self._wrapper_ring(wrapper, middle, 0.150 + puff, 0.050 + puff, 5.0, slant, stripe, 1.0,
                                                0.030 if stripe is DOMINATING and middle > 0.11 else 0.0))
        rings.append(self._wrapper_ring(wrapper, 0.112, 0.140, 0.040, 5.0, 0.0, DOMINATING, 0.45))
        wrapper.join_rings(rings)
        wrapper.close_ends(rings)
        self._add_piece("choco_bar", "wrapper", wrapper, WRAPPER_SLOTS)

        foil = Shape()
        foil_rings = [self._wrapper_ring(foil, middle, width, depth, 5.0, 0.0, DOMINATING, shade, zigzag)
                      for middle, width, depth, shade, zigzag in ((0.06, 0.143, 0.044, 1.0, 0.0), (0.13, 0.144, 0.046, 0.9, 0.0),
                                                                 (0.150, 0.147, 0.050, 1.1, 0.014), (0.172, 0.149, 0.053, 0.95, 0.022),
                                                                 (0.150, 0.139, 0.041, 0.6, 0.0))]
        foil.join_rings(foil_rings)
        foil.close_ends(foil_rings)
        self._add_piece("choco_bar", "foil", foil, ("foil",))

        chocolate = [rounded_block((0.285, 0.0, -0.006), (0.200, 0.134, 0.026), 9.0, 28, 12)]
        for column in range(3):
            for row in range(2):
                chocolate.append(rounded_block((0.185 + 0.113 * column, -0.065 + 0.130 * row, 0.016),
                                               (0.050, 0.058, 0.026), 5.0, 20, 9))
        self._add_piece("choco_bar", "chocolate", merged(chocolate), ("chocolate",))

    def _build_lollipop(self):
        disc = Shape()
        columns = stripe_columns((DOMINATING, SUPPORT_ONE, DOMINATING, SUPPORT_TWO) * 2, 7)
        rows = 32
        center_y, radius, thickness = 0.20, 0.30, 0.062
        rings = []
        for row in range(1, rows):
            latitude = math.pi * row / rows
            reach = math.sin(latitude) ** 0.62
            depth = signed_power(math.cos(latitude), 0.62) * thickness
            ring = []
            for index, (fraction, stripe) in enumerate(columns):
                around = math.tau * (fraction + 0.62 * reach)
                ridge = 1.0 + 0.10 * math.sin(math.pi * (index % 7) / 6.0) * reach
                ring.append(disc.add_point((math.sin(around) * reach * radius, center_y + math.cos(around) * reach * radius,
                                            depth * ridge), 0.86 + 0.14 * math.sin(math.pi * (index % 7) / 6.0), *stripe))
            rings.append(ring)
        disc.join_rings(rings)
        disc.close_ring(rings[0], (0.0, center_y, thickness))
        disc.close_ring(rings[-1], (0.0, center_y, -thickness))
        self._add_piece("lollipop", "disc", disc, WRAPPER_SLOTS)
        stick = tube([(0.0, 0.0 - 0.5 * step / 6, 0.0) for step in range(7)], [0.018] * 7, 14)
        self._add_piece("lollipop", "stick", stick, ("stick",))
        bow = [ellipsoid((side * 0.062, -0.118, 0.016), (0.056, 0.034, 0.020), 16, 10) for side in (-1.0, 1.0)]
        bow.append(ellipsoid((0.0, -0.118, 0.022), (0.020, 0.024, 0.022), 12, 8))
        for side in (-1.0, 1.0):
            bow.append(tube([(side * 0.008, -0.124, 0.022), (side * 0.034, -0.165, 0.026), (side * 0.046, -0.215, 0.020)],
                            [0.014, 0.017, 0.020], 10, 0.25))
        self._add_piece("lollipop", "bow", merged(bow), ("support1",))

    def build(self):
        self._build_candy()
        self._build_choco_bar()
        self._build_lollipop()
        for index, (part, pieces) in enumerate(self.pieces.items()):
            self.occlusion.bake(pieces)
            root = bpy.data.objects.new("sweet_" + part, None)
            root.empty_display_size = 0.1
            root.location.x = index * 1.3
            bpy.context.scene.collection.objects.link(root)
            for piece in pieces:
                piece.parent = root
            print(part, "triangles", sum(len(polygon.vertices) - 2 for piece in pieces for polygon in piece.data.polygons))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
SweetBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SWEETS_FOLDER, "models", "sweets.blend"), compress=True)
