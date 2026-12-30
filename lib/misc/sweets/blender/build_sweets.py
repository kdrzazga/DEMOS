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


class Detail:
    def __init__(self, suffix, stripe_steps, core_rows, fan_segments, fan_rows, wrapper_segments, wrapper_step,
                 block_grid, slab_grid, disc_steps, disc_rows, bow_grid, stick_sides):
        self.suffix = suffix
        self.stripe_steps = stripe_steps
        self.core_rows = core_rows
        self.fan_segments = fan_segments
        self.fan_rows = fan_rows
        self.wrapper_segments = wrapper_segments
        self.wrapper_step = wrapper_step
        self.block_grid = block_grid
        self.slab_grid = slab_grid
        self.disc_steps = disc_steps
        self.disc_rows = disc_rows
        self.bow_grid = bow_grid
        self.stick_sides = stick_sides


FINE = Detail("", 3, 14, 36, 5, 32, 0.07, (16, 6), (24, 8), 4, 20, (12, 6), 8)
LIGHT = Detail("_light", 2, 8, 18, 3, 16, 0.14, (8, 4), (16, 4), 3, 9, (8, 4), 5)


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


def face_away_from_axis(surface):
    for side in (-1.0, 1.0):
        half = [face for face in surface.faces if face.calc_center_median().x * side > 0.0]
        outwardness = sum(face.calc_area() * (face.normal.y * face.calc_center_median().y
                                              + face.normal.z * face.calc_center_median().z) for face in half)
        if outwardness < 0.0:
            bmesh.ops.reverse_faces(surface, faces=half)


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
        if name == "ends":
            surface.normal_update()
            face_away_from_axis(surface)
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

    def _wrapped_core(self, detail):
        core = Shape()
        columns = stripe_columns((DOMINATING, SUPPORT_ONE, DOMINATING, SUPPORT_TWO) * 2, detail.stripe_steps)
        rows = detail.core_rows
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

    def _twisted_end(self, side, detail):
        fan = Shape()
        segments, rows, pleats = detail.fan_segments, detail.fan_rows, 9
        rings = []
        for step in range(rows + 1):
            along = step / rows
            spread = catmull_rom(((0.028,), (0.040,), (0.088,), (0.140,), (0.172,)), along * 4)[0]
            ring = []
            for segment in range(segments):
                around = math.tau * segment / segments
                fold = math.cos(around * pleats)
                radius = spread * (1.0 + 0.24 * along * fold)
                zigzag = 0.012 * along ** 3 * fold
                tip = DOMINATING if along < 0.55 else SUPPORT_TWO if along < 0.75 else SUPPORT_ONE
                ring.append(fan.add_point((side * (0.245 + 0.225 * along + zigzag), math.cos(around) * radius,
                                           math.sin(around) * radius * 0.62), 0.82 + 0.18 * fold * along, *tip))
            rings.append(ring)
        fan.join_rings(rings)
        return fan

    def _build_candy(self, detail):
        part = "candy" + detail.suffix
        self._add_piece(part, "core", self._wrapped_core(detail), WRAPPER_SLOTS)
        self._add_piece(part, "ends", merged([self._twisted_end(side, detail) for side in (-1.0, 1.0)]), WRAPPER_SLOTS)

    def _build_plain_candy(self):
        self._add_piece("plain_candy", "core", rounded_block((0.0, 0.0, 0.0), (0.350, 0.240, 0.150), 5.0, 48, 28), ("dominating",))
        wide_ends = merged([self._twisted_end(side, FINE) for side in (-1.0, 1.0)])
        for point in wide_ends.points:
            point.x += math.copysign(0.086, point.x)
        self._add_piece("plain_candy", "ends", wide_ends, WRAPPER_SLOTS)

    def _wrapper_ring(self, wrapper, middle, half_width, half_depth, power, bend, stripe, shade, zigzag=0.0):
        segments = self.wrapper_segments
        ring = []
        for segment in range(segments):
            around = math.tau * segment / segments
            sine, cosine = math.sin(around), math.cos(around)
            size = (abs(sine) ** power + abs(cosine) ** power) ** (-1.0 / power)
            height = cosine * size * half_width
            teeth = zigzag * (abs((height / half_width * 2.5) % 2.0 - 1.0) - 0.5)
            ring.append(wrapper.add_point((middle + bend * height + teeth, height, sine * size * half_depth), shade, *stripe))
        return ring

    def _build_choco_bar(self, detail):
        part = "choco_bar" + detail.suffix
        self.wrapper_segments = detail.wrapper_segments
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
            steps = max(1, round((end - start) / detail.wrapper_step))
            for step in range(steps + 1):
                middle = start + 0.002 + (end - start - 0.004) * step / steps
                slant = 0.20 * max(0.0, 1.0 - abs(middle + 0.15) / 0.24)
                puff = 0.004 * math.sin((middle + 0.42) / 0.54 * math.pi)
                rings.append(self._wrapper_ring(wrapper, middle, 0.150 + puff, 0.050 + puff, 5.0, slant, stripe, 1.0,
                                                0.030 if stripe is DOMINATING and middle > 0.11 else 0.0))
        rings.append(self._wrapper_ring(wrapper, 0.112, 0.140, 0.040, 5.0, 0.0, DOMINATING, 0.45))
        wrapper.join_rings(rings)
        wrapper.close_ends(rings)
        self._add_piece(part, "wrapper", wrapper, WRAPPER_SLOTS)

        foil = Shape()
        foil_rings = [self._wrapper_ring(foil, middle, width, depth, 5.0, 0.0, DOMINATING, shade, zigzag)
                      for middle, width, depth, shade, zigzag in ((0.06, 0.143, 0.044, 1.0, 0.0), (0.13, 0.144, 0.046, 0.9, 0.0),
                                                                 (0.150, 0.147, 0.050, 1.1, 0.014), (0.172, 0.149, 0.053, 0.95, 0.022),
                                                                 (0.150, 0.139, 0.041, 0.6, 0.0))]
        foil.join_rings(foil_rings)
        foil.close_ends(foil_rings)
        self._add_piece(part, "foil", foil, ("foil",))

        chocolate = [rounded_block((0.285, 0.0, -0.006), (0.200, 0.134, 0.026), 9.0, *detail.slab_grid)]
        for column in range(3):
            for row in range(2):
                chocolate.append(rounded_block((0.185 + 0.113 * column, -0.065 + 0.130 * row, 0.016),
                                               (0.050, 0.058, 0.026), 5.0, *detail.block_grid))
        self._add_piece(part, "chocolate", merged(chocolate), ("chocolate",))

    def _build_lollipop(self, detail):
        part = "lollipop" + detail.suffix
        steps = detail.disc_steps
        disc = Shape()
        columns = stripe_columns((DOMINATING, SUPPORT_ONE, DOMINATING, SUPPORT_TWO) * 2, steps)
        rows = detail.disc_rows
        center_y, radius, thickness = 0.20, 0.30, 0.062
        rings = []
        for row in range(1, rows):
            latitude = math.pi * row / rows
            reach = math.sin(latitude) ** 0.62
            depth = signed_power(math.cos(latitude), 0.62) * thickness
            ring = []
            for index, (fraction, stripe) in enumerate(columns):
                crown = math.sin(math.pi * (index % steps) / (steps - 1))
                around = math.tau * (fraction + 0.62 * reach)
                ridge = 1.0 + 0.10 * crown * reach
                ring.append(disc.add_point((math.sin(around) * reach * radius, center_y + math.cos(around) * reach * radius,
                                            depth * ridge), 0.86 + 0.14 * crown, *stripe))
            rings.append(ring)
        disc.join_rings(rings)
        disc.close_ring(rings[0], (0.0, center_y, thickness))
        disc.close_ring(rings[-1], (0.0, center_y, -thickness))
        self._add_piece(part, "disc", disc, WRAPPER_SLOTS)
        stick = tube([(0.0, height, 0.0) for height in (-0.08, -0.10, -0.49, -0.5)], [0.018] * 4, detail.stick_sides)
        self._add_piece(part, "stick", stick, ("stick",))
        bow = [ellipsoid((side * 0.062, -0.118, 0.016), (0.056, 0.034, 0.020), *detail.bow_grid) for side in (-1.0, 1.0)]
        bow.append(ellipsoid((0.0, -0.118, 0.022), (0.020, 0.024, 0.022), *detail.bow_grid))
        for side in (-1.0, 1.0):
            bow.append(tube([(side * 0.008, -0.124, 0.022), (side * 0.034, -0.165, 0.026), (side * 0.046, -0.215, 0.020)],
                            [0.014, 0.017, 0.020], detail.stick_sides, 0.25))
        self._add_piece(part, "bow", merged(bow), ("support1",))

    def _build_candy_cane(self):
        cane = Shape()
        columns = stripe_columns((DOMINATING, SUPPORT_ONE) * 2, 4)
        radius, shaft_bottom, shaft_top, hook_radius = 0.046, -0.5, 0.31, 0.145
        shaft_length = shaft_top - shaft_bottom
        length = shaft_length + hook_radius * math.radians(200.0)
        rows, cap_rows, twist = 48, 4, 20.0
        stations = [(radius * (1.0 - math.cos(step / cap_rows * math.pi / 2)), math.sin(step / cap_rows * math.pi / 2))
                    for step in range(1, cap_rows)]
        stations += [(radius + (length - 2.0 * radius) * row / rows, 1.0) for row in range(rows + 1)]
        stations += [(length - along, width) for along, width in reversed(stations[:cap_rows - 1])]
        rings = []
        for along, width in stations:
            bend = max(0.0, along - shaft_length) / hook_radius
            middle = (-hook_radius + hook_radius * math.cos(bend), shaft_bottom + min(along, shaft_length) + hook_radius * math.sin(bend))
            outward = (math.cos(bend), math.sin(bend))
            ring = []
            for fraction, stripe in columns:
                around = math.tau * fraction + twist * along
                reach = math.cos(around) * radius * width
                ring.append(cane.add_point((middle[0] + outward[0] * reach, middle[1] + outward[1] * reach,
                                            math.sin(around) * radius * width), 1.0, *stripe))
            rings.append(ring)
        cane.join_rings(rings)
        cane.close_ends(rings)
        self._add_piece("candy_cane", "stick", cane, WRAPPER_SLOTS)

    def build(self):
        for detail in (FINE, LIGHT):
            self._build_candy(detail)
            self._build_choco_bar(detail)
            self._build_lollipop(detail)
        self._build_plain_candy()
        self._build_candy_cane()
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
