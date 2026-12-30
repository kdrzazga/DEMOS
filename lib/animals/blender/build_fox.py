import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

ANIMALS_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(ANIMALS_FOLDER, "..", "..")))

from lib.modelling.fur import FurCoat
from lib.modelling.piece_export import export_pieces
from lib.modelling.piece_scene import PieceScene
from lib.modelling.shapes import TO_BLENDER, OcclusionBaker, Shape, catmull_rom, ellipsoid, fused, merged, tube


def rise(value, start, end):
    share = max(0.0, min(1.0, (value - start) / (end - start)))
    return share * share * (3.0 - 2.0 * share)


class FoxBuilder:
    def __init__(self):
        self.coloring_leg = False
        self.random_generator = random.Random(5)
        self.coat = FurCoat(self.random_generator)
        self.scene = PieceScene({"rust": (0.72, 0.30, 0.09), "cream": (0.93, 0.87, 0.77), "charcoal": (0.10, 0.075, 0.065),
                                 "nose": (0.05, 0.045, 0.05), "amber": (0.72, 0.40, 0.08), "spark": (1.0, 1.0, 1.0),
                                 "tongue": (0.80, 0.38, 0.38)})
        self.tail_path = [(0.0, 0.365, -0.33), (0.0, 0.345, -0.43), (0.0, 0.295, -0.55), (0.0, 0.262, -0.68),
                          (0.0, 0.268, -0.80), (0.0, 0.29, -0.86)]
        self.tail_radii = [0.026, 0.040, 0.056, 0.058, 0.034, 0.008]

    def _swept(self, path, radii, sides, rows):
        points, sizes = [], []
        for row in range(rows + 1):
            position = (len(path) - 1) * row / rows
            points.append(catmull_rom(path, position))
            sizes.append(max(0.003, catmull_rom([(radius,) for radius in radii], position)[0]))
        return tube(points, sizes, sides, facing=lambda point: (0.0, 1.0, 0.02))

    def _fur_color(self, place, normal, generator):
        x, y, z = place
        light = dark = 0.0
        if z > 0.31 and y > 0.44:
            light = rise(0.512 - 0.10 * max(0.0, z - 0.44) + 0.012 - y, -0.006, 0.014) * rise(abs(x) + 0.55 * max(0.0, z - 0.40), 0.018, 0.034)
            light = max(light, rise(0.492 - y, 0.0, 0.012))
            dark = 0.75 * math.exp(-((abs(x) - 0.017) / 0.007) ** 2 - ((z - 0.478) / 0.028) ** 2) * rise(y, 0.500, 0.510)
        elif z > -0.34:
            belly = rise(-normal.y, 0.25, 0.75) * rise(y, 0.19, 0.23)
            throat = rise(normal.z - 0.35 * normal.y, 0.42, 0.80) * rise(z, 0.17, 0.24) * rise(0.055 - abs(x), -0.02, 0.02)
            light = max(belly, throat)
            leg = rise(0.21 - y, 0.0, 0.075)
            light *= 0.0 if self.coloring_leg else 1.0 - leg
            dark = leg
        else:
            light = rise(-0.735 - z + 0.02 * noise.noise(Vector((x, y, z)) * 30.0), 0.0, 0.035)
            dark = 0.35 * rise(normal.y, 0.1, 0.8) * (1.0 - light)
        saddle = rise(normal.y, 0.35, 0.95) * (1.0 - light) * (1.0 - dark)
        patch = noise.noise(Vector((x, y, z)) * 9.0)
        brightness = 1.0 + 0.16 * patch - 0.10 * saddle + generator.uniform(-0.14, 0.14)
        if dark < 0.4 and light < 0.4:
            chance = generator.random()
            if chance < 0.07 + 0.13 * saddle:
                dark = max(dark, generator.uniform(0.35, 0.7))
            elif chance < 0.36:
                light = max(light, generator.uniform(0.08, 0.30))
        return brightness, light, dark

    def _add_skin(self, part, name, skin):
        for index, normal in enumerate(self.coat._outward_normals(skin)):
            brightness, light, dark = self._fur_color(skin.points[index], normal, self.random_generator)
            skin.shades[index] = 0.80 * brightness
            skin.weights[index], skin.second_weights[index] = light, dark
        self.scene.add(part, name, skin, "rust", "cream", "charcoal")

    def _add_fur(self, part, skin, tufts_per_area, hair):
        fur, normals = self.coat.grow(skin, tufts_per_area, hair, self._fur_color)
        for index, normal in enumerate(normals):
            fur.shades[index] *= 0.86 + 0.14 * normal.y
        self.scene.add(part, "fur", fur, "rust", "cream", "charcoal")
        self.scene.pieces[part][-1].data.normals_split_custom_set_from_vertices([TO_BLENDER @ normal for normal in normals])

    def _build_body(self):
        torso = self._swept([(0.0, 0.345, -0.365), (0.0, 0.340, -0.31), (0.0, 0.335, -0.21), (0.0, 0.345, -0.08), (0.0, 0.330, 0.06),
                             (0.0, 0.325, 0.17), (0.0, 0.350, 0.25), (0.0, 0.365, 0.285)],
                            [0.035, 0.078, 0.092, 0.078, 0.094, 0.104, 0.074, 0.035], 18, 26)
        for point in torso.points:
            point.x *= 0.86
        neck = self._swept([(0.0, 0.355, 0.17), (0.0, 0.415, 0.245), (0.0, 0.475, 0.31), (0.0, 0.505, 0.345)], [0.090, 0.075, 0.058, 0.050], 14, 10)
        muscles = [ellipsoid((sign * 0.052, 0.290, 0.165), (0.038, 0.085, 0.055), 12, 8) for sign in (-1.0, 1.0)]
        muscles += [ellipsoid((sign * 0.050, 0.300, -0.235), (0.044, 0.088, 0.078), 12, 8) for sign in (-1.0, 1.0)]
        skin = fused([torso, neck, *muscles], 0.011, 1500)
        self._add_skin("body", "skin", skin)

        def hair(place, normal):
            up_neck = rise(place.z, 0.17, 0.27) * rise(place.y, 0.33, 0.42)
            chest = rise(normal.z, 0.2, 0.7) * rise(place.z, 0.15, 0.24)
            flow = Vector((0.0, -0.30, -1.0)).lerp(Vector((0.0, -0.75, -0.65)), up_neck).lerp(Vector((0.0, -1.0, 0.10)), chest)
            belly = rise(-normal.y, 0.4, 0.9)
            return flow, 0.040 + 0.020 * max(up_neck, chest) - 0.012 * belly, 0.0115, 20.0 + 12.0 * max(up_neck, chest)
        self._add_fur("body", skin, 11500, hair)

    def _build_head(self):
        skull = [ellipsoid((0.0, 0.528, 0.382), (0.060, 0.052, 0.066), 16, 11), ellipsoid((0.0, 0.538, 0.408), (0.042, 0.032, 0.040), 12, 8)]
        skull += [ellipsoid((sign * 0.034, 0.506, 0.388), (0.038, 0.034, 0.040), 12, 8) for sign in (-1.0, 1.0)]
        muzzle = self._swept([(0.0, 0.520, 0.405), (0.0, 0.515, 0.445), (0.0, 0.508, 0.490), (0.0, 0.504, 0.530), (0.0, 0.503, 0.541)],
                             [0.040, 0.029, 0.0195, 0.0145, 0.008], 14, 14)
        skin = fused([*skull, muzzle], 0.006, 1300)
        self._add_skin("head", "skin", skin)

        def hair(place, normal):
            if place.z > 0.525 or self._near_eye(place):
                return None
            snout = rise(place.z, 0.40, 0.46)
            cheek = rise(abs(place.x), 0.035, 0.060) * rise(0.535 - place.y, 0.0, 0.03) * (1.0 - snout)
            flow = Vector((math.copysign(0.35, place.x) * min(1.0, abs(place.x) * 40.0), 0.05, -1.0))
            flow = flow.lerp(Vector((math.copysign(0.75, place.x), -0.55, -0.70)), cheek)
            length = 0.020 + 0.026 * cheek - 0.011 * snout
            return flow, length, 0.0070 + 0.0025 * cheek - 0.0030 * snout, 15.0 + 16.0 * cheek - 6.0 * snout
        self._add_fur("head", skin, 34000, hair)
        self._build_face(skin)

    def _near_eye(self, place):
        return math.dist((abs(place.x), place.y, place.z), self.eye_spot) < 0.0125

    def _place_on(self, surface, origin, direction):
        return surface.ray_cast(Vector(origin), Vector(direction).normalized())

    def _build_face(self, skin):
        rims, irises, pupils, sparks, whiskers = [], [], [], [], []
        surface = BVHTree.FromPolygons([tuple(point) for point in skin.points], [tuple(face) for face in skin.faces])
        for sign in (-1.0, 1.0):
            place, normal, _, _ = self._place_on(surface, (0.0, 0.530, 0.385), (sign * 0.56, 0.20, 0.95))
            outward = Vector((sign * 0.52, 0.12, 0.85)).normalized()
            across = Vector((0.0, 1.0, 0.0)).cross(outward).normalized()
            slant = (across * sign + Vector((0.0, 0.34, 0.0))).normalized()
            upright = outward.cross(slant).normalized()

            def disc(size_across, size_up, thickness, forward, aside=0.0, above=0.0):
                shape = ellipsoid((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), 14, 9)
                center = place + outward * forward + slant * aside + upright * above
                shape.points = [center + slant * point.x * size_across + upright * point.y * size_up + outward * point.z * thickness
                                for point in shape.points]
                return shape
            rims.append(disc(0.0128, 0.0076, 0.0050, 0.0005))
            irises.append(disc(0.0090, 0.0056, 0.0050, 0.0022))
            pupils.append(disc(0.0034, 0.0050, 0.0040, 0.0040))
            sparks.append(disc(0.0016, 0.0016, 0.0014, 0.0076, 0.0022, 0.0026))
            for index in range(4):
                root = Vector((sign * 0.0135, 0.503 - 0.0025 * (index % 2), 0.505 - 0.007 * index))
                reach = Vector((sign * 0.075, 0.012 - 0.011 * index, -0.018 - 0.008 * index))
                whiskers.append(tube([root, root + reach * 0.5 + Vector((0.0, 0.004, 0.0)), root + reach], [0.0007, 0.0005, 0.0002], 3))
        self.scene.add("head", "eye_rims", merged(rims), "nose")
        self.scene.add("head", "irises", merged(irises), "amber")
        self.scene.add("head", "pupils", merged(pupils), "nose")
        self.scene.add("head", "sparks", merged(sparks), "spark")
        self.scene.add("head", "whiskers", merged(whiskers), "charcoal")
        nose = [ellipsoid((0.0, 0.508, 0.543), (0.0115, 0.0085, 0.0085), 12, 8)]
        nose += [ellipsoid((sign * 0.0055, 0.505, 0.547), (0.0052, 0.0050, 0.0050), 8, 6) for sign in (-1.0, 1.0)]
        self.scene.add("head", "nose_tip", merged(nose), "nose")

    def _build_jaw(self):
        skin = self._swept([(0.0, 0.490, 0.415), (0.0, 0.490, 0.455), (0.0, 0.492, 0.495), (0.0, 0.493, 0.524)], [0.020, 0.0165, 0.0115, 0.0060], 10, 8)
        self._add_skin("jaw", "skin", skin)
        self._add_fur("jaw", skin, 26000, lambda place, normal: (Vector((0.0, -0.25, -1.0)), 0.013, 0.0060, 12.0) if normal.y < 0.3 else None)
        tongue = ellipsoid((0.0, 0.5015, 0.478), (0.0085, 0.0022, 0.032), 10, 6)
        self.scene.add("jaw", "tongue", tongue, "tongue")

    def _build_ear(self):
        base, tip = Vector((0.037, 0.546, 0.362)), Vector((0.057, 0.642, 0.356))
        across, front = Vector((0.92, -0.18, -0.25)).normalized(), Vector((0.26, 0.05, 0.96)).normalized()
        rows, columns = 8, 9
        for name, depth, inner in (("back", 0.0, False), ("inside", 0.0035, True)):
            shape = Shape()
            rings = []
            for row in range(rows + 1):
                climb = row / rows
                half_width = 0.031 * (1.0 - climb ** 1.7) ** 0.85 * (0.86 if inner else 1.0) + 0.0008
                center = base.lerp(tip, climb * (0.95 if inner else 1.0))
                ring = []
                for column in range(columns):
                    side = 2.0 * column / (columns - 1) - 1.0
                    curve = 0.020 * (1.0 - 0.6 * climb) * side * side
                    ring.append(shape.add_point(center + across * half_width * side + front * (curve - 0.012 + depth),
                                                0.62 + 0.38 * side * side if inner else 1.0,
                                                0.0 if inner else 0.0, 0.0 if inner else rise(climb, 0.25, 0.65)))
                rings.append(ring)
            for lower, upper in zip(rings, rings[1:]):
                for column in range(columns - 1):
                    shape.faces.append((lower[column], lower[column + 1], upper[column + 1], upper[column]))
            self.scene.add("ear", name, shape, "cream" if inner else "rust", None if inner else "cream", None if inner else "charcoal")
            normals = [(front * (1.0 if inner else -1.0) + across * 0.5 * (2.0 * (index % columns) / (columns - 1) - 1.0) * (-1.0 if inner else 1.0)).normalized()
                       for index in range(len(shape.points))]
            self.scene.pieces["ear"][-1].data.normals_split_custom_set_from_vertices([TO_BLENDER @ normal for normal in normals])
        fluff, normals = Shape(), []
        for index in range(34):
            side = self.random_generator.uniform(-0.9, 0.9)
            climb = self.random_generator.uniform(0.0, 0.45)
            root = base.lerp(tip, climb) + across * side * 0.024 * (1.0 - climb) + front * (0.014 * side * side - 0.006)
            reach = (Vector((0.0, 1.0, 0.0)) * 0.028 - across * side * 0.012 + front * 0.010) * self.random_generator.uniform(0.7, 1.2)
            brightness = self.random_generator.uniform(0.85, 1.08)
            corners = [fluff.add_point(root + across * width, brightness * 0.8) for width in (-0.0026, 0.0026)]
            corners.append(fluff.add_point(root + reach, brightness))
            fluff.faces.append(tuple(corners))
            normals += [front] * 3
        self.scene.add("ear", "fluff", fluff, "cream")
        self.scene.pieces["ear"][-1].data.normals_split_custom_set_from_vertices([TO_BLENDER @ normal for normal in normals])

    def _leg_piece(self, part, path, radii, tufts, length):
        skin = self._swept(path, radii, 10, 10)
        self._add_skin(part, "skin", skin)
        direction = (Vector(path[-1]) - Vector(path[0])).normalized()
        self._add_fur(part, skin, tufts, lambda place, normal: (direction + Vector((0.0, 0.0, -0.25)), length, length * 0.36, 13.0))

    def _paw(self, part, x, z):
        paw = [ellipsoid((x, 0.019, z), (0.021, 0.019, 0.031), 12, 8)]
        paw += [ellipsoid((x + step * 0.0098, 0.012, z + 0.027 - 0.004 * abs(step)), (0.0075, 0.011, 0.013), 8, 6)
                for step in (-1.5, -0.5, 0.5, 1.5)]
        self.scene.add(part, "paw", merged(paw), "charcoal")

    def _build_legs(self):
        self.coloring_leg = True
        x = 0.056
        self._leg_piece("front_upper", [(x, 0.315, 0.165), (x, 0.255, 0.160), (x, 0.195, 0.145)], [0.040, 0.034, 0.024], 14000, 0.026)
        self._leg_piece("front_lower", [(x, 0.200, 0.145), (x, 0.130, 0.158), (x, 0.060, 0.163), (x, 0.022, 0.168)],
                        [0.023, 0.0175, 0.0150, 0.0165], 26000, 0.017)
        self._paw("front_lower", x, 0.178)
        self._leg_piece("hind_thigh", [(x, 0.325, -0.235), (x, 0.265, -0.220), (x, 0.205, -0.195)], [0.056, 0.048, 0.030], 12500, 0.032)
        self._leg_piece("hind_shin", [(x, 0.215, -0.195), (x, 0.165, -0.240), (x, 0.118, -0.285)], [0.031, 0.023, 0.0165], 22000, 0.021)
        self._leg_piece("hind_foot", [(x, 0.125, -0.288), (x, 0.070, -0.275), (x, 0.022, -0.262)], [0.0165, 0.0140, 0.0160], 26000, 0.015)
        self._paw("hind_foot", x, -0.250)
        self.coloring_leg = False

    def _build_tail(self):
        spans = (("tail_base", 0.0, 1.7), ("tail_middle", 1.45, 3.2), ("tail_tip", 2.95, 5.0))
        radii = [(radius,) for radius in self.tail_radii]
        for part, start, end in spans:
            steps = [start + (end - start) * step / 9 for step in range(10)]
            path = [catmull_rom(self.tail_path, step) for step in steps]
            sizes = [max(0.004, catmull_rom(radii, step)[0]) * 0.72 for step in steps]
            skin = tube(path, sizes, 12, facing=lambda point: (0.0, 1.0, 0.02))
            self._add_skin(part, "skin", skin)
            ends = [Vector(path[0]), Vector(path[-1])]

            def hair(place, normal, path=path):
                nearest = min(range(len(path) - 1), key=lambda index: (Vector(path[index]) - place).length)
                flow = Vector(path[nearest + 1]) - Vector(path[nearest])
                thick = rise(-place.z, 0.36, 0.52)
                return flow.normalized(), 0.036 + 0.036 * thick, 0.0110 + 0.0035 * thick, 24.0
            self._add_fur(part, skin, 16500, hair)

    def build(self, name):
        self.eye_spot = (0.0385, 0.544, 0.430)
        self._build_body()
        self._build_head()
        self._build_jaw()
        self._build_ear()
        self._build_legs()
        self._build_tail()
        skins = [piece for pieces in self.scene.pieces.values() for piece in pieces if piece.name.endswith("skin")]
        OcclusionBaker(0.10, 0.45, {}).bake(skins)
        self.scene.report()
        folder = os.path.join(ANIMALS_FOLDER, "models")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, name + ".blend"), compress=True)
        export_pieces(os.path.join(folder, name + ".npz"))


bpy.ops.wm.read_factory_settings(use_empty=True)
FoxBuilder().build("fox")
