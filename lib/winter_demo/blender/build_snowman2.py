import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

WINTER_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(WINTER_FOLDER, "..", "..")))

from lib.modelling.piece_scene import PieceScene
from lib.modelling.shapes import OcclusionBaker, bell, ellipsoid, loft, merged, tube


class SnowmanBuilder:
    def __init__(self):
        self.random_generator = random.Random(10)
        self.ball_variants = 4
        self.coal_variants = 3
        self.arm_variants = 3
        self.scene = PieceScene({"snow": (0.97, 0.98, 1.0), "snow_shadow": (0.70, 0.80, 0.95), "coal": (0.07, 0.07, 0.09),
                                 "carrot": (0.95, 0.50, 0.12), "carrot_tip": (0.80, 0.34, 0.07), "bark": (0.34, 0.22, 0.11),
                                 "bark_light": (0.55, 0.42, 0.28), "hat": (0.11, 0.11, 0.14), "band": (0.75, 0.12, 0.14)})

    def _fit_poles(self, shape, segments):
        for pole, ring in ((-2, shape.points[:segments]), (-1, shape.points[-2 - segments:-2])):
            shape.points[pole] = shape.points[pole].normalized() * (sum(point.length for point in ring) / segments)

    def _build_ball(self, variant):
        offset = Vector((variant * 7.3, variant * 3.1, variant * 5.7))
        presses = [Vector([self.random_generator.gauss(0.0, 1.0) for _ in range(3)]).normalized() for _ in range(16)]
        dents = []

        def packed(direction):
            lump = 0.050 * noise.noise(direction * 1.7 + offset) + 0.030 * noise.noise(direction * 4.2 + offset)
            press = sum(bell((direction - spot).length, 0.24) for spot in presses)
            grain = noise.noise(direction * 9.0 + offset)
            dents.append(max(0.0, min(1.0, 0.45 * press - 5.0 * lump - 0.25 * grain)))
            return 1.0 + lump - 0.028 * press + 0.008 * grain, 1.0 + 0.05 * grain
        segments = 34
        ball = ellipsoid((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), segments, 20, packed)
        ball.weights = [0.62 * dent for dent in dents] + [0.0, 0.0]
        self._fit_poles(ball, segments)
        self.scene.add("ball_%d" % variant, "snow", ball, "snow", "snow_shadow")

    def _build_coal(self, variant):
        offset = Vector((variant * 4.1, 2.0, variant * 9.7))

        def chipped(direction):
            chip = noise.cell(direction * 1.6 + offset)
            return 0.92 + 0.26 * noise.noise(direction * 1.9 + offset) + 0.10 * chip, 0.9 + 0.9 * chip
        self.scene.add("coal_%d" % variant, "lump", ellipsoid((0.0, 0.0, 0.0), (1.0, 0.88, 0.72), 9, 6, chipped),
                       "coal", sharp_angle=24)

    def _build_nose(self):
        steps = 22
        path, radii, shades = [], [], []
        for step in range(steps):
            progress = step / (steps - 1)
            path.append((0.05 * math.sin(progress * 3.4), 0.03 * math.sin(progress * 5.0) - 0.10 * progress ** 2,
                         -0.14 + 1.10 * progress))
            wrinkle = noise.noise(Vector((progress * 14.0, 3.0, 0.0)))
            radii.append(0.150 * (1.0 - progress) ** 0.72 * (1.0 + 0.10 * wrinkle) + 0.008)
            shades.append(1.0 - 0.34 * max(0.0, -wrinkle) - (0.22 if step % 4 == 1 else 0.0))
        carrot = tube(path, radii, 9, shade=lambda along, around: shades[round(along * steps)])
        carrot.weights = [min(1.0, max(0.0, point.z)) ** 2 * 0.8 for point in carrot.points]
        self.scene.add("nose", "carrot", carrot, "carrot", "carrot_tip")

    def _twig(self, start, direction, length, girth, bend, steps):
        path, point = [], Vector(start)
        direction = Vector(direction).normalized()
        for step in range(steps + 1):
            path.append(point.copy())
            wander = Vector([self.random_generator.uniform(-1.0, 1.0) for _ in range(3)]) * bend
            direction = (direction + wander).normalized()
            point = point + direction * (length / steps)
        radii = [girth * (1.0 - 0.62 * step / steps) * self.random_generator.uniform(0.88, 1.14) for step in range(steps + 1)]
        phase = self.random_generator.uniform(0.0, 9.0)
        twig = tube(path, radii, 6, facing=lambda place: (0.0, 0.0, 1.0),
                    shade=lambda along, around: 0.92 + 0.30 * noise.noise(Vector((along * 9.0, around * 1.6, phase))))
        twig.weights = [max(0.0, min(1.0, 0.25 + noise.noise(Vector((index * 0.37, phase, 0.0))))) for index in range(len(twig.points))]
        return twig, path, radii

    def _build_arm(self, variant):
        limb, path, radii = self._twig((-0.12, 0.0, 0.0), (1.0, 0.0, 0.0), 1.50, 0.062, 0.13, 8)
        twigs = [limb]
        hand = path[-1]
        heading = (path[-1] - path[-2]).normalized()
        for spread, length in ((-0.75, 0.30), (-0.12, 0.40), (0.62, 0.34)):
            turned = Matrix.Rotation(spread + self.random_generator.uniform(-0.12, 0.12), 3, "Z") @ heading
            turned.z += self.random_generator.uniform(-0.25, 0.35)
            twigs.append(self._twig(hand - heading * 0.03, turned, length, radii[-1] * 0.92, 0.12, 4)[0])
        fork = 5
        side = 1.0 if variant % 2 else -1.0
        turned = Matrix.Rotation(side * 0.85, 3, "Z") @ (path[fork] - path[fork - 1]).normalized()
        twigs.append(self._twig(path[fork], turned, 0.36, radii[fork] * 0.62, 0.14, 4)[0])
        self.scene.add("arm_%d" % variant, "twig", merged(twigs), "bark", "bark_light")

    def _build_hat(self):
        lean = 0.10

        def felt(around, height, progress):
            worn = noise.noise(Vector((math.sin(around) * 1.6, height * 2.2, math.cos(around) * 1.6)))
            dent = bell(math.atan2(math.sin(around - 0.7), math.cos(around - 0.7)), 0.42) * bell(height - 0.80, 0.20)
            return 0.030 * worn - 0.085 * dent, 1.0 + 0.45 * worn - 0.25 * dent
        crown = loft([(-0.02, 0.60, 0.60, 0.0), (0.03, 0.60, 0.60, 0.0), (0.35, 0.575, 0.575, 0.0), (0.70, 0.59, 0.59, 0.0),
                      (0.98, 0.635, 0.635, 0.0), (1.055, 0.645, 0.645, 0.0), (1.085, 0.61, 0.61, 0.0), (1.075, 0.50, 0.50, 0.0),
                      (1.040, 0.25, 0.25, 0.0)], 22, 14, felt)
        for point in crown.points:
            point.x += lean * max(0.0, point.y) ** 2 * 0.6

        def curled(around, radius):
            return 0.075 * max(0.0, (radius - 0.60) / 0.36) ** 2 * (1.0 + 0.9 * math.cos(2.0 * around)) + 0.012 * math.sin(3.0 * around + 1.0)
        brim = loft([(0.0, 0.55, 0.55, 0.0), (0.0, 0.70, 0.70, 0.0), (0.0, 0.85, 0.85, 0.0), (0.004, 0.955, 0.955, 0.0),
                     (0.026, 0.975, 0.975, 0.0), (0.048, 0.955, 0.955, 0.0), (0.050, 0.85, 0.85, 0.0),
                     (0.050, 0.70, 0.70, 0.0), (0.052, 0.55, 0.55, 0.0)], 26, 8,
                    lambda around, height, progress: (0.012 * math.sin(around * 5.0), 1.0 + 0.6 * bell(progress - 0.5, 0.10)))
        for point in brim.points:
            point.y += curled(math.atan2(point.x, point.z), math.hypot(point.x, point.z))
        self.scene.add("hat", "felt", merged([crown, brim]), "hat", sharp_angle=55)

        band = loft([(0.05, 0.570, 0.570, 0.0), (0.06, 0.630, 0.630, 0.0), (0.15, 0.628, 0.628, 0.0), (0.24, 0.618, 0.618, 0.0),
                     (0.25, 0.560, 0.560, 0.0)], 22, 4,
                    lambda around, height, progress: (0.006 * math.sin(around * 7.0 + height * 20.0),
                                                      0.90 + 0.14 * math.sin(around * 7.0 + height * 20.0)))
        for point in band.points:
            point.x += lean * point.y ** 2 * 0.6
        self.scene.add("hat", "band", band, "band", sharp_angle=60)

    def build(self):
        for variant in range(self.ball_variants):
            self._build_ball(variant)
        for variant in range(self.coal_variants):
            self._build_coal(variant)
        self._build_nose()
        for variant in range(self.arm_variants):
            self._build_arm(variant)
        self._build_hat()
        OcclusionBaker(0.5, 0.6, {}).bake(self.scene.pieces["hat"])
        self.scene.report()


bpy.ops.wm.read_factory_settings(use_empty=True)
SnowmanBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WINTER_FOLDER, "models", "snowman2.blend"), compress=True)
