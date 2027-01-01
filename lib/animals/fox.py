import math
import os

import numpy
from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh
from lib.modelling.piece_model import PieceModel
from lib.people.joint_transform import chain, gl_matrix, rotation_x, rotation_y, scaling, transform_point, translation

SIDE_SIGNS = {"left": 1.0, "right": -1.0}


class FoxPose:
    def __init__(self):
        self.crouch = 0.0
        self.head_turn = 0.0
        self.head_nod = 0.0
        self.jaw_open = 0.0
        self.ear_turn = {"left": 0.0, "right": 0.0}
        self.tail_lift = 0.0
        self.tail_swing = 0.0
        self.front_leg = {"left": (0.0, 0.0), "right": (0.0, 0.0)}
        self.hind_leg = {"left": (0.0, 0.0, 0.0), "right": (0.0, 0.0, 0.0)}


def blended_pose(first, second, share):
    def between(start, end):
        if isinstance(start, dict):
            return {side: between(start[side], end[side]) for side in start}
        if isinstance(start, tuple):
            return tuple(between(*pair) for pair in zip(start, end))
        return start + (end - start) * share
    pose = FoxPose()
    for name, value in vars(first).items():
        setattr(pose, name, between(value, getattr(second, name)))
    return pose


def sniffing_pose(time):
    pose = FoxPose()
    pose.head_nod = 58.0 + 6.0 * math.sin(math.tau * 3.2 * time)
    pose.tail_swing = 13.0 * math.sin(math.tau * 1.6 * time)
    pose.tail_lift = 10.0
    for side in SIDE_SIGNS:
        pose.front_leg[side] = (26.0, 50.0)
        pose.hind_leg[side] = (18.0, 36.0, 24.0)
    return pose


def trotting_pose(phase, reach=1.0):
    pose = FoxPose()
    for side, sign in SIDE_SIGNS.items():
        front, hind = math.sin(phase) * sign, -math.sin(phase) * sign
        front_lift, hind_lift = max(0.0, math.cos(phase) * sign), max(0.0, -math.cos(phase) * sign)
        pose.front_leg[side] = (24.0 * reach * front + 8.0 * front_lift, 48.0 * front_lift)
        pose.hind_leg[side] = (22.0 * reach * hind + 10.0 * hind_lift, 30.0 * hind_lift, 26.0 * hind_lift)
    pose.head_nod = 2.0 * math.sin(phase * 2.0)
    pose.tail_swing = 7.0 * math.sin(phase)
    pose.tail_lift = 6.0
    return pose


def galloping_pose(phase, reach=1.0):
    pose = FoxPose()
    for side, sign in SIDE_SIGNS.items():
        front_phase, hind_phase = phase + 0.35 * sign, phase + math.pi + 0.25 * sign
        front_lift, hind_lift = max(0.0, math.cos(front_phase)), max(0.0, math.cos(hind_phase))
        pose.front_leg[side] = (28.0 * reach * math.sin(front_phase) + 8.0 * front_lift, 55.0 * front_lift)
        pose.hind_leg[side] = (27.0 * reach * math.sin(hind_phase) + 10.0 * hind_lift, 34.0 * hind_lift,
                               28.0 * hind_lift)
    pose.head_nod = 5.0 * math.sin(phase)
    pose.tail_swing = 4.0 * math.sin(phase)
    pose.tail_lift = 14.0 + 7.0 * math.sin(phase)
    return pose


class Fox:
    def __init__(self, x, y, z, size=1.0, facing=0.0, model_name="fox"):
        self.x = x
        self.y = y
        self.z = z
        self.size = size
        self.facing = facing
        self.pose = FoxPose()
        self.colors = {"rust": (0.72, 0.30, 0.09), "cream": (0.93, 0.87, 0.77), "charcoal": (0.10, 0.075, 0.065),
                       "nose": (0.05, 0.045, 0.05), "amber": (0.72, 0.40, 0.08), "spark": (1.0, 1.0, 1.0),
                       "tongue": (0.80, 0.38, 0.38)}
        self.leg_x = 0.056
        self.joints = {"head": (0.0, 0.495, 0.335), "jaw": (0.0, 0.498, 0.410), "ear": (0.042, 0.565, 0.362),
                       "shoulder": (self.leg_x, 0.305, 0.165), "elbow": (self.leg_x, 0.198, 0.145),
                       "hip": (self.leg_x, 0.315, -0.232), "knee": (self.leg_x, 0.210, -0.195),
                       "hock": (self.leg_x, 0.121, -0.287), "tail_base": (0.0, 0.365, -0.33),
                       "tail_middle": (0.0, 0.318, -0.50), "tail_tip": (0.0, 0.266, -0.68)}
        self.paw_soles = {"front_lower": (0.056, 0.0, 0.178), "hind_foot": (0.056, 0.0, -0.250)}
        self.sided_parts = ("ear", "front_upper", "front_lower", "hind_thigh", "hind_shin", "hind_foot")
        self._shape_joints()
        self.model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", model_name + ".npz")
        self.part_lists = self._compile_parts()

    def _shape_joints(self):
        pass

    def _fitted(self, part_name, positions, normals):
        return positions, normals

    def _compile_parts(self):
        model = PieceModel(self.model_path)
        part_lists = {}
        for part_name in sorted(set(str(name) for name in model.arrays["parts"])):
            positions, normals, colors, indices = model.part(part_name, self.colors)
            positions, normals = self._fitted(part_name, positions, normals)
            part_lists[part_name] = compile_mesh(positions, normals, colors, indices)
            if part_name in self.sided_parts:
                mirror = numpy.array((-1.0, 1.0, 1.0), dtype=numpy.float32)
                part_lists["right_" + part_name] = compile_mesh(positions * mirror, normals * mirror, colors,
                                                                numpy.ascontiguousarray(indices[::-1]))
        return part_lists

    def _about(self, joint_name, *turns, sign=1.0):
        x, y, z = self.joints[joint_name]
        return chain(translation(x * sign, y, z), *turns, translation(-x * sign, -y, -z))

    def skeleton(self):
        pose = self.pose
        body = translation(0.0, -pose.crouch, 0.0)
        head = chain(body, self._about("head", rotation_y(pose.head_turn), rotation_x(pose.head_nod)))
        tail_turn = (rotation_y(pose.tail_swing), rotation_x(pose.tail_lift))
        tail_base = chain(body, self._about("tail_base", *tail_turn))
        tail_middle = chain(tail_base, self._about("tail_middle", *tail_turn))
        bones = {"body": body, "head": head, "jaw": chain(head, self._about("jaw", rotation_x(pose.jaw_open))),
                 "tail_base": tail_base, "tail_middle": tail_middle,
                 "tail_tip": chain(tail_middle, self._about("tail_tip", *tail_turn))}
        for side, sign in SIDE_SIGNS.items():
            prefix = "" if side == "left" else "right_"
            bones[prefix + "ear"] = chain(head, self._about("ear", rotation_y(sign * pose.ear_turn[side]), sign=sign))
            shoulder, elbow = pose.front_leg[side]
            front_upper = chain(body, self._about("shoulder", rotation_x(-shoulder), sign=sign))
            bones[prefix + "front_upper"] = front_upper
            bones[prefix + "front_lower"] = chain(front_upper, self._about("elbow", rotation_x(elbow), sign=sign))
            hip, knee, hock = pose.hind_leg[side]
            thigh = chain(body, self._about("hip", rotation_x(-hip), sign=sign))
            shin = chain(thigh, self._about("knee", rotation_x(knee), sign=sign))
            bones[prefix + "hind_thigh"] = thigh
            bones[prefix + "hind_shin"] = shin
            bones[prefix + "hind_foot"] = chain(shin, self._about("hock", rotation_x(-hock), sign=sign))
        return bones

    def landing_paws(self, front_side):
        placement = chain(translation(self.x, self.y, self.z), rotation_y(self.facing), scaling(self.size))
        bones = self.skeleton()
        spots = []
        for part, (x, y, z) in self.paw_soles.items():
            on_left = (part == "front_lower") == (front_side == "left")
            prefix, sign = ("", 1.0) if on_left else ("right_", -1.0)
            sole = transform_point(chain(placement, bones[prefix + part]), (x * sign, y, z))
            spots.append((sole[0], sole[2]))
        return spots

    def stand_on_paws(self):
        bones = self.skeleton()
        soles = [transform_point(bones[prefix + part], (x * sign, y, z))[1]
                 for part, (x, y, z) in self.paw_soles.items() for prefix, sign in (("", 1.0), ("right_", -1.0))]
        self.pose.crouch += min(soles)

    def draw(self):
        glPushMatrix()
        glMultMatrixf(gl_matrix(chain(translation(self.x, self.y, self.z), rotation_y(self.facing), scaling(self.size))))
        for part_name, bone in self.skeleton().items():
            glPushMatrix()
            glMultMatrixf(gl_matrix(bone))
            draw_mesh(self.part_lists[part_name])
            glPopMatrix()
        glPopMatrix()
