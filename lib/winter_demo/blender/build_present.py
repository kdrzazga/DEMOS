import math
import os
import sys

import bpy
from mathutils import Vector, noise

WINTER_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(WINTER_FOLDER, "..", "..")))

from lib.modelling.piece_scene import PieceScene
from lib.modelling.shapes import OcclusionBaker, Shape, bell, ellipsoid, merged, tube


class PresentBuilder:
    def __init__(self):
        self.half_size = 0.21
        self.floor_y = -0.17
        self.box_top_y = 0.125
        self.wall_thickness = 0.012
        self.lid_half_size = 0.224
        self.lid_half_height = 0.045
        self.ribbon_half_width = 0.036
        self.scene = PieceScene({"paper": (0.85, 0.12, 0.16), "inside": (0.42, 0.05, 0.08),
                                 "ribbon": (0.98, 0.82, 0.22), "ribbon_light": (1.0, 0.94, 0.62)})

    def _square_ring(self, half_size, corner):
        flat = half_size - corner
        shares = (-0.97, -0.70, -0.42, -0.14, 0.14, 0.42, 0.70, 0.97)
        points = []
        for side in range(4):
            turn = side * math.pi / 2.0
            along = [(share * flat, half_size) for share in shares]
            bend = [(flat + corner * math.sin(math.pi / 2.0 * step / 4), flat + corner * math.cos(math.pi / 2.0 * step / 4))
                    for step in range(5)]
            for x, z in along + bend:
                points.append((x * math.cos(turn) + z * math.sin(turn), -x * math.sin(turn) + z * math.cos(turn)))
        return points

    def _shell(self, stations):
        shape = Shape()
        rings = []
        for half_size, height, inside in stations:
            ring = []
            for x, z in self._square_ring(half_size, min(0.014, half_size * 0.5)):
                crease = noise.noise(Vector((x * 14.0, height * 14.0, z * 14.0)))
                wrinkle = 0.0 if inside else 0.0016 * crease
                outward = Vector((x, 0.0, z)).normalized()
                ring.append(shape.add_point(Vector((x, height, z)) + outward * wrinkle, 1.0 + 0.10 * crease, inside))
            rings.append(ring)
        shape.join_rings(rings)
        for ring, (_, height, inside) in ((rings[0], stations[0]), (rings[-1], stations[-1])):
            shape.close_ring(ring, (0.0, height, 0.0))
            shape.weights[-1] = inside
        return shape

    def _strip(self, path, outwards, across, half_width, lift):
        shape = Shape()
        profile = ((-1.0, -0.004), (-1.0, 0.55), (-0.86, 1.0), (-0.60, 0.80), (0.0, 1.0), (0.60, 0.80), (0.86, 1.0),
                   (1.0, 0.55), (1.0, -0.004))
        across = Vector(across)
        rows = []
        for index, (point, outward) in enumerate(zip(path, outwards)):
            row = []
            for side, height in profile:
                sheen = bell(side, 0.45)
                row.append(shape.add_point(Vector(point) + across * side * half_width
                                           + Vector(outward) * (lift * height if height > 0.0 else height),
                                           0.86 if abs(abs(side) - 0.60) < 0.05 else 1.0, 0.55 * sheen))
            rows.append(row)
        for row, following in zip(rows, rows[1:]):
            for column in range(len(profile) - 1):
                shape.faces.append((row[column], row[column + 1], following[column + 1], following[column]))
        return shape

    def _build_box(self):
        half, wall, floor, top = self.half_size, self.wall_thickness, self.floor_y, self.box_top_y
        stations = [(half * 0.5, floor, 0.0), (half - 0.010, floor, 0.0), (half - 0.003, floor + 0.003, 0.0),
                    (half, floor + 0.010, 0.0)]
        stations += [(half, floor + (top - floor) * step / 7, 0.0) for step in range(1, 7)]
        stations += [(half, top - 0.004, 0.0), (half - 0.003, top, 0.0), (half - 0.005, top, 1.0), (half - wall, top - 0.003, 1.0)]
        stations += [(half - wall, top + (floor + wall - top) * step / 6, 1.0) for step in range(1, 6)]
        stations += [(half - wall, floor + wall + 0.004, 1.0), (half - wall - 0.004, floor + wall, 1.0),
                     (half * 0.6, floor + wall, 1.0), (half * 0.25, floor + wall, 1.0)]
        self.scene.add("box", "shell", self._shell(stations), "paper", "inside", sharp_angle=50)

        strips = []
        for side in range(4):
            turn = side * math.pi / 2.0
            outward = Vector((math.sin(turn), 0.0, math.cos(turn)))
            path = [outward * (half + 0.0012) + Vector((0.0, floor + (top - floor) * step / 8, 0.0)) for step in range(9)]
            strips.append(self._strip(path, [outward] * 9, (math.cos(turn), 0.0, -math.sin(turn)), self.ribbon_half_width, 0.005))
        self.scene.add("box_ribbon", "ribbon", merged(strips), "ribbon", "ribbon_light", sharp_angle=50)

    def _build_lid(self):
        half, tall, wall = self.lid_half_size, self.lid_half_height, 0.010
        stations = [(0.03, tall - wall, 1.0), (half * 0.6, tall - wall, 1.0), (half - wall - 0.003, tall - wall, 1.0),
                    (half - wall, tall - wall - 0.004, 1.0), (half - wall, 0.0, 1.0), (half - wall, -tall + 0.003, 1.0),
                    (half - 0.005, -tall, 1.0), (half - 0.003, -tall, 0.0), (half, -tall + 0.004, 0.0), (half, -0.015, 0.0),
                    (half, 0.015, 0.0), (half, tall - 0.007, 0.0), (half - 0.002, tall - 0.002, 0.0), (half - 0.007, tall, 0.0)]
        stations += [(half * share, tall, 0.0) for share in (0.84, 0.68, 0.52, 0.36, 0.20, 0.08)]
        self.scene.add("lid", "shell", self._shell(stations), "paper", "inside", sharp_angle=50)

        strips = []
        for axis, rise in ((Vector((1.0, 0.0, 0.0)), 0.0012), (Vector((0.0, 0.0, 1.0)), 0.0030)):
            path, outwards = [], []
            up = Vector((0.0, 1.0, 0.0))
            for step in range(4):
                path.append(-axis * (half + rise) + up * (-tall + (2.0 * tall - 0.006) * step / 3))
                outwards.append(-axis)
            path.append(-axis * (half - 0.002 + rise) + up * (tall - 0.001 + rise))
            outwards.append((up - axis).normalized())
            for step in range(13):
                path.append(axis * (half - 0.008) * (step / 6 - 1.0) + up * (tall + rise))
                outwards.append(up)
            path.append(axis * (half - 0.002 + rise) + up * (tall - 0.001 + rise))
            outwards.append((up + axis).normalized())
            for step in range(4):
                path.append(axis * (half + rise) + up * (tall - 0.006 - (2.0 * tall - 0.006) * step / 3))
                outwards.append(axis)
            strips.append(self._strip(path, outwards, (axis.z, 0.0, axis.x), self.ribbon_half_width, 0.005))
        self.scene.add("lid_ribbon", "ribbon", merged(strips), "ribbon", "ribbon_light", sharp_angle=50)

    def _bow_loop(self, turn, reach, height, half_width):
        direction = Vector((math.cos(turn), 0.0, -math.sin(turn)))
        base = Vector((0.0, self.lid_half_height + 0.014, 0.0))
        steps = 20
        path, radii = [], []
        for step in range(steps + 1):
            around = math.pi * 2.0 * step / steps
            out = reach * (0.5 - 0.5 * math.cos(around))
            lift = height * (0.55 * (0.5 - 0.5 * math.cos(around)) - 0.50 * math.sin(around) * (0.5 - 0.5 * math.cos(around)) ** 0.5)
            path.append(base + direction * out + Vector((0.0, lift, 0.0)))
            radii.append(half_width * (0.34 + 0.66 * math.sin(math.pi * step / steps) ** 0.8))
        middle = base + direction * reach * 0.6 + Vector((0.0, height * 0.33, 0.0))
        loop = tube(path, radii, 10, 0.07, facing=lambda point: point - middle + Vector((0.0, 1e-5, 0.0)),
                    shade=lambda along, around: 1.0 - 0.16 * abs(math.cos(around)) ** 8)
        loop.weights = [0.55 * bell(index % 10 - 2.5, 1.4) for index in range(len(loop.points))]
        return loop

    def _build_bow(self):
        loops = [self._bow_loop(math.radians(turn), 0.158, 0.098, 0.036) for turn in (35.0, 145.0, 215.0, 325.0)]
        loops += [self._bow_loop(math.radians(turn), 0.108, 0.150, 0.030) for turn in (90.0, 270.0)]
        tails = []
        for turn, length in ((8.0, 0.185), (188.0, 0.190)):
            direction = Vector((math.cos(math.radians(turn)), 0.0, -math.sin(math.radians(turn))))
            path = [direction * length * step / 9 + Vector((0.0, self.lid_half_height + 0.016
                                                            + 0.013 * math.sin(step * 1.15) ** 2, 0.0)) for step in range(10)]
            tail = tube(path, [0.014 + 0.013 * step / 9 for step in range(10)], 8, 0.08, facing=lambda point: (0.0, 1.0, 0.0))
            tail.weights = [0.35 * bell(index % 8 - 2.0, 1.2) for index in range(len(tail.points))]
            tails.append(tail)
        knot = ellipsoid((0.0, self.lid_half_height + 0.030, 0.0), (0.028, 0.025, 0.032), 16, 10,
                         lambda direction: (1.0 + 0.06 * math.cos(math.atan2(direction.y, direction.x) * 6.0),
                                            0.94 + 0.10 * math.cos(math.atan2(direction.y, direction.x) * 6.0)))
        self.scene.add("bow", "bow", merged(loops + tails + [knot]), "ribbon", "ribbon_light")

    def build(self):
        self._build_box()
        self._build_lid()
        self._build_bow()
        baker = OcclusionBaker(0.16, 0.62, {})
        for shell, wrappings in (("box", ("box_ribbon",)), ("lid", ("lid_ribbon", "bow"))):
            baker.bake(self.scene.pieces[shell])
            baker.bake([piece for part in wrappings for piece in self.scene.pieces[part]], self.scene.pieces[shell])
        self.scene.report()


bpy.ops.wm.read_factory_settings(use_empty=True)
PresentBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WINTER_FOLDER, "models", "present.blend"), compress=True)
