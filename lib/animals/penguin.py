import math
import os

import numpy
from OpenGL.GL import *

from lib.animals.shark import hermite_profile
from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh, merge_pieces

SIDE_SIGNS = {"left": 1.0, "right": -1.0}


class PenguinPose:
    def __init__(self):
        self.lean = 0.0
        self.waddle = 0.0
        self.head_turn = 0.0
        self.head_nod = 0.0
        self.beak_open = 0.0
        self.flipper_raise = {"left": 0.0, "right": 0.0}
        self.foot_lift = {"left": 0.0, "right": 0.0}

    def blend(self, other, amount):
        blended = PenguinPose()
        for name in ("lean", "waddle", "head_turn", "head_nod", "beak_open"):
            setattr(blended, name, getattr(self, name) + (getattr(other, name) - getattr(self, name)) * amount)
        for side in SIDE_SIGNS:
            blended.flipper_raise[side] = (self.flipper_raise[side]
                                           + (other.flipper_raise[side] - self.flipper_raise[side]) * amount)
            blended.foot_lift[side] = self.foot_lift[side] + (other.foot_lift[side] - self.foot_lift[side]) * amount
        return blended


def smooth_normals(positions, indices):
    corners = positions[indices].reshape(-1, 3, 3)
    face_normals = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals = numpy.zeros_like(positions)
    numpy.add.at(normals, indices, numpy.repeat(face_normals, 3, axis=0))
    return normals / numpy.maximum(numpy.linalg.norm(normals, axis=1, keepdims=True), 1e-12)


class Penguin:
    def __init__(self, x, y, z, height=0.7, beak_size=1.0, obesity=1.0, facing=0.0, santa_hat=False):
        self.x = x
        self.y = y
        self.z = z
        self.height = height
        self.beak_size = beak_size
        self.obesity = obesity
        self.facing = facing
        self.santa_hat = santa_hat
        self.time = 0.0
        self.pose = PenguinPose()

        self.back_color = (0.07, 0.08, 0.11)
        self.belly_color = (0.96, 0.96, 0.94)
        self.chest_color = (1.0, 0.88, 0.45)
        self.ear_color = (1.0, 0.70, 0.14)
        self.beak_color = (0.14, 0.14, 0.16)
        self.beak_stripe_color = (0.98, 0.52, 0.18)
        self.foot_color = (0.30, 0.28, 0.30)
        self.eye_color = (0.04, 0.04, 0.05)
        self.eye_ring_color = (0.92, 0.92, 0.95)
        self.spark_color = (1.0, 1.0, 1.0)
        self.hat_color = (0.80, 0.06, 0.08)
        self.hat_trim_color = (0.96, 0.96, 0.98)

        self.body_bottom = 0.035 * height
        self.body_knots = (0.0, 0.04, 0.14, 0.32, 0.52, 0.72, 0.86, 0.95, 1.0)
        self.body_radii = (0.0, 0.58, 0.87, 1.0, 0.96, 0.78, 0.56, 0.42, 0.38)
        self.body_half_width = 0.23 * height
        self.model_belly_bulge = 0.12
        self.belly_bulge = self.model_belly_bulge * obesity

        self.head_radii = (0.105 * height, 0.112 * height, 0.122 * height)
        self.head_center_y = height - self.head_radii[1]
        self.head_forward = 0.025 * height
        self.neck_y = self.head_center_y - self.head_radii[1] * 0.35
        self.body_height = self.neck_y - self.body_bottom

        self.model_beak_length = 0.13
        self.model_beak_base = numpy.array((0.0, -0.14 * 0.112, 0.86 * 0.122), dtype=numpy.float32)
        self.beak_droop = 0.18
        self.widest_beak_angle = 26.0

        self.shoulder_height_fraction = 0.72
        self.flipper_rest_spread = 10.0

        self.foot_spacing = 0.075 * height * obesity ** 0.5
        self.foot_forward = 0.07 * height
        self.foot_rest_height = 0.0132 * height
        self.highest_foot_lift = 0.08 * height

        self.model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "penguin.npz")
        self.part_lists = None

    def update(self, dt):
        self.time += dt

    def _width_growth(self, along):
        return self.obesity ** (1.0 - along)

    def body_half_width_at(self, along):
        radius = hermite_profile(self.body_knots, self.body_radii, numpy.array([along]))[0]
        return radius * self.body_half_width * self._width_growth(along)

    def shoulder_position(self, side):
        along = self.shoulder_height_fraction
        return (SIDE_SIGNS[side] * self.body_half_width_at(along) * 0.9,
                self.body_bottom + along * self.body_height, 0.0)

    def _stretch_body(self, positions, indices):
        x, y, z = positions.T
        along = numpy.clip((y * self.height - self.body_bottom) / self.body_height, 0.0, 1.0)
        growth = self._width_growth(along)
        frontness = numpy.clip(z / numpy.maximum(numpy.hypot(x, z), 1e-6), 0.0, 1.0) * numpy.sin(math.pi * along)
        bulge = (1.0 + self.belly_bulge * frontness) / (1.0 + self.model_belly_bulge * frontness)
        stretched = numpy.column_stack((x * growth, y, z * growth * bulge)).astype(numpy.float32)
        return stretched, smooth_normals(stretched, indices)

    def _stretch_beak(self, positions, indices):
        x, y, z = (positions - self.model_beak_base).T
        along = z / self.model_beak_length
        droop = self.beak_droop * self.model_beak_length * along * along
        thickness = self.beak_size ** 0.5
        stretched = numpy.column_stack((x * thickness, (y + droop) * thickness - droop * self.beak_size,
                                        z * self.beak_size)).astype(numpy.float32) + self.model_beak_base
        return stretched, smooth_normals(stretched, indices)

    def _slot_color(self, slot):
        return numpy.array(getattr(self, slot + "_color"), dtype=numpy.float32)

    def _fitted_piece(self, model, index):
        positions, normals, shades, weights, second_weights = numpy.split(model["vertices_%d" % index], (3, 6, 7, 8), axis=1)
        indices = model["indices_%d" % index]
        stretch = str(model["stretches"][index])
        if stretch == "body":
            positions, normals = self._stretch_body(positions, indices)
        elif stretch == "beak":
            positions, normals = self._stretch_beak(positions, indices)
        colors = self._slot_color(model["slots"][index])
        for slots, amount in (("mix_slots", weights), ("second_mix_slots", second_weights)):
            colors = colors + (self._slot_color(model[slots][index]) - colors) * amount
        return positions * self.height, normals, numpy.clip(colors * shades, 0.0, 1.0), indices

    def _mirrored(self, mesh):
        positions, normals, colors, indices = mesh
        flip = numpy.array((-1.0, 1.0, 1.0), dtype=numpy.float32)
        return positions * flip, normals * flip, colors, numpy.ascontiguousarray(indices.reshape(-1, 3)[:, ::-1]).reshape(-1)

    def _build_parts(self):
        pieces_by_part = {}
        with numpy.load(self.model_path) as model:
            for index, part_name in enumerate(model["parts"]):
                if part_name == "santa_hat" and not self.santa_hat:
                    continue
                pieces_by_part.setdefault(str(part_name), []).append(self._fitted_piece(model, index))
        meshes = {part_name: merge_pieces(pieces) for part_name, pieces in pieces_by_part.items()}
        meshes["left_flipper"] = meshes.pop("flipper")
        meshes["right_flipper"] = self._mirrored(meshes["left_flipper"])
        self.part_lists = {part_name: compile_mesh(*mesh) for part_name, mesh in meshes.items()}

    def _draw_feet(self):
        for side, side_sign in SIDE_SIGNS.items():
            glPushMatrix()
            glTranslatef(side_sign * self.foot_spacing, self.foot_rest_height
                         + self.pose.foot_lift[side] * self.highest_foot_lift, self.foot_forward)
            draw_mesh(self.part_lists["foot"])
            glPopMatrix()

    def _draw_flippers(self):
        for side, side_sign in SIDE_SIGNS.items():
            glPushMatrix()
            glTranslatef(*self.shoulder_position(side))
            glRotatef(side_sign * (self.flipper_rest_spread + self.pose.flipper_raise[side]), 0.0, 0.0, 1.0)
            draw_mesh(self.part_lists[side + "_flipper"])
            glPopMatrix()

    def _draw_head_part(self):
        glPushMatrix()
        glTranslatef(0.0, self.head_center_y, self.head_forward)
        glRotatef(self.pose.head_turn, 0.0, 1.0, 0.0)
        glRotatef(self.pose.head_nod, 1.0, 0.0, 0.0)
        draw_mesh(self.part_lists["head"])
        if self.santa_hat:
            draw_mesh(self.part_lists["santa_hat"])
        hinge = [float(place) * self.height for place in self.model_beak_base]
        glTranslatef(*hinge)
        glRotatef(self.pose.beak_open * self.widest_beak_angle, 1.0, 0.0, 0.0)
        glTranslatef(*(-place for place in hinge))
        draw_mesh(self.part_lists["jaw"])
        glPopMatrix()

    def draw(self):
        if self.part_lists is None:
            self._build_parts()
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(self.facing, 0.0, 1.0, 0.0)
        self._draw_feet()
        glRotatef(self.pose.waddle, 0.0, 0.0, 1.0)
        glRotatef(self.pose.lean, 1.0, 0.0, 0.0)
        draw_mesh(self.part_lists["body"])
        self._draw_flippers()
        self._draw_head_part()
        glPopMatrix()
