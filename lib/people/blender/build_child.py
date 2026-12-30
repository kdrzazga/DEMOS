import bisect
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))

from lib.modelling.shapes import TO_BLENDER, OcclusionBaker, Shape, bell, catmull_rom, ellipsoid, fused, loft, merged, tube

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
class ChildBuilder:
    def __init__(self):
        self.random_generator = random.Random(27)
        self.torso_width = 0.17
        self.torso_depth = 0.13
        self.neck_y = 0.37
        self.head_radius = 0.155
        self.arm_radius = 0.045
        self.upper_arm_length = 0.19
        self.forearm_length = 0.16
        self.mitten_radius = 0.05
        self.leg_radius = 0.06
        self.thigh_length = 0.25
        self.shin_length = 0.24
        self.ankle_height = 0.06
        self.occlusion = OcclusionBaker(0.10, 0.55, {"skin": 0.22, "eye": 0.0, "spark": 0.0})
        pelvis_height = self.thigh_length + self.shin_length + self.ankle_height
        shoulder = (0.1715, pelvis_height + 0.31, 0.0)
        self.part_places = {"torso": (0.0, pelvis_height, 0.0),
                            "head": (0.0, pelvis_height + self.neck_y, 0.0),
                            "upper_arm": shoulder,
                            "forearm": (shoulder[0], shoulder[1] - self.upper_arm_length, 0.0),
                            "thigh": (0.075, pelvis_height, 0.0),
                            "shin": (0.075, pelvis_height - self.thigh_length, 0.0)}
        self.preview_colors = {"coat": (0.18, 0.42, 0.78), "trouser": (0.25, 0.25, 0.28), "cap": (0.85, 0.20, 0.45),
                               "mitten": (0.90, 0.85, 0.30), "scarf": (0.68, 0.16, 0.36),
                               "button": (0.08, 0.19, 0.35), "boot": (0.20, 0.14, 0.11),
                               "pompom": (0.94, 0.94, 0.96), "skin": (0.93, 0.76, 0.64), "hair": (0.40, 0.24, 0.12),
                               "blush": (0.92, 0.55, 0.50), "eye": (0.05, 0.05, 0.06), "spark": (0.95, 0.95, 0.97),
                               "mouth": (0.55, 0.18, 0.18), "freckle": (0.76, 0.50, 0.36), "trim": (0.07, 0.10, 0.22),
                               "cord": (0.08, 0.09, 0.16)}
        self.materials = {}
        self.pieces = {name: [] for name in self.part_places}
        self.part_roots = {}

    def _material(self, slot):
        if slot not in self.materials:
            material = bpy.data.materials.new("child_" + slot)
            material.use_nodes = True
            surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
            surface.inputs["Base Color"].default_value = (*(channel ** 2.2 for channel in self.preview_colors[slot]), 1.0)
            surface.inputs["Roughness"].default_value = 0.8
            self.materials[slot] = material
        return self.materials[slot]

    def _add_piece(self, part, name, shape, slot, mix_slot=None, stretch="none", rigid=False, anchor=(0.0, 0.0, 0.0),
                   style="any"):
        anchor = Vector(anchor)
        mesh = bpy.data.meshes.new(part + "_" + name)
        mesh.from_pydata([TO_BLENDER @ (point - anchor) for point in shape.points], [], shape.faces)
        surface = bmesh.new()
        surface.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(surface, faces=surface.faces)
        surface.to_mesh(mesh)
        surface.free()
        mesh.shade_smooth()
        mesh.attributes.new("shade", "FLOAT", "POINT").data.foreach_set("value", shape.shades)
        mesh.attributes.new("weight", "FLOAT", "POINT").data.foreach_set("value", shape.weights)
        mesh.materials.append(self._material(slot))
        piece = bpy.data.objects.new(part + "_" + name, mesh)
        piece["part"] = part
        piece["slot"] = slot
        piece["mix_slot"] = mix_slot or slot
        piece["stretch"] = stretch
        piece["rigid"] = rigid
        piece["style"] = style
        piece.location = TO_BLENDER @ anchor
        piece.parent = self.part_roots[part]
        bpy.context.scene.collection.objects.link(piece)
        self.pieces[part].append(piece)

    def _puffs(self, seam_heights, depth, wrinkles=0.0):
        phase = self.random_generator.uniform(0.0, math.tau)

        def relief(around, height, progress):
            nearest = min(abs(height - seam) for seam in seam_heights)
            seam = bell(nearest, 0.0085)
            wrinkle = wrinkles * math.sin(around * 5.0 + phase + height * 90.0) * math.sin(around * 2.0 + height * 40.0)
            return -depth * seam + wrinkle, 1.0 - 0.34 * seam + 14.0 * wrinkle
        return relief

    def _coat_surface(self, around, height):
        stations = self.coat_stations
        for lower, upper in zip(stations, stations[1:]):
            if lower[0] <= height <= upper[0]:
                share = (height - lower[0]) / (upper[0] - lower[0])
                radius_x = lower[1] + (upper[1] - lower[1]) * share
                radius_z = lower[2] + (upper[2] - lower[2]) * share
                return Vector((math.sin(around) * radius_x, height, math.cos(around) * radius_z))
        raise ValueError(height)

    def _build_torso(self):
        width, depth = self.torso_width, self.torso_depth
        self.coat_stations = [(height, width * across, depth * deep, 0.0) for height, across, deep in
                              ((-0.125, 0.94, 0.98), (-0.115, 1.05, 1.08), (-0.06, 1.06, 1.10), (0.02, 1.03, 1.08),
                               (0.10, 1.02, 1.08), (0.18, 1.02, 1.04), (0.25, 1.06, 0.98), (0.30, 1.08, 0.88),
                               (0.340, 0.84, 0.74), (0.375, 0.42, 0.55))]
        coat = loft(self.coat_stations, 36, 44, self._puffs((-0.09, -0.02, 0.05, 0.12, 0.19, 0.26), 0.009, 0.0012), 2.25)
        self._add_piece("torso", "coat", coat, "coat", stretch="torso", style="quilted")

        placket_path = [self._coat_surface(0.0, height) * 1.0 + Vector((0.0, 0.0, 0.002))
                        for height in [-0.11 + 0.41 * step / 14 for step in range(15)]]
        placket = tube(placket_path, [0.017] * 15, 8, 0.35, shade=lambda along, around: 0.86)
        self._add_piece("torso", "placket", placket, "coat", stretch="torso", rigid=False, style="quilted")

        for index, height in enumerate((0.225, 0.155, 0.085, 0.015, -0.055)):
            anchor = self._coat_surface(0.0, height) + Vector((0.0, 0.0, 0.007))
            button = ellipsoid(anchor, (0.0125, 0.0125, 0.006), 10, 6)
            self._add_piece("torso", "button_%d" % index, button, "button", stretch="torso", rigid=True, anchor=anchor, style="quilted")

        for sign, side in ((1.0, "left"), (-1.0, "right")):
            pocket = self._coat_patch(sign * 0.72, 0.30, -0.075, 0.015, 0.009, 0.88)
            self._add_piece("torso", side + "_pocket", pocket, "coat", stretch="torso", style="quilted")
            flap = self._coat_patch(sign * 0.72, 0.34, 0.008, 0.034, 0.015, 0.72)
            self._add_piece("torso", side + "_flap", flap, "coat", stretch="torso", style="quilted")

        wrap_points = 30
        wraps = []
        for lift, spread, tilt, thickness in ((0.352, 0.106, 0.010, 0.030), (0.378, 0.088, -0.008, 0.027)):
            path = [(math.sin(math.tau * step / wrap_points) * spread, lift - math.cos(math.tau * step / wrap_points) * tilt
                     - 0.010 * math.cos(math.tau * step / wrap_points),
                     math.cos(math.tau * step / wrap_points) * spread * 0.92 + 0.006) for step in range(wrap_points)]
            radii = [thickness * (1.0 + 0.09 * math.sin(step * 2.3)) for step in range(wrap_points)]
            wraps.append(tube(path, radii, 10, 0.80, facing=lambda point: (point.x, 0.0, point.z), closed=True,
                              shade=lambda along, around: 0.90 + 0.10 * math.cos(along * math.tau * 30.0)))
        self._add_piece("torso", "scarf", merged(wraps), "scarf", stretch="torso", style="quilted")

        end_path = [self._coat_surface(0.36 - 0.05 * step / 9, 0.29 - 0.17 * step / 9) + Vector((0.0, 0.0, 0.008))
                    for step in range(10)]
        end_path[0] += Vector((-0.010, 0.030, -0.012))
        tail = [tube(end_path, [0.022 + 0.008 * step / 9 for step in range(10)], 10, 0.36,
                     shade=lambda along, around: 0.80 if int(along * 10) in (6, 8) else 1.0)]
        bottom = end_path[-1]
        for strand in range(6):
            start = bottom + Vector((-0.024 + 0.0096 * strand, 0.004, 0.0))
            tail.append(tube([start, start + Vector((0.001, -0.016, 0.003)), start + Vector((0.0, -0.032, 0.002))],
                             [0.0045, 0.0042, 0.0022], 5, shade=lambda along, around: 0.88))
        knot = ellipsoid(end_path[0] + Vector((0.0, 0.0, 0.006)), (0.024, 0.019, 0.013), 12, 8)
        self._add_piece("torso", "scarf_end", merged(tail + [knot]), "scarf", stretch="torso", style="quilted")

    def _coat_patch(self, middle, half_angle, bottom, top, thickness, shade):
        shape = Shape()
        columns, rows = 8, 5
        layers = []
        for lift in (-0.008, thickness):
            layer = []
            for row in range(rows + 1):
                line = []
                for column in range(columns + 1):
                    across, up = column / columns * 2.0 - 1.0, row / rows * 2.0 - 1.0
                    edge = max(abs(across), abs(up))
                    height = bottom + (top - bottom) * (up + 1.0) / 2.0
                    base = self._coat_surface(middle + across * half_angle, height)
                    outward = Vector((base.x, 0.0, base.z)).normalized()
                    raised = lift if lift < 0.0 else lift * (1.0 - 0.45 * edge ** 4)
                    line.append(shape.add_point(base + outward * raised, shade * (1.0 - 0.18 * edge ** 6)))
                layer.append(line)
            layers.append(layer)
        for layer in layers:
            for row in range(rows):
                for column in range(columns):
                    shape.faces.append((layer[row][column], layer[row][column + 1],
                                        layer[row + 1][column + 1], layer[row + 1][column]))
        border = ([(0, column) for column in range(columns)] + [(row, columns) for row in range(rows)]
                  + [(rows, column) for column in range(columns, 0, -1)] + [(row, 0) for row in range(rows, 0, -1)])
        for (row, column), (next_row, next_column) in zip(border, border[1:] + border[:1]):
            shape.faces.append((layers[0][row][column], layers[0][next_row][next_column],
                                layers[1][next_row][next_column], layers[1][row][column]))
        return shape

    def _face_point(self, direction):
        direction = Vector(direction).normalized()

        def near(x, y, z, width):
            return bell((direction - Vector((x, y, z)).normalized()).length, width)

        cheeks = near(0.55, -0.32, 0.78, 0.34) + near(-0.55, -0.32, 0.78, 0.34)
        sockets = near(0.36, 0.10, 0.93, 0.20) + near(-0.36, 0.10, 0.93, 0.20)
        swell = (1.0 + 0.055 * cheeks - 0.045 * sockets + 0.20 * near(0.0, -0.10, 1.0, 0.105)
                 + 0.05 * near(0.0, 0.0, 1.0, 0.10) + 0.05 * near(0.0, -0.80, 0.62, 0.24)
                 - 0.03 * near(0.0, -0.60, 0.80, 0.12))
        jaw = 1.0 - 0.10 * max(0.0, -direction.y) ** 1.5
        point = direction * self.head_radius * swell
        blush = 0.75 * (near(0.60, -0.26, 0.76, 0.20) + near(-0.60, -0.26, 0.76, 0.20)) + 0.42 * near(0.0, -0.12, 1.0, 0.10)
        return Vector((point.x * jaw, point.y, point.z)) + self.head_center, min(1.0, blush)

    def _on_face(self, x, y, lift=0.0):
        direction = Vector((x, y, math.sqrt(max(0.0, 1.0 - x * x - y * y))))
        point, _ = self._face_point(direction)
        return point + direction * lift

    def _build_face(self):
        face = Shape()
        segments, rows = 48, 30
        rings = []
        for row in range(1, rows):
            latitude = math.pi * (row / rows - 0.5)
            ring = []
            for segment in range(segments):
                turn = math.tau * segment / segments
                around = turn - 0.55 * math.sin(turn)
                point, blush = self._face_point((math.sin(around) * math.cos(latitude), math.sin(latitude),
                                                 math.cos(around) * math.cos(latitude)))
                ring.append(face.add_point(point, 1.0, blush))
            rings.append(ring)
        face.join_rings(rings)
        for ring, direction in ((rings[0], (0.0, -1.0, 0.0)), (rings[-1], (0.0, 1.0, 0.0))):
            face.close_ring(ring, self._face_point(direction)[0])
        ears = [ellipsoid(self.head_center + Vector((sign * 0.152, -0.002, -0.004)), (0.016, 0.030, 0.021), 12, 8)
                for sign in (-1.0, 1.0)]
        for ear in ears:
            ear.weights = [0.35] * len(ear.weights)
        self._add_piece("head", "face", merged([face] + ears), "skin", "blush", stretch="head")

        for sign, side in ((1.0, "left"), (-1.0, "right")):
            eye_center = self._on_face(sign * 0.335, 0.115, -0.002)
            white = ellipsoid(eye_center, (0.0235, 0.0240, 0.0110), 16, 10)
            self._add_piece("head", side + "_eye_white", white, "spark", stretch="head")
            iris = ellipsoid(eye_center + Vector((-sign * 0.002, -0.001, 0.0045)), (0.0175, 0.0200, 0.0098), 16, 10)
            self._add_piece("head", side + "_iris", iris, "eye", stretch="head")
            spark = ellipsoid(eye_center + Vector((0.0055, 0.008, 0.0125)), (0.0052, 0.0052, 0.003), 8, 6)
            self._add_piece("head", side + "_spark", spark, "spark", stretch="head")
            lid = tube([self._on_face(sign * (0.335 + 0.19 * math.cos(turn)), 0.115 + 0.155 * math.sin(turn), 0.0060)
                        for turn in [math.pi * (0.06 + 0.86 * step / 9) for step in range(10)]],
                       [0.0022 + 0.0024 * math.sin(math.pi * step / 9) for step in range(10)], 6)
            self._add_piece("head", side + "_lashes", lid, "eye", stretch="head")
            brow = tube([self._on_face(sign * (0.17 + 0.36 * step / 7), 0.385 + 0.055 * math.sin(math.pi * (0.15 + 0.7 * step / 7)), 0.002)
                         for step in range(8)], [0.004 + 0.003 * math.sin(math.pi * (step + 1) / 9) for step in range(8)], 6)
            self._add_piece("head", side + "_brow", brow, "hair", stretch="head")

        self._add_piece("head", "mouth", self._face_patch(0.25, lambda x: -0.40 + 0.055 * x * x,
                                                          lambda x: -0.40 + 0.055 * x * x - 0.135 * (1.0 - x * x), 0.0035),
                        "mouth", stretch="head")
        self._add_piece("head", "teeth", self._face_patch(0.19, lambda x: -0.405 + 0.032 * x * x,
                                                          lambda x: -0.405 + 0.032 * x * x - 0.038 * (1.0 - x ** 4), 0.0050),
                        "spark", stretch="head")

    def _build_freckles(self):
        generator = random.Random(5)
        corners = 7
        spots = []
        while len(spots) < 30:
            x, y = generator.uniform(-0.66, 0.66), generator.uniform(-0.34, -0.07)
            on_cheek = (abs(abs(x) - 0.43) / 0.23) ** 2 + ((y + 0.20) / 0.13) ** 2 < 1.0
            if on_cheek and all(math.hypot(x - other_x, y - other_y) > 0.062 for other_x, other_y, _ in spots):
                spots.append((x, y, generator.uniform(0.017, 0.030)))
        freckles = Shape()
        for x, y, size in spots:
            ring = [freckles.add_point(self._on_face(x + size * math.cos(math.tau * corner / corners),
                                                     y + size * math.sin(math.tau * corner / corners), 0.0005))
                    for corner in range(corners)]
            freckles.close_ring(ring, self._on_face(x, y, 0.0015))
        self._add_piece("head", "freckles", freckles, "freckle", stretch="head", style="freckles")

    def _face_patch(self, half_width, upper, lower, lift):
        shape = Shape()
        columns, rows = 14, 4
        layers = []
        for depth in (-0.006, lift):
            layer = [[shape.add_point(self._on_face(half_width * across, upper(across) + (lower(across) - upper(across))
                                                    * row / rows, depth))
                      for across in [column / columns * 2.0 - 1.0 for column in range(columns + 1)]]
                     for row in range(rows + 1)]
            layers.append(layer)
            for row in range(rows):
                for column in range(columns):
                    shape.faces.append((layer[row][column], layer[row][column + 1],
                                        layer[row + 1][column + 1], layer[row + 1][column]))
        for row in (0, rows):
            for column in range(columns):
                shape.faces.append((layers[0][row][column], layers[0][row][column + 1],
                                    layers[1][row][column + 1], layers[1][row][column]))
        return shape

    def _build_hair(self):
        radius = self.head_radius
        locks = []

        def add_lock(around, top, length, girth, sweep):
            path = []
            steps = 7
            for step in range(steps):
                progress = step / (steps - 1)
                height = top - length * progress
                angle = around + sweep * progress ** 1.4
                level = max(-0.98, min(0.98, height))
                reach = radius * (math.sqrt(1.0 - level * level) + 0.045 + 0.03 * math.sin(math.pi * progress))
                path.append(self.head_center + Vector((math.sin(angle) * reach, height * radius, math.cos(angle) * reach)))
            path_radii = [girth * (1.0 - 0.80 * (step / (steps - 1)) ** 2.0) for step in range(steps)]
            tone = self.random_generator.uniform(0.82, 1.08)
            locks.append(tube(path, path_radii, 7, 0.55, facing=lambda point: point - self.head_center,
                              shade=lambda along, around_tube: tone * (0.86 + 0.14 * math.sin(around_tube))))

        for around, length in ((-0.62, 0.30), (-0.40, 0.26), (-0.16, 0.17), (0.10, 0.15), (0.36, 0.22), (0.60, 0.30)):
            add_lock(around, 0.66, length + 0.05, 0.020, -0.16)
        for sign in (-1.0, 1.0):
            for around, length in ((0.86, 0.50), (1.10, 0.62), (1.32, 0.50)):
                add_lock(sign * around, 0.62, length, 0.022, sign * 0.05)
        for index in range(13):
            around = math.pi + (index - 6) * 0.255
            add_lock(around, 0.55, 1.10 + self.random_generator.uniform(-0.12, 0.12), 0.030,
                     self.random_generator.uniform(-0.08, 0.08))
        scalp = ellipsoid(self.head_center + Vector((0.0, 0.004, -0.020)), (0.157, 0.145, 0.150), 22, 12)
        scalp.shades = [0.80] * len(scalp.shades)
        self._add_piece("head", "hair", merged([scalp] + locks), "hair", stretch="head")

    def _build_cap(self):
        radius = self.head_radius
        rib_count = 22

        def knit(depth):
            def relief(around, height, progress):
                rib = math.cos(around * rib_count)
                return depth * rib, 0.88 + 0.12 * rib
            return relief

        crown_stations = [(height * radius, across * radius, across * radius * 1.02, -0.05 * radius + slouch * radius)
                          for height, across, slouch in ((0.50, 1.10, 0.0), (0.75, 1.08, 0.0), (1.00, 0.96, -0.02),
                                                         (1.22, 0.72, -0.05), (1.36, 0.40, -0.07), (1.42, 0.08, -0.08))]
        crown = loft(crown_stations, rib_count * 4, 14, knit(0.0028))
        cuff_stations = [(height * radius, across * radius, across * radius * 1.02, -0.05 * radius)
                         for height, across in ((0.40, 1.08), (0.41, 1.17), (0.50, 1.205), (0.62, 1.205), (0.71, 1.17),
                                                (0.73, 1.06))]
        cuff = loft(cuff_stations, rib_count * 4, 8, knit(0.0038))
        cuff.shades = [shade * 0.88 for shade in cuff.shades]
        tilt = Matrix.Rotation(math.radians(-9.0), 3, "X")
        for shape in (crown, cuff):
            shape.points = [self.head_center + tilt @ point for point in shape.points]
        self._add_piece("head", "cap", merged([crown, cuff]), "cap", stretch="head")

        def fluff(direction):
            tuft = self.random_generator.random()
            return 0.86 + 0.26 * tuft, 0.80 + 0.22 * tuft
        summit = self.head_center + tilt @ Vector((0.0, 1.56 * radius, -0.13 * radius))
        pompom = ellipsoid(summit, (radius * 0.31,) * 3, 20, 14, fluff)
        self._add_piece("head", "pompom", pompom, "pompom", stretch="head", rigid=True, anchor=summit)

    def _build_head(self):
        self.head_center = Vector((0.0, self.head_radius * 0.95, 0.0))
        neck = loft([(-0.05, 0.060, 0.060, 0.0), (0.0, 0.056, 0.056, 0.0), (0.05, 0.060, 0.060, 0.0)], 14, 3)
        self._add_piece("head", "neck", neck, "skin", stretch="head")
        self._build_face()
        self._build_hair()
        self._build_cap()

    def _build_arm(self):
        radius, length = self.arm_radius, self.upper_arm_length
        sleeve = loft([(-length - 0.030, radius * 0.45, radius * 0.45, 0.0), (-length - 0.012, radius * 0.92, radius * 0.92, 0.0),
                       (-length + 0.03, radius * 1.10, radius * 1.10, 0.0), (-0.09, radius * 1.16, radius * 1.16, 0.0),
                       (-0.03, radius * 1.17, radius * 1.20, 0.0), (0.012, radius * 1.04, radius * 1.12, 0.0),
                       (0.036, radius * 0.66, radius * 0.74, 0.0), (0.045, radius * 0.12, radius * 0.12, 0.0)],
                      18, 24, self._puffs((-0.145, -0.085, -0.025), 0.006, 0.0010))
        self._add_piece("upper_arm", "sleeve", sleeve, "coat", stretch="limb", style="quilted")

        length = self.forearm_length
        sleeve = loft([(-length - 0.004, radius * 0.60, radius * 0.60, 0.0), (-length + 0.004, radius * 1.02, radius * 1.02, 0.0),
                       (-length + 0.03, radius * 1.10, radius * 1.10, 0.0), (-0.06, radius * 1.10, radius * 1.10, 0.0),
                       (0.0, radius * 1.04, radius * 1.04, 0.0), (0.034, radius * 0.72, radius * 0.72, 0.0),
                       (0.046, radius * 0.12, radius * 0.12, 0.0)],
                      18, 20, self._puffs((-0.125, -0.07, -0.015), 0.006, 0.0010))
        self._add_piece("forearm", "sleeve", sleeve, "coat", stretch="limb", style="quilted")

        def ribs(around, height, progress):
            return 0.0016 * math.cos(around * 12.0), 0.86 + 0.14 * math.cos(around * 12.0)
        cuff = loft([(-length - 0.022, 0.030, 0.030, 0.0), (-length - 0.016, 0.040, 0.040, 0.0),
                     (-length + 0.006, 0.042, 0.042, 0.0), (-length + 0.016, 0.030, 0.030, 0.0)], 36, 5, ribs)
        self._add_piece("forearm", "mitten_cuff", cuff, "mitten", stretch="limb")
        size = self.mitten_radius
        palm_center = Vector((0.0, -length - size * 0.78, 0.0))
        mitten = fused([ellipsoid(palm_center, (size * 0.62, size * 1.05, size * 0.86), 20, 14),
                             ellipsoid(palm_center + Vector((0.0, -size * 0.42, 0.002)), (size * 0.56, size * 0.78, size * 0.78), 20, 14),
                             tube([palm_center + Vector((0.0, size * 0.42, size * 0.42)),
                                   palm_center + Vector((0.0, size * 0.10, size * 0.92)),
                                   palm_center + Vector((0.0, -size * 0.32, size * 1.16))],
                                  [size * 0.30, size * 0.34, size * 0.27], 12),
                             ellipsoid(palm_center + Vector((0.0, -size * 0.36, size * 1.17)), (size * 0.26,) * 3, 12, 8)],
                            0.0035, 620)
        self._add_piece("forearm", "mitten", mitten, "mitten")

    def _prepare_duffle_surface(self):
        width, depth = self.torso_width, self.torso_depth
        self.duffle_stations = [(height, width * across, depth * deep, 0.0) for height, across, deep in
                                ((-0.152, 0.98, 1.00), (-0.145, 1.17, 1.22), (-0.08, 1.13, 1.17), (0.00, 1.07, 1.11),
                                 (0.10, 1.03, 1.08), (0.18, 1.02, 1.04), (0.25, 1.06, 0.98), (0.30, 1.08, 0.88),
                                 (0.340, 0.84, 0.74), (0.375, 0.42, 0.55))]
        self.duffle_squareness = 2.25
        self.duffle_outline = [catmull_rom(self.duffle_stations, step / 600 * (len(self.duffle_stations) - 1))
                               for step in range(601)]
        self.duffle_heights = [station[0] for station in self.duffle_outline]

    def _duffle_point(self, around, height, lift):
        _, radius_x, radius_z, _ = self.duffle_outline[min(600, bisect.bisect_left(self.duffle_heights, height))]
        sine, cosine = math.sin(around), math.cos(around)
        rounding = (abs(sine) ** self.duffle_squareness
                    + abs(cosine) ** self.duffle_squareness) ** (-1.0 / self.duffle_squareness)
        return Vector((sine * (radius_x * rounding + lift), height, cosine * (radius_z * rounding + lift)))

    def _duffle_patch(self, middle, half_angle, bottom, top, lift, columns, rows, corner=0.0):
        shape = Shape()
        half_height = (top - bottom) / 2.0
        half_width = half_angle * 0.15
        grid = []
        for row in range(rows + 1):
            line = []
            for column in range(columns + 1):
                across, up = column / columns * 2.0 - 1.0, row / rows * 2.0 - 1.0
                edge = max(abs(across), abs(up))
                if corner and up < 0.0:
                    corner_x, corner_y = corner / half_width, corner / half_height
                    beyond_x = max(0.0, (abs(across) - 1.0 + corner_x) / corner_x)
                    beyond_y = max(0.0, (-up - 1.0 + corner_y) / corner_y)
                    if beyond_x > 0.0 and beyond_y > 0.0:
                        pull = max(beyond_x, beyond_y) / math.hypot(beyond_x, beyond_y)
                        across = math.copysign(1.0 - corner_x + beyond_x * pull * corner_x, across)
                        up = -(1.0 - corner_y + beyond_y * pull * corner_y)
                stitched = 1.0 - 0.30 * bell(edge - 0.86, 0.05)
                line.append(shape.add_point(self._duffle_point(middle + across * half_angle,
                                                               (top + bottom) / 2.0 + up * half_height, lift), stitched))
            grid.append(line)
        for row in range(rows):
            for column in range(columns):
                shape.faces.append((grid[row][column], grid[row][column + 1],
                                    grid[row + 1][column + 1], grid[row + 1][column]))
        border = ([(0, column) for column in range(columns)] + [(row, columns) for row in range(rows)]
                  + [(rows, column) for column in range(columns, 0, -1)] + [(row, 0) for row in range(rows, 0, -1)])
        rims = []
        for row, column in border:
            raised = shape.points[grid[row][column]]
            inward = Vector((raised.x, 0.0, raised.z)).normalized() * (lift + 0.008)
            rims.append((shape.add_point(raised, 0.62), shape.add_point(raised - inward, 0.50)))
        for (raised, sunk), (next_raised, next_sunk) in zip(rims, rims[1:] + rims[:1]):
            shape.faces.append((raised, next_raised, next_sunk, sunk))
        return shape

    def _add_duffle_piece(self, name, shape, slot, mix_slot=None):
        self._add_piece("torso", "duffle_" + name, shape, slot, mix_slot, stretch="torso", style="duffle")

    def _build_duffle_torso(self):
        self._prepare_duffle_surface()

        def folds(around, height, progress):
            looseness = max(0.0, min(1.0, (0.08 - height) / 0.22))
            fold = math.sin(around * 5.0 + 0.6 + height * 4.0)
            hem = bell(height + 0.126, 0.004)
            return 0.0035 * looseness * fold - 0.0015 * hem, 1.0 + 0.07 * looseness * fold - 0.28 * hem
        self._add_duffle_piece("coat", loft(self.duffle_stations, 40, 40, folds, self.duffle_squareness), "coat")

        yokes = [self._duffle_patch(sign * 0.70, 0.56, 0.205, 0.345, 0.0060, 14, 10, 0.030) for sign in (1.0, -1.0)]
        yokes.append(self._duffle_patch(math.pi, 1.30, 0.200, 0.345, 0.0060, 26, 10, 0.030))
        self._add_duffle_piece("yoke", merged(yokes), "coat")
        self._add_duffle_piece("placket", self._duffle_patch(0.0, 0.165, -0.146, 0.340, 0.0085, 8, 30), "coat")
        pockets = [self._duffle_patch(sign * 0.74, 0.36, -0.118, 0.002, 0.0080, 12, 12, 0.024) for sign in (1.0, -1.0)]
        bands = [self._duffle_patch(sign * 0.74, 0.365, -0.018, 0.005, 0.0105, 12, 3) for sign in (1.0, -1.0)]
        self._add_duffle_piece("pockets", merged(pockets + bands), "coat")

        for index, height in enumerate((0.165, 0.050)):
            tabs = [self._duffle_patch(sign * 0.44, 0.125, height - 0.017, height + 0.017, 0.0100, 6, 6)
                    for sign in (1.0, -1.0)]
            self._add_duffle_piece("tabs_%d" % index, merged(tabs), "trim")
            cords = []
            for sign in (1.0, -1.0):
                for strand in (-1.0, 1.0):
                    path = [self._duffle_point(sign * 0.33 * (1.0 - step / 8), height + strand * 0.0042
                                               * math.cos(math.pi * step / 5), 0.0125) for step in range(9)]
                    cords.append(tube(path, [0.0038] * 9, 7))
            cord = merged(cords)
            cord.weights = [0.55 if self.random_generator.random() < 0.10 else 0.0 for _ in cord.points]
            self._add_duffle_piece("cords_%d" % index, cord, "cord", "spark")
            middle = self._duffle_point(0.0, height, 0.0225)
            lean = Vector((0.0050, -0.027, 0.0))
            steps = [step / 8 * 2.0 - 1.0 for step in range(9)]
            toggle = tube([middle + lean * step for step in steps],
                          [0.0108 * (1.0 - 0.30 * abs(step) ** 8) for step in steps], 14)
            for point_index, point in enumerate(toggle.points):
                across_axis = point - middle - lean * ((point - middle).dot(lean) / lean.dot(lean))
                if across_axis.length > 1e-6:
                    toggle.weights[point_index] = 0.80 * bell((across_axis.normalized()
                                                               - Vector((-0.35, 0.0, 0.94))).length, 0.30)
            self._add_duffle_piece("toggle_%d" % index, toggle, "trim", "spark")

        self._build_duffle_hood()

    def _hood_ring(self, spread, height, back_drop, front_radius, back_radius, lift_back, opening, steps):
        path, radii = [], []
        for step in range(steps):
            around = opening + (math.tau - 2.0 * opening) * step / (steps - 1)
            behind = (1.0 - math.cos(around)) / 2.0
            path.append(Vector((math.sin(around) * spread, height + lift_back * behind,
                                math.cos(around) * spread * 0.90 - back_drop * behind ** 2)))
            radii.append(front_radius + (back_radius - front_radius) * behind)
        return path, radii

    def _build_duffle_hood(self):
        path, radii = self._hood_ring(0.112, 0.340, 0.022, 0.020, 0.036, 0.022, 0.30, 34)
        rim = tube(path, radii, 14, 1.0, facing=lambda point: (point.x, 0.0, point.z))
        pouch = ellipsoid((0.0, 0.305, -0.132), (0.142, 0.082, 0.050), 30, 18)
        tip = ellipsoid((0.0, 0.250, -0.140), (0.098, 0.080, 0.040), 26, 16)
        self._add_duffle_piece("hood", fused([rim, pouch, tip], 0.0065, 2000), "coat")

        path, radii = self._hood_ring(0.092, 0.352, 0.020, 0.018, 0.032, 0.022, 0.26, 60)
        radii = [radius * (1.0 - 0.13 * bell((step % 6) - 3.0, 0.9)) for step, radius in enumerate(radii)]
        lining = tube(path, radii, 14, 1.0, facing=lambda point: (point.x, 0.0, point.z),
                      shade=lambda along, around: 0.72 + 0.28 * abs(math.sin(along * math.pi * 10.0)))
        self._add_duffle_piece("lining", lining, "trim")

    def _build_duffle_sleeves(self):
        radius, length = self.arm_radius, self.upper_arm_length

        def upper_folds(around, height, progress):
            fold = bell(height + 0.155, 0.012) * math.sin(around * 2.0) + 0.6 * bell(height + 0.12, 0.012) * math.cos(around * 2.0)
            return 0.0022 * fold, 1.0 + 0.10 * fold
        upper = loft([(-length - 0.030, radius * 0.45, radius * 0.45, 0.0), (-length - 0.012, radius * 0.96, radius * 0.96, 0.0),
                      (-length + 0.03, radius * 1.12, radius * 1.12, 0.0), (-0.09, radius * 1.15, radius * 1.17, 0.0),
                      (-0.03, radius * 1.15, radius * 1.18, 0.0), (0.012, radius * 1.02, radius * 1.10, 0.0),
                      (0.036, radius * 0.66, radius * 0.74, 0.0), (0.045, radius * 0.12, radius * 0.12, 0.0)],
                     20, 24, upper_folds)
        self._add_piece("upper_arm", "duffle_sleeve", upper, "coat", stretch="limb", style="duffle")

        length = self.forearm_length

        def hem(around, height, progress):
            seam = bell(height + length - 0.022, 0.0035)
            fold = bell(height + 0.035, 0.010) * math.cos(around * 2.0)
            return 0.0020 * fold - 0.0014 * seam, 1.0 - 0.30 * seam + 0.10 * fold
        lower = loft([(-length + 0.004, radius * 0.80, radius * 0.80, 0.0), (-length - 0.006, radius * 1.10, radius * 1.10, 0.0),
                      (-length + 0.002, radius * 1.27, radius * 1.27, 0.0), (-length + 0.03, radius * 1.24, radius * 1.24, 0.0),
                      (-0.06, radius * 1.16, radius * 1.16, 0.0), (0.0, radius * 1.09, radius * 1.09, 0.0),
                      (0.034, radius * 0.74, radius * 0.74, 0.0), (0.046, radius * 0.12, radius * 0.12, 0.0)], 20, 30, hem)
        self._add_piece("forearm", "duffle_sleeve", lower, "coat", stretch="limb", style="duffle")

    def _build_leg(self):
        radius, length = self.leg_radius, self.thigh_length
        thigh = loft([(-length - 0.040, radius * 0.45, radius * 0.45, 0.0), (-length - 0.018, radius * 0.92, radius * 0.92, 0.0),
                      (-length + 0.03, radius * 1.05, radius * 1.05, 0.0), (-0.12, radius * 1.14, radius * 1.16, 0.0),
                      (-0.03, radius * 1.22, radius * 1.30, -0.004), (0.03, radius * 1.10, radius * 1.18, -0.004),
                      (0.066, radius * 0.40, radius * 0.40, 0.0)], 18, 20, self._puffs((-0.205, 0.5), 0.003, 0.0016))
        self._add_piece("thigh", "trouser", thigh, "trouser", stretch="limb")

        length = self.shin_length
        boot_top = -length + 0.105
        shin = loft([(boot_top - 0.030, radius * 0.70, radius * 0.70, 0.0), (boot_top - 0.012, radius * 1.12, radius * 1.12, 0.0),
                     (boot_top + 0.02, radius * 1.18, radius * 1.18, 0.0), (-0.07, radius * 1.05, radius * 1.07, 0.0),
                     (0.0, radius * 1.02, radius * 1.05, 0.002), (0.045, radius * 0.72, radius * 0.72, 0.0),
                     (0.060, radius * 0.12, radius * 0.12, 0.0)], 18, 18, self._puffs((-0.105, 0.5), 0.004, 0.0018))
        self._add_piece("shin", "trouser", shin, "trouser", stretch="limb")

        ground = -length - self.ankle_height
        shaft = loft([(ground + 0.02, radius * 0.92, radius * 0.95, 0.0), (ground + 0.07, radius * 0.98, radius * 1.02, 0.0),
                      (boot_top - 0.02, radius * 1.10, radius * 1.10, 0.0), (boot_top - 0.012, radius * 0.95, radius * 0.95, 0.0)], 24, 10)
        foot = fused([shaft,
                            ellipsoid((0.0, ground + 0.046, radius * 0.95), (radius * 1.06, 0.044, radius * 1.18), 20, 12),
                            ellipsoid((0.0, ground + 0.040, radius * 0.10), (radius * 1.00, 0.040, radius * 1.15), 20, 12)],
                           0.0045, 700)
        for point in foot.points:
            point.y = max(point.y, ground + 0.010)
        self._add_piece("shin", "boot", foot, "boot", stretch="limb")

        sole = Shape()
        rings = []
        for height, grow in ((0.0, 0.96), (0.004, 1.02), (0.014, 1.03), (0.018, 0.96)):
            ring = []
            for segment in range(28):
                around = math.tau * segment / 28
                forward = math.cos(around)
                half_width = radius * (1.02 + 0.10 * forward - 0.10 * (1.0 - forward ** 2) * 0.4)
                ring.append(sole.add_point((math.sin(around) * half_width * grow, ground + height,
                                            radius * 0.55 + forward * radius * 1.62 * grow), 0.55))
            rings.append(ring)
        sole.join_rings(rings)
        sole.close_ends(rings)
        self._add_piece("shin", "sole", sole, "boot", stretch="limb")

        def fleece(around, height, progress):
            tuft = self.random_generator.random()
            return 0.006 * tuft - 0.002, 0.82 + 0.20 * tuft
        trim = loft([(boot_top - 0.040, radius * 0.95, radius * 0.95, 0.0), (boot_top - 0.034, radius * 1.24, radius * 1.24, 0.0),
                     (boot_top - 0.016, radius * 1.32, radius * 1.32, 0.0), (boot_top + 0.002, radius * 1.24, radius * 1.24, 0.0),
                     (boot_top + 0.006, radius * 0.95, radius * 0.95, 0.0)], 26, 7, fleece)
        self._add_piece("shin", "boot_trim", trim, "pompom", stretch="limb")

        laces = []
        for step in range(3):
            level = ground + 0.074 + 0.020 * step
            front = radius * (1.42 - 0.20 * step)
            laces.append(tube([(-0.024, level + 0.004, front - 0.012), (0.0, level, front), (0.024, level + 0.004, front - 0.012)],
                              [0.0036] * 3, 6))
        self._add_piece("shin", "laces", merged(laces), "pompom", stretch="limb")

    def build(self):
        for part, place in self.part_places.items():
            root = bpy.data.objects.new("child_" + part, None)
            root.empty_display_size = 0.04
            root.location = TO_BLENDER @ Vector(place)
            bpy.context.scene.collection.objects.link(root)
            self.part_roots[part] = root
        self._build_torso()
        self._build_head()
        self._build_arm()
        self._build_leg()
        self._build_duffle_torso()
        self._build_duffle_sleeves()
        self._build_freckles()
        for part, pieces in self.pieces.items():
            shared = [piece for piece in pieces if piece["style"] == "any"]
            quilted = [piece for piece in pieces if piece["style"] == "quilted"]
            duffle = [piece for piece in pieces if piece["style"] == "duffle"]
            self.occlusion.bake(shared + quilted)
            if duffle:
                self.occlusion.bake(duffle, shared)
            for style, styled in (("quilted", quilted), ("duffle", duffle)):
                print(part, style, "triangles", sum(len(polygon.vertices) - 2 for piece in shared + styled
                                                    for polygon in piece.data.polygons))


bpy.ops.wm.read_factory_settings(use_empty=True)
ChildBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS_FOLDER, "child.blend"), compress=True)
