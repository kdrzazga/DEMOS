import math
import os
import random

import numpy

from lib.modelling.mesh_list import compile_mesh, merge_pieces
from lib.modelling.piece_model import PieceModel
from lib.people.joint_transform import chain, rotation_x, rotation_y, rotation_z
from lib.winter_demo.snowman import Snowman


class Snowman2Models:
    def __init__(self):
        self.model = PieceModel(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "snowman2.npz"))
        self.ball_variants = 4
        self.coal_variants = 3
        self.arm_variants = 3


class Snowman2(Snowman):
    def __init__(self, x, z, ground_height, models, scale=1.0, facing=0.0, ball_count=3, with_hat=True, with_nose=True,
                 seed=0, band_color=None):
        super().__init__(x, z, ground_height, scale, facing, ball_count, with_hat, with_nose)
        self.models = models
        self.snow_color = (0.70, 0.74, 0.80)
        self.random_generator = random.Random(seed)
        self.band_color = self.random_generator.choice(((0.78, 0.12, 0.14), (0.12, 0.45, 0.24), (0.16, 0.30, 0.68),
                                                        (0.55, 0.20, 0.58), (0.92, 0.68, 0.16)))
        if band_color is not None:
            self.band_color = band_color
        self.colors = {"snow": self.snow_color, "snow_shadow": (0.46, 0.57, 0.74), "coal": (0.07, 0.07, 0.09),
                       "carrot": self.nose_color, "carrot_tip": (0.80, 0.34, 0.07), "bark": (0.34, 0.22, 0.11),
                       "bark_light": (0.55, 0.42, 0.28), "hat": (0.11, 0.11, 0.14), "band": self.band_color}
        self.seam_reach = 0.10
        self.seam_darkness = 0.34

    def _part(self, part_name, size, place, turn=None, mirrored=False):
        positions, normals, colors, indices = self.models.model.part(part_name, self.colors)
        if mirrored:
            flip = numpy.array((-1.0, 1.0, 1.0), dtype=numpy.float32)
            positions, normals, indices = positions * flip, normals * flip, indices[::-1]
        if turn is not None:
            rotation = numpy.array(turn, dtype=numpy.float32)[:3, :3]
            positions, normals = positions @ rotation.T, normals @ rotation.T
        return positions * size + numpy.array(place, dtype=numpy.float32), normals, colors, indices

    def _ball_parts(self, balls):
        variants = self.random_generator.sample(range(self.models.ball_variants), len(balls))
        parts = []
        for index, (center_y, radius) in enumerate(balls):
            turn = rotation_y(self.random_generator.uniform(0.0, 360.0))
            positions, normals, colors, indices = self._part("ball_%d" % variants[index], radius, (0.0, center_y, 0.0), turn)
            for neighbour_y, neighbour_radius in balls[max(0, index - 1):index] + balls[index + 1:index + 2]:
                gap = numpy.linalg.norm(positions - numpy.array((0.0, neighbour_y, 0.0)), axis=1) - neighbour_radius
                seam = numpy.exp(-numpy.maximum(gap, 0.0) / (self.seam_reach * neighbour_radius))
                colors = colors * (1.0 - self.seam_darkness * seam)[:, None]
            parts.append((positions, normals, colors, indices))
        return parts

    def _surface_point(self, ball_part, center_y, direction):
        direction = numpy.array(direction) / numpy.linalg.norm(direction)
        offsets = ball_part[0] - numpy.array((0.0, center_y, 0.0))
        lengths = numpy.linalg.norm(offsets, axis=1)
        nearest = numpy.argsort(-(offsets @ direction) / lengths)[:4]
        return direction * lengths[nearest].mean() + numpy.array((0.0, center_y, 0.0))

    def _coal_part(self, ball_part, center_y, direction, size):
        turn = chain(rotation_y(math.degrees(math.atan2(direction[0], direction[2]))),
                     rotation_z(self.random_generator.uniform(0.0, 360.0)))
        coal = "coal_%d" % self.random_generator.randrange(self.models.coal_variants)
        return self._part(coal, size * self.random_generator.uniform(0.88, 1.15),
                          self._surface_point(ball_part, center_y, direction), turn)

    def _is_buried(self, point, ball_part, center_y, margin):
        offset = point - numpy.array((0.0, center_y, 0.0))
        surface = self._surface_point(ball_part, center_y, offset) - numpy.array((0.0, center_y, 0.0))
        return numpy.linalg.norm(offset) < numpy.linalg.norm(surface) + margin

    def _mouth_parts(self, ball_parts, balls):
        smile_coals = 7
        smile_level, smile_curve = (-0.44, 0.20) if self.ball_count >= 3 else (-0.25, 0.13)
        coal_size = self.head_radius * 0.062
        head_y, body_y = balls[-1][0], balls[-2][0]
        directions = []
        for index in range(smile_coals):
            across = index / (smile_coals - 1) * 2.0 - 1.0
            directions.append((across * 0.46, smile_level + smile_curve * across * across, 0.86))
        if any(self._is_buried(self._surface_point(ball_parts[-1], head_y, direction), ball_parts[-2], body_y, coal_size)
               for direction in directions):
            return []
        return [self._coal_part(ball_parts[-1], head_y, direction, coal_size) for direction in directions]

    def _face_parts(self, ball_parts, balls):
        head_part, head_y = ball_parts[-1], balls[-1][0]
        parts = [self._coal_part(head_part, head_y, (sign * 0.35, 0.24, 0.90), self.head_radius * 0.115)
                 for sign in (-1.0, 1.0)]
        parts += self._mouth_parts(ball_parts, balls)
        if self.with_nose:
            place = self._surface_point(head_part, head_y, (0.0, 0.02, 1.0))
            turn = chain(rotation_y(self.random_generator.uniform(-7.0, 7.0)),
                         rotation_z(self.random_generator.uniform(0.0, 360.0)))
            parts.append(self._part("nose", self.head_radius, place, turn))
        return parts

    def _button_parts(self, body_part, body_y, body_radius):
        return [self._coal_part(body_part, body_y, (0.0, height, math.sqrt(1.0 - height * height)), body_radius * 0.085)
                for height in (0.45, 0.10, -0.26)]

    def _arm_parts(self, body_y, body_radius):
        variants = self.random_generator.sample(range(self.models.arm_variants), 2)
        parts = []
        for sign, variant in zip((-1.0, 1.0), variants):
            turn = chain(rotation_y(self.random_generator.uniform(-14.0, 14.0)),
                         rotation_z(sign * self.random_generator.uniform(18.0, 38.0)))
            parts.append(self._part("arm_%d" % variant, body_radius, (sign * body_radius * 0.80, body_y + body_radius * 0.24, 0.0),
                                    turn, mirrored=sign < 0.0))
        return parts

    def _hat_part(self, head_y):
        turn = chain(rotation_z(self.random_generator.uniform(-9.0, 9.0)), rotation_x(self.random_generator.uniform(-7.0, 3.0)),
                     rotation_y(self.random_generator.uniform(0.0, 360.0)))
        return self._part("hat", self.head_radius, (0.0, head_y + self.head_radius * 0.80, 0.0), turn)

    def _compile(self):
        balls = self._balls()
        body_y, body_radius = balls[-2]
        head_y, _ = balls[-1]
        ball_parts = self._ball_parts(balls)
        parts = (ball_parts + self._face_parts(ball_parts, balls)
                 + self._button_parts(ball_parts[-2], body_y, body_radius) + self._arm_parts(body_y, body_radius))
        if self.with_hat:
            parts.append(self._hat_part(head_y))
        return compile_mesh(*merge_pieces(parts))
