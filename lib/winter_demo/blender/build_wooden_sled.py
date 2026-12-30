import math
import os
import sys

import bpy
from mathutils import Vector, noise

WINTER_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(WINTER_FOLDER, "..", "..")))

from lib.modelling.piece_scene import PieceScene
from lib.modelling.shapes import OcclusionBaker, Shape, merged, tube


class WoodenSledBuilder:
    def __init__(self):
        self.half_length = 0.98
        self.runner_x = 0.21
        self.seat_height = 0.26
        self.scene = PieceScene({"wood": (0.45, 0.26, 0.12), "dark_wood": (0.26, 0.14, 0.06), "rope": (0.72, 0.60, 0.40)})

    def _beam(self, path, half_width, half_height):
        shape = Shape()
        path = [Vector(point) for point in path]
        rings = []
        for index, point in enumerate(path):
            along = (path[min(index + 1, len(path) - 1)] - path[max(index - 1, 0)]).normalized()
            across = Vector((0.0, 1.0, 0.0)).cross(along)
            across = across.normalized() if across.length > 1e-4 else Vector((1.0, 0.0, 0.0))
            upward = along.cross(across)
            rings.append([shape.add_point(point + across * side * half_width + upward * lift * half_height)
                          for side, lift in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        shape.join_rings(rings)
        shape.close_ends(rings)
        for index, point in enumerate(shape.points):
            shape.weights[index] = max(0.0, min(1.0, 0.35 + 0.8 * noise.noise(Vector((point.x * 14.0, point.y * 14.0, point.z * 2.0)))))
        return shape

    def _build_runners(self):
        beams = []
        for x in (-self.runner_x, self.runner_x):
            path = [(x, 0.03, -self.half_length), (x, 0.02, -0.4), (x, 0.02, 0.3), (x, 0.03, 0.72)]
            path += [(x, 0.03 + 0.19 * (1.0 - math.cos(turn)), 0.72 + 0.34 * math.sin(turn)) for turn in (0.5, 0.9, 1.3, 1.7, 2.1, 2.5)]
            beams.append(self._beam(path, 0.022, 0.028))
            for z in (-0.72, -0.05, 0.62):
                beams.append(self._beam([(x, 0.03, z), (x, self.seat_height - 0.04, z)], 0.022, 0.03))
        for z in (-0.72, -0.05, 0.62):
            beams.append(self._beam([(-self.runner_x - 0.04, self.seat_height - 0.045, z), (self.runner_x + 0.04, self.seat_height - 0.045, z)],
                                    0.028, 0.022))
        beams.append(self._beam([(-self.runner_x - 0.03, 0.36, 0.97), (self.runner_x + 0.03, 0.36, 0.97)], 0.02, 0.02))
        self.scene.add("sled", "runners", merged(beams), "dark_wood", "wood", sharp_angle=40)

    def _build_seat(self):
        slats = []
        for index in range(5):
            x = (index - 2) * 0.108
            slats.append(self._beam([(x, self.seat_height - 0.012, -self.half_length + 0.03 + step * 0.22) for step in range(9)], 0.046, 0.014))
        self.scene.add("sled", "seat", merged(slats), "wood", "dark_wood", sharp_angle=40)

    def _build_rope(self):
        path = [(self.runner_x * math.cos(turn), 0.36 - 0.10 * math.sin(turn), 0.98 + 0.24 * math.sin(turn))
                for turn in [math.pi * step / 10 for step in range(11)]]
        self.scene.add("sled", "rope", tube(path, [0.014] * 11, 5), "rope")

    def build(self):
        self._build_runners()
        self._build_seat()
        self._build_rope()
        OcclusionBaker(0.3, 0.5, {}).bake(self.scene.pieces["sled"])
        self.scene.report()


bpy.ops.wm.read_factory_settings(use_empty=True)
WoodenSledBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WINTER_FOLDER, "models", "wooden_sled.blend"), compress=True)
