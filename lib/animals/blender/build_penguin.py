import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))

from lib.modelling.shapes import (TO_BLENDER, OcclusionBaker, Shape, bell, catmull_rom, ellipsoid, fused, loft,
                                  merged, tube)

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def smoothstep(low, high, value):
    share = min(1.0, max(0.0, (value - low) / (high - low)))
    return share * share * (3.0 - 2.0 * share)


class PenguinBuilder:
    def __init__(self):
        self.random_generator = random.Random(9)
        self.body_bottom = 0.035
        self.head_radii = Vector((0.105, 0.112, 0.122))
        self.head_center_y = 1.0 - self.head_radii.y
        self.head_forward = 0.025
        self.body_height = self.head_center_y - self.head_radii.y * 0.35 - self.body_bottom
        self.body_half_width = 0.23
        self.body_half_depth = 0.21
        self.belly_bulge = 0.12
        self.body_profile = ((0.0, 0.05), (0.02, 0.50), (0.08, 0.76), (0.20, 0.94), (0.34, 1.0), (0.48, 0.97),
                             (0.62, 0.88), (0.74, 0.76), (0.85, 0.61), (0.94, 0.48), (1.0, 0.40))
        self.feather_rows = 13
        self.feather_columns = 15
        self.beak_base = Vector((0.0, -0.14 * self.head_radii.y, 0.86 * self.head_radii.z))
        self.beak_length = 0.13
        self.beak_radius = 0.032
        self.beak_droop = 0.18
        self.flipper_length = 0.36
        self.flipper_width = 0.085
        self.flipper_thickness = 0.022
        self.foot_bottom = -0.0132
        self.part_places = {"body": (0.0, 0.0, 0.0),
                            "head": (0.0, self.head_center_y, self.head_forward),
                            "jaw": (0.0, self.head_center_y, self.head_forward),
                            "santa_hat": (0.0, self.head_center_y, self.head_forward),
                            "flipper": (0.165, self.body_bottom + 0.72 * self.body_height, 0.0),
                            "foot": (0.075, 0.0132, 0.07)}
        self.preview_colors = {"back": (0.07, 0.08, 0.11), "belly": (0.96, 0.96, 0.94), "chest": (1.0, 0.88, 0.45),
                               "ear": (1.0, 0.70, 0.14), "beak": (0.14, 0.14, 0.16),
                               "beak_stripe": (0.98, 0.52, 0.18), "foot": (0.30, 0.28, 0.30),
                               "eye": (0.04, 0.04, 0.05), "eye_ring": (0.92, 0.92, 0.95), "spark": (1.0, 1.0, 1.0),
                               "hat": (0.80, 0.06, 0.08), "hat_trim": (0.96, 0.96, 0.98)}
        self.occlusion = OcclusionBaker(0.10, 0.45, {"eye": 0.0, "spark": 0.0, "eye_ring": 0.0})
        self.materials = {}
        self.pieces = {part: [] for part in self.part_places}
        self.part_roots = {}

    def _slot_socket(self, nodes, slot):
        color = nodes.new("ShaderNodeRGB")
        color.outputs[0].default_value = (*(channel ** 2.2 for channel in self.preview_colors[slot]), 1.0)
        return color.outputs[0]

    def _material(self, slots):
        if slots not in self.materials:
            material = bpy.data.materials.new("penguin_" + "_".join(slots))
            material.use_nodes = True
            nodes, links = material.node_tree.nodes, material.node_tree.links
            surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
            surface.inputs["Roughness"].default_value = 0.6
            socket = self._slot_socket(nodes, slots[0])
            for slot, attribute_name in zip(slots[1:], ("weight", "second_weight")):
                attribute = nodes.new("ShaderNodeAttribute")
                attribute.attribute_name = attribute_name
                mix = nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                factor, first, second = (next(item for item in mix.inputs if item.enabled and item.identifier.startswith(name))
                                         for name in ("Factor", "A_", "B_"))
                links.new(attribute.outputs["Fac"], factor)
                links.new(socket, first)
                links.new(self._slot_socket(nodes, slot), second)
                socket = next(item for item in mix.outputs if item.enabled)
            links.new(socket, surface.inputs["Base Color"])
            self.materials[slots] = material
        return self.materials[slots]

    def _add_piece(self, part, name, shape, slots, stretch="none"):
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
        padded = slots + slots[:1] * (3 - len(slots))
        piece["part"] = part
        piece["slot"], piece["mix_slot"], piece["second_mix_slot"] = padded
        piece["stretch"] = stretch
        piece.parent = self.part_roots[part]
        bpy.context.scene.collection.objects.link(piece)
        self.pieces[part].append(piece)

    def _plumage(self, around, along):
        row = along * self.feather_rows
        shift = 0.5 * (int(row) % 2)
        across = (around / math.tau * self.feather_columns + shift) % 1.0
        edge = abs(across * 2.0 - 1.0)
        scale = row % 1.0 - 0.30 * edge ** 2
        return smoothstep(-0.30, 0.35, scale) * smoothstep(1.05, 0.55, scale)

    def _body_radius(self, along):
        knots = self.body_profile
        for index, ((low, _), (high, _)) in enumerate(zip(knots, knots[1:])):
            if along <= high:
                return catmull_rom([(radius,) for _, radius in knots], index + (along - low) / (high - low))[0]
        return knots[-1][1]

    def _belly_edge(self, along):
        return math.radians(80.0 - 42.0 * smoothstep(0.30, 0.95, along) - 30.0 * smoothstep(0.10, 0.0, along))

    def _angles_along_edge(self, edge):
        gap = 0.030
        front = [(edge - gap) * step / 15 for step in range(16)]
        back = [edge + gap + (math.pi - edge - gap) * step / 25 for step in range(26)]
        half = front + back
        return half + [math.tau - angle for angle in reversed(half[1:-1])]

    def _build_body(self):
        body = Shape()
        rows = 78
        rings = []
        for row in range(rows + 1):
            along = row / rows
            radius = self._body_radius(along)
            edge = self._belly_edge(along)
            ring = []
            for around in self._angles_along_edge(edge):
                sine, cosine = math.sin(around), math.cos(around)
                bulge = 1.0 + self.belly_bulge * max(0.0, cosine) * math.sin(math.pi * along)
                turn = abs(math.atan2(sine, cosine))
                belly = 1.0 if turn < edge else 0.0
                chest = smoothstep(0.70, 0.96, along) * belly * 0.9
                feather = self._plumage(around, along)
                relief = 0.0016 * feather * smoothstep(0.05, 0.15, along) * (0.4 + 0.6 * (1.0 - belly))
                border = bell(turn - edge - 0.16, 0.13)
                back_shade = (1.0 + 0.55 * feather) * (1.0 - 0.45 * border)
                shade = back_shade * (1.0 - belly) + (0.955 + 0.045 * feather) * belly
                point = (sine * (radius * self.body_half_width + relief), self.body_bottom + along * self.body_height,
                         cosine * (radius * self.body_half_depth * bulge + relief) + 0.012 * smoothstep(0.80, 1.0, along))
                ring.append(body.add_point(point, shade, belly, chest))
            rings.append(ring)
        body.join_rings(rings)
        body.close_ends(rings)
        self._add_piece("body", "plumage", body, ("back", "belly", "chest"), "body")

        feathers = []
        for index in range(7):
            spread = (index - 3) * 0.17
            direction = Vector((math.sin(spread), -0.52, -math.cos(spread))).normalized()
            start = Vector((spread * 0.10, self.body_bottom + 0.075, -0.150))
            length = 0.135 - 0.012 * abs(index - 3)
            path = [start + direction * length * step / 5 - Vector((0.0, 0.010, 0.0)) * (step / 5) ** 2 for step in range(6)]
            feathers.append(tube(path, [0.017 * (1.0 - 0.75 * (step / 5) ** 2) for step in range(6)], 8, 0.35,
                                 facing=lambda point: (0.0, 1.0, 0.0), shade=lambda along, around: 0.9 + 0.7 * along))
        self._add_piece("body", "tail", merged(feathers), ("back",), "body")

    def _head_point(self, direction):
        def near(x, y, z, width):
            return bell((direction - Vector((x, y, z)).normalized()).length, width)
        sockets = near(0.62, 0.28, 0.73, 0.22) + near(-0.62, 0.28, 0.73, 0.22)
        swell = 1.0 + 0.075 * near(0.0, -0.10, 1.0, 0.36) - 0.030 * sockets + 0.02 * near(0.0, 0.55, 0.80, 0.4)
        neck = max(0.0, -direction.y)
        return Vector((direction.x * self.head_radii.x * swell * (1.0 + 0.20 * neck),
                       direction.y * self.head_radii.y * (swell if direction.y < 0.6 else 1.0) * (1.0 + 0.75 * neck ** 2),
                       direction.z * self.head_radii.z * swell * (1.0 + 0.06 * neck) - 0.018 * neck ** 2))

    def _build_head(self):
        head = Shape()
        columns, rows = 72, 52
        rings = []
        for row in range(rows + 1):
            latitude = math.pi * (0.004 + 0.992 * row / rows - 0.5)
            ring = []
            for column in range(columns):
                around = math.tau * column / columns
                direction = Vector((math.sin(around) * math.cos(latitude), math.sin(latitude),
                                    math.cos(around) * math.cos(latitude)))
                side, up, front = abs(direction.x), direction.y, direction.z
                turn = math.degrees(math.atan2(side, front))
                middle = 92.0 - 42.0 * smoothstep(-0.25, -0.80, up)
                half = 27.0 * smoothstep(0.30, -0.05, up) + 14.0 * smoothstep(-0.35, -0.85, up)
                patch = smoothstep(half + 7.0, half - 7.0, abs(turn - middle)) if half > 5.0 else 0.0
                throat = smoothstep(-0.72, -0.80, up) * smoothstep(-0.10, 0.10, front)
                fluff = self._plumage(around, 0.5 + latitude / math.pi)
                glow = max(patch, throat)
                shade = (1.15 + 0.20 * fluff) * (1.0 - glow) + (0.95 + 0.05 * fluff) * glow
                pale = max(smoothstep(-0.45, -0.85, up) * patch * 0.8, throat)
                ring.append(head.add_point(self._head_point(direction), shade, patch, pale))
            rings.append(ring)
        head.join_rings(rings)
        head.close_ends(rings)
        self._add_piece("head", "plumage", head, ("back", "ear", "chest"))
        self._build_eyes()
        self._build_beak()

    def _build_eyes(self):
        for sign, side in ((1.0, "left"), (-1.0, "right")):
            direction = Vector((0.60 * sign, 0.30, 0.74)).normalized()
            surface = self._head_point(direction)
            outward = Vector((surface.x / self.head_radii.x ** 2, surface.y / self.head_radii.y ** 2,
                              surface.z / self.head_radii.z ** 2)).normalized()
            across = Vector((0.0, 1.0, 0.0)).cross(outward).normalized()
            above = outward.cross(across)
            lid = [surface + outward * 0.002 + across * math.cos(turn) * 0.0180 + above * math.sin(turn) * 0.0162
                   for turn in [math.tau * step / 24 for step in range(24)]]
            ring = tube(lid, [0.0027] * 24, 8, facing=lambda point: outward, closed=True)
            self._add_piece("head", side + "_eye_ring", ring, ("eye_ring",))
            ball = ellipsoid((0.0, 0.0, 0.0), (0.0175, 0.0158, 0.0110), 20, 12)
            spark = ellipsoid((-0.0045 * sign + 0.002, 0.0060, 0.0096), (0.0042, 0.0042, 0.0022), 10, 6)
            glint = ellipsoid((0.0050 * sign, -0.0050, 0.0092), (0.0020, 0.0020, 0.0012), 8, 5)
            for shape in (ball, spark, glint):
                shape.points = [surface + across * point.x + above * point.y + outward * point.z for point in shape.points]
            self._add_piece("head", side + "_eye", ball, ("eye",))
            self._add_piece("head", side + "_spark", merged([spark, glint]), ("spark",))

    def _mandible(self, length, lift, height, hook, stripe):
        shape = Shape()
        columns, rows = 20, 18
        rings = []
        for row in range(rows + 1):
            along = row / rows
            taper = max(0.02, (1.0 - along ** 1.7) ** 0.62)
            ring = []
            for column in range(columns):
                around = math.tau * column / columns
                sine, cosine = math.sin(around), math.cos(around)
                reach = along * length
                center_y = -self.beak_droop * self.beak_length * reach * reach - hook * along ** 5
                thickness = height * (1.0 if sine * lift > 0.0 else 0.30)
                point = self.beak_base + Vector((self.beak_radius * 0.92 * taper * cosine,
                                                 center_y + lift * (0.35 + 0.65 * taper) + thickness * taper * sine,
                                                 self.beak_length * reach))
                glow = (smoothstep(0.02, 0.12, along) * smoothstep(0.90, 0.70, along)
                        * smoothstep(0.45, 0.75, abs(cosine))) if stripe else 0.0
                ring.append(shape.add_point(point, 1.0 + 0.5 * max(0.0, sine), glow))
            rings.append(ring)
        shape.join_rings(rings)
        shape.close_ends(rings)
        return shape

    def _build_beak(self):
        self._add_piece("head", "upper_beak", self._mandible(1.0, 0.0045, 0.021, 0.010, False), ("beak",), "beak")
        self._add_piece("jaw", "lower_beak", self._mandible(0.90, -0.0045, 0.014, 0.002, True), ("beak", "beak_stripe"), "beak")

    def _build_santa_hat(self):
        points = 40
        brim = []
        for step in range(points):
            around = math.tau * step / points
            up = 0.60 + 0.09 * math.cos(around)
            level = math.sqrt(1.0 - up * up)
            brim.append(self._head_point(Vector((math.sin(around) * level, up, math.cos(around) * level))) * 1.03)

        def fleece(along, around):
            return self.random_generator.uniform(0.84, 1.0)
        band = tube(brim, [0.0165 * self.random_generator.uniform(0.90, 1.12) for _ in range(points)], 12,
                    facing=lambda point: point, shade=fleece, closed=True)

        bends = ((0.0, 0.060, -0.010, 0.090), (0.0, 0.098, -0.014, 0.086), (0.004, 0.138, -0.022, 0.066),
                 (0.022, 0.172, -0.038, 0.047), (0.056, 0.182, -0.058, 0.034), (0.090, 0.160, -0.074, 0.025),
                 (0.112, 0.122, -0.082, 0.017))
        steps = 30
        path = [catmull_rom(bends, step / (steps - 1) * (len(bends) - 1)) for step in range(steps)]
        cone = tube([point[:3] for point in path],
                    [point[3] * (1.0 + 0.030 * math.sin(step * 1.15) * step / steps) for step, point in enumerate(path)], 32,
                    facing=lambda point: (0.0, 0.0, 1.0),
                    shade=lambda along, around: 0.93 + 0.07 * math.sin(along * 34.0) * along)
        self._add_piece("santa_hat", "cone", cone, ("hat",))

        def tufts(direction):
            tuft = self.random_generator.random()
            return 0.88 + 0.22 * tuft, 0.84 + 0.16 * tuft
        pompom = ellipsoid((0.116, 0.104, -0.083), (0.027, 0.027, 0.027), 18, 12, tufts)
        self._add_piece("santa_hat", "trim", merged([band, pompom]), ("hat_trim",))

    def _build_flipper(self):
        flipper = Shape()
        columns, rows = 28, 34
        rings = []
        for row in range(rows + 1):
            along = row / rows
            width = self.flipper_width * catmull_rom([(0.42,), (0.78,), (0.98,), (1.0,), (0.90,), (0.70,), (0.40,), (0.06,)], along * 7)[0]
            thickness = self.flipper_thickness * (1.0 - 0.62 * along) * min(1.0, 0.25 + 6.0 * along) * min(1.0, 12.0 * (1.0 - along) + 0.15)
            height = 0.026 - along * self.flipper_length * 0.98
            sweep = -0.060 * along ** 2 + 0.012 * math.sin(math.pi * along)
            bow = 0.020 * math.sin(math.pi * along) - 0.004
            ring = []
            for column in range(columns):
                around = math.tau * column / columns
                sine, cosine = math.sin(around), math.cos(around)
                leading = 0.5 + 0.5 * cosine
                scallop = 0.0030 * math.sin(along * 34.0) * max(0.0, -cosine) ** 4 * smoothstep(0.2, 0.4, along)
                point = (bow + sine * thickness * (0.55 + 0.60 * leading), height, sweep + cosine * width + scallop)
                inner = smoothstep(-0.10, -0.42, sine) * smoothstep(0.05, 0.16, along) * smoothstep(0.98, 0.90, along)
                feather = self._plumage(around, along * 0.8)
                shade = (1.0 + 0.50 * feather) * (1.0 - inner) + (0.90 + 0.06 * feather) * inner
                ring.append(flipper.add_point(point, shade, inner))
            rings.append(ring)
        flipper.join_rings(rings)
        flipper.close_ends(rings)
        self._add_piece("flipper", "blade", flipper, ("back", "belly"))

    def _build_foot(self):
        ground = self.foot_bottom
        toes = []
        claws = []
        for angle, length in ((-27.0, 0.086), (0.0, 0.100), (27.0, 0.086)):
            direction = Vector((math.sin(math.radians(angle)), 0.0, math.cos(math.radians(angle))))
            heel = Vector((0.0, 0.0, -0.022))
            path = [heel + direction * length * step / 6 + Vector((0.0, ground + 0.014 + 0.009 * math.sin(math.pi * step / 6 * 0.9), 0.0))
                    for step in range(7)]
            toes.append(tube(path, [0.0140, 0.0145, 0.0135, 0.0130, 0.0128, 0.0125, 0.0100], 12))
            tip = path[-1]
            claws.append(tube([tip - direction * 0.004, tip + direction * 0.010 + Vector((0.0, 0.0015, 0.0)),
                               tip + direction * 0.022 - Vector((0.0, 0.009, 0.0))], [0.0062, 0.0050, 0.0010], 8))
        web = Shape()
        layers = []
        outline = [(0.0, -0.026)] + [(math.sin(math.radians(angle)) * reach, math.cos(math.radians(angle)) * reach - 0.022)
                                     for angle, reach in ((-29.0, 0.070), (-14.0, 0.066), (0.0, 0.080), (14.0, 0.066), (29.0, 0.070))]
        for height in (ground + 0.003, ground + 0.013):
            layers.append([web.add_point((x, height, z)) for x, z in outline])
        web.join_rings(layers)
        web.close_ends(layers)
        shank = tube([(0.0, ground + 0.012, -0.016), (0.0, 0.030, -0.030), (0.0, 0.070, -0.042)], [0.019, 0.017, 0.022], 14,
                     facing=lambda point: (1.0, 0.0, 0.0))
        foot = fused(toes + [web, shank], 0.0032, 1100)
        for index, point in enumerate(foot.points):
            point.y = max(point.y, ground)
            foot.shades[index] = 0.85 + 0.30 * smoothstep(ground, ground + 0.022, point.y) + 0.10 * math.sin(point.z * 420.0)
        self._add_piece("foot", "webbed", foot, ("foot",))
        self._add_piece("foot", "claws", merged(claws), ("beak",))

    def build(self):
        for part, place in self.part_places.items():
            root = bpy.data.objects.new("penguin_" + part, None)
            root.empty_display_size = 0.04
            root.location = TO_BLENDER @ Vector(place)
            bpy.context.scene.collection.objects.link(root)
            self.part_roots[part] = root
        self._build_body()
        self._build_head()
        self._build_santa_hat()
        self._build_flipper()
        self._build_foot()
        for touching_parts in (("body",), ("head", "jaw"), ("santa_hat",), ("flipper",), ("foot",)):
            self.occlusion.bake([piece for part in touching_parts for piece in self.pieces[part]])
        for part, pieces in self.pieces.items():
            print(part, "triangles", sum(len(polygon.vertices) - 2 for piece in pieces for polygon in piece.data.polygons))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
PenguinBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS_FOLDER, "penguin.blend"), compress=True)
