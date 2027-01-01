import math
import os
import random

import numpy
from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh, compile_textured_mesh, create_repeating_texture, merge_pieces
from lib.people.bending_coat import BendingCoat
from lib.people.child_pose import SIDE_SIGNS, standing_pose
from lib.people.joint_transform import (chain, gl_matrix, rotation_x, rotation_y, rotation_z, scaling,
                                        transform_point, translation)


class Child:
    def __init__(self, x, y, z, coat_color, trouser_color, cap_color, mitten_color,
                 size=1.0, build=1.0, facing=0.0, seed=0, coat_style="quilted", cloth=None,
                 hair_color=None, freckles=False, egg_head=0.0,
                 model_name="child"):
        self.x = x
        self.y = y
        self.z = z
        self.size = size
        self.build = build
        self.facing = facing
        self.random_generator = random.Random(seed)
        self.time = 0.0
        self.pose = standing_pose()

        self.coat_color = coat_color
        self.coat_style = coat_style
        self.cloth = cloth
        self.trouser_color = trouser_color
        self.cap_color = cap_color
        self.mitten_color = mitten_color
        self.scarf_color = tuple(channel * 0.8 for channel in cap_color)
        self.button_color = tuple(channel * 0.45 for channel in coat_color)
        self.boot_color = (0.20, 0.14, 0.11)
        self.pompom_color = (0.94, 0.94, 0.96)
        self.skin_color = self.random_generator.choice(((0.93, 0.76, 0.64), (0.86, 0.66, 0.52),
                                                        (0.66, 0.47, 0.34)))
        self.hair_color = self.random_generator.choice(((0.85, 0.66, 0.32), (0.40, 0.24, 0.12),
                                                        (0.14, 0.10, 0.08), (0.62, 0.30, 0.14)))
        if hair_color is not None:
            self.hair_color = hair_color
        self.freckle_color = (0.76, 0.50, 0.36)
        self.freckles = freckles
        self.egg_head = egg_head
        self.egg_lengthening = 0.20
        self.egg_chin_narrowing = 0.30
        self.egg_crown_narrowing = 0.05
        self.egg_widest_height = 0.21
        self.blush_color = (0.92, 0.55, 0.50)
        self.eye_color = (0.05, 0.05, 0.06)
        self.spark_color = (0.95, 0.95, 0.97)
        self.mouth_color = (0.55, 0.18, 0.18)
        self.trim_color = (0.07, 0.10, 0.22)
        self.cord_color = (0.08, 0.09, 0.16)

        limb_girth = build ** 0.6
        self.torso_width = 0.17 * build
        self.torso_depth = 0.13 * build ** 1.2
        self.torso_half_height = 0.21
        self.torso_center_y = 0.17
        self.shoulder_y = 0.31
        self.neck_y = 0.37
        self.head_radius = 0.155
        self.arm_radius = 0.045 * limb_girth
        self.shoulder_x = self.torso_width * 0.85 + self.arm_radius * 0.6
        self.upper_arm_length = 0.19
        self.forearm_length = 0.16
        self.mitten_radius = 0.05
        self.hip_x = 0.075 * build
        self.leg_radius = 0.06 * limb_girth
        self.thigh_length = 0.25
        self.shin_length = 0.24
        self.ankle_height = 0.06

        self.model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", model_name + ".npz")
        self.model_torso_width = 0.17
        self.model_torso_depth = 0.13
        self.head_plumpness = build ** 0.12
        self.stretches = {"torso": (self.torso_width / self.model_torso_width, 1.0,
                                    self.torso_depth / self.model_torso_depth),
                          "head": (self.head_plumpness, 1.0, self.head_plumpness),
                          "limb": (limb_girth, 1.0, limb_girth),
                          "none": (1.0, 1.0, 1.0)}
        self.coat = BendingCoat()
        self.part_lists = self._compile_parts()

    def update(self, dt):
        self.time += dt

    def _slot_color(self, slot):
        return numpy.array(getattr(self, slot + "_color"), dtype=numpy.float32)

    def _compile_parts(self):
        plain_pieces, cloth_pieces = {}, {}
        worn_styles = {"any", self.coat_style} | ({"freckles"} if self.freckles else set())
        with numpy.load(self.model_path) as model:
            for index in range(len(model["parts"])):
                if str(model["styles"][index]) not in worn_styles:
                    continue
                is_cloth = self.cloth is not None and str(model["slots"][index]) == "coat"
                pieces_by_part = cloth_pieces if is_cloth else plain_pieces
                pieces_by_part.setdefault(self._bone_part(model, index), []).append(self._fitted_piece(model, index))
        part_lists = {}
        for part_name, pieces in plain_pieces.items():
            positions, normals, colors, indices = merge_pieces(pieces)
            self._add_mesh(part_lists, part_name, positions, normals,
                           lambda shape, facing, colors=colors, indices=indices: compile_mesh(shape, facing, colors, indices))
        if cloth_pieces:
            texture = create_repeating_texture(self.cloth.pixels(self.coat_color))
            for part_name, pieces in cloth_pieces.items():
                self._add_cloth(part_lists, part_name, pieces, texture)
        return part_lists

    def _add_mesh(self, part_lists, part_name, positions, normals, compile_shape):
        if part_name == "torso":
            self.coat.add_layer(positions, normals, compile_shape)
        else:
            part_lists.setdefault(part_name, []).append(compile_shape(positions, normals))

    def _add_cloth(self, part_lists, part_name, pieces, texture):
        positions, normals, colors, indices = merge_pieces(pieces)
        corners = positions[indices]
        coordinates = self.cloth.coordinates(part_name, corners).astype(numpy.float32)
        shades = (colors / numpy.array(self.coat_color, dtype=numpy.float32))[indices]
        self._add_mesh(part_lists, part_name, corners, normals[indices],
                       lambda shape, facing: compile_textured_mesh(shape, facing, shades, coordinates, texture))

    def _bone_lists(self, part_name):
        if part_name == "torso":
            return self.coat.display_lists(self.pose.waist_bend)
        return self.part_lists[part_name]

    def _bone_part(self, model, index):
        part_name = str(model["parts"][index])
        is_mitten = str(model["slots"][index]) == "mitten" and str(model["stretches"][index]) == "none"
        return "hand" if part_name == "forearm" and is_mitten else part_name

    def _egg_width(self, heights):
        climb = numpy.clip(heights / self.egg_widest_height, 0.0, 1.0)
        chin_width = 1.0 - self.egg_chin_narrowing * self.egg_head
        crown_width = 1.0 - self.egg_crown_narrowing * self.egg_head
        width = chin_width + (crown_width - chin_width) * climb * climb * (3.0 - 2.0 * climb)
        widening = (crown_width - chin_width) * 6.0 * climb * (1.0 - climb) / self.egg_widest_height
        return width, widening

    def _egg_shaped(self, positions, normals):
        x, y, z = positions.T
        normal_x, normal_y, normal_z = normals.T
        width, widening = self._egg_width(y)
        length = 1.0 + self.egg_lengthening * self.egg_head
        shaped = numpy.column_stack((x * width, y * length, z * width))
        turned = numpy.column_stack((normal_x / width,
                                     (normal_y - widening / width * (x * normal_x + z * normal_z)) / length,
                                     normal_z / width))
        return shaped, turned / numpy.linalg.norm(turned, axis=1, keepdims=True)

    def _fitted_piece(self, model, index):
        vertices = model["vertices_%d" % index]
        positions, normals, shades, weights = numpy.split(vertices, (3, 6, 7), axis=1)
        stretch = numpy.array(self.stretches[str(model["stretches"][index])], dtype=numpy.float32)
        if model["rigid"][index]:
            anchor = model["anchors"][index]
            positions = positions + anchor * stretch - anchor
        else:
            positions = positions * stretch
            normals = normals / stretch
            normals = normals / numpy.linalg.norm(normals, axis=1, keepdims=True)
        if self.egg_head and str(model["parts"][index]) == "head":
            positions, normals = self._egg_shaped(positions, normals)
        main_color = self._slot_color(model["slots"][index])
        mix_color = self._slot_color(model["mix_slots"][index])
        colors = (main_color + (mix_color - main_color) * weights) * shades
        return positions, normals, colors, model["indices_%d" % index]

    def _leg_drop(self, side):
        hip_swing, knee_bend = self.pose.leg(side)
        return (self.thigh_length * math.cos(math.radians(hip_swing))
                + self.shin_length * math.cos(math.radians(knee_bend - hip_swing)))

    def _pelvis_height(self):
        return max(self._leg_drop(side) for side in SIDE_SIGNS) + self.ankle_height

    def skeleton(self):
        pose = self.pose
        pelvis = translation(0.0, self._pelvis_height(), 0.0)
        torso = chain(pelvis, rotation_y(pose.twist), rotation_x(pose.waist_bend))
        bones = {"torso": torso,
                 "head": chain(torso, translation(0.0, self.neck_y, 0.0),
                               rotation_y(pose.head_turn), rotation_x(pose.head_pitch))}
        for side, sign in SIDE_SIGNS.items():
            raise_forward, spread, elbow_bend = pose.arm(side)
            upper_arm = chain(torso, translation(sign * self.shoulder_x, self.shoulder_y, 0.0),
                              rotation_z(sign * spread), rotation_x(-raise_forward))
            bones[side + "_upper_arm"] = upper_arm
            forearm = chain(upper_arm, translation(0.0, -self.upper_arm_length, 0.0), rotation_x(-elbow_bend))
            bones[side + "_forearm"] = forearm
            wrist_bend, wrist_turn = pose.hand(side)
            bones[side + "_hand"] = chain(forearm, translation(0.0, -self.forearm_length, 0.0), rotation_x(-wrist_bend),
                                          rotation_y(sign * wrist_turn), translation(0.0, self.forearm_length, 0.0))
            hip_swing, knee_bend = pose.leg(side)
            thigh = chain(pelvis, translation(sign * self.hip_x, 0.0, 0.0), rotation_x(-hip_swing))
            bones[side + "_thigh"] = thigh
            bones[side + "_shin"] = chain(thigh, translation(0.0, -self.thigh_length, 0.0), rotation_x(knee_bend))
        return bones

    def _placement(self):
        return chain(translation(self.x, self.y, self.z), rotation_y(self.facing), scaling(self.size))

    def mitten_position(self, side):
        hand = chain(self._placement(), self.skeleton()[side + "_hand"])
        return transform_point(hand, (0.0, -self.forearm_length - self.mitten_radius * 0.7, 0.0))

    def chest_position(self):
        torso = chain(self._placement(), self.skeleton()["torso"])
        return transform_point(torso, (0.0, self.torso_center_y, 0.0))

    def draw(self):
        glPushMatrix()
        glMultMatrixf(gl_matrix(self._placement()))
        for bone_name, bone in self.skeleton().items():
            part_name = bone_name.split("_", 1)[1] if bone_name.split("_", 1)[0] in SIDE_SIGNS else bone_name
            glPushMatrix()
            glMultMatrixf(gl_matrix(bone))
            for display_list in self._bone_lists(part_name):
                draw_mesh(display_list)
            glPopMatrix()
        glPopMatrix()
