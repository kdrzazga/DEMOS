import math
import random
from OpenGL.GL import *
from OpenGL.GLU import *

from lib.people.child_pose import SIDE_SIGNS, standing_pose
from lib.people.joint_transform import (chain, gl_matrix, rotation_x, rotation_y, rotation_z, scaling,
                                        transform_point, translation)


class Child:
    def __init__(self, x, y, z, coat_color, trouser_color, cap_color, mitten_color,
                 size=1.0, build=1.0, facing=0.0, seed=0):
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
        self.blush_color = (0.92, 0.55, 0.50)
        self.eye_color = (0.05, 0.05, 0.06)
        self.spark_color = (0.95, 0.95, 0.97)
        self.mouth_color = (0.55, 0.18, 0.18)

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

        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)
        self.part_lists = {"torso": self._compile(self._draw_torso),
                           "head": self._compile(self._draw_head),
                           "upper_arm": self._compile(self._draw_upper_arm),
                           "forearm": self._compile(self._draw_forearm),
                           "thigh": self._compile(self._draw_thigh),
                           "shin": self._compile(self._draw_shin)}

    def update(self, dt):
        self.time += dt

    def _compile(self, draw_part):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        draw_part()
        glEndList()
        return display_list

    def _blob(self, radius, scale):
        glPushMatrix()
        glScalef(*scale)
        gluSphere(self.quadric, radius, 14, 12)
        glPopMatrix()

    def _hanging_tube(self, top_radius, bottom_radius, length):
        glPushMatrix()
        glRotatef(90.0, 1.0, 0.0, 0.0)
        gluCylinder(self.quadric, top_radius, bottom_radius, length, 12, 2)
        glPopMatrix()

    def _draw_torso(self):
        glColor3f(*self.coat_color)
        glPushMatrix()
        glTranslatef(0.0, self.torso_center_y, 0.0)
        self._blob(1.0, (self.torso_width, self.torso_half_height, self.torso_depth))
        glPopMatrix()
        glPushMatrix()
        glTranslatef(0.0, 0.03, 0.0)
        glScalef(1.0, 1.0, self.torso_depth / self.torso_width)
        self._hanging_tube(self.torso_width * 0.92, self.torso_width * 1.05, 0.13)
        glPopMatrix()

        glColor3f(*self.button_color)
        for button_index in range(3):
            height = self.torso_center_y + 0.10 - button_index * 0.08
            glPushMatrix()
            glTranslatef(0.0, height, self.torso_depth * 0.97)
            gluSphere(self.quadric, 0.016, 8, 6)
            glPopMatrix()

        glColor3f(*self.scarf_color)
        glPushMatrix()
        glTranslatef(0.0, self.neck_y - 0.03, 0.0)
        self._blob(1.0, (self.torso_width * 0.62, 0.05, self.torso_depth * 0.85))
        glPopMatrix()
        glPushMatrix()
        glTranslatef(self.torso_width * 0.30, self.neck_y - 0.10, self.torso_depth * 0.92)
        glRotatef(-8.0, 0.0, 0.0, 1.0)
        self._blob(1.0, (0.035, 0.10, 0.018))
        glPopMatrix()

    def _draw_face(self):
        radius = self.head_radius
        glColor3f(*self.skin_color)
        gluSphere(self.quadric, radius, 18, 16)
        glPushMatrix()
        glTranslatef(0.0, -radius * 0.05, radius * 0.95)
        self._blob(radius * 0.14, (1.0, 0.85, 0.9))
        glPopMatrix()

        glColor3f(*self.mouth_color)
        glPushMatrix()
        glTranslatef(0.0, -radius * 0.42, radius * 0.86)
        self._blob(radius * 0.12, (1.4, 0.45, 0.5))
        glPopMatrix()

        for side in (-1.0, 1.0):
            glColor3f(*self.blush_color)
            glPushMatrix()
            glTranslatef(side * radius * 0.52, -radius * 0.22, radius * 0.76)
            self._blob(radius * 0.16, (1.0, 0.75, 0.5))
            glPopMatrix()

            glColor3f(*self.eye_color)
            glPushMatrix()
            glTranslatef(side * radius * 0.34, radius * 0.16, radius * 0.85)
            self._blob(radius * 0.12, (0.85, 1.0, 0.7))
            glPopMatrix()

            glColor3f(*self.spark_color)
            glPushMatrix()
            glTranslatef(side * radius * 0.30, radius * 0.22, radius * 0.94)
            gluSphere(self.quadric, radius * 0.04, 8, 6)
            glPopMatrix()

    def _draw_hair(self):
        radius = self.head_radius
        glColor3f(*self.hair_color)
        glPushMatrix()
        glTranslatef(0.0, radius * 0.25, -radius * 0.28)
        self._blob(radius, (1.0, 0.80, 1.0))
        glPopMatrix()

    def _dome(self, radius, height_scale):
        rings = 8
        segments = 18
        for ring in range(rings):
            low = math.pi * 0.5 * ring / rings
            high = math.pi * 0.5 * (ring + 1) / rings
            glBegin(GL_QUAD_STRIP)
            for segment in range(segments + 1):
                around = math.tau * segment / segments
                for latitude in (high, low):
                    normal = (math.cos(latitude) * math.cos(around), math.sin(latitude),
                              math.cos(latitude) * math.sin(around))
                    glNormal3f(*normal)
                    glVertex3f(normal[0] * radius, normal[1] * radius * height_scale, normal[2] * radius)
            glEnd()

    def _draw_cap(self):
        radius = self.head_radius
        glColor3f(*self.cap_color)
        glPushMatrix()
        glTranslatef(0.0, radius * 0.50, -radius * 0.04)
        self._dome(radius * 1.06, 0.90)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(0.0, radius * 0.56, -radius * 0.04)
        glRotatef(90.0, 1.0, 0.0, 0.0)
        gluCylinder(self.quadric, radius * 1.12, radius * 1.10, radius * 0.24, 18, 1)
        glPopMatrix()
        glColor3f(*self.pompom_color)
        glPushMatrix()
        glTranslatef(0.0, radius * 1.52, -radius * 0.06)
        gluSphere(self.quadric, radius * 0.28, 12, 10)
        glPopMatrix()

    def _draw_head(self):
        glPushMatrix()
        glTranslatef(0.0, self.head_radius * 0.95, 0.0)
        self._draw_face()
        self._draw_hair()
        self._draw_cap()
        glPopMatrix()

    def _draw_upper_arm(self):
        glColor3f(*self.coat_color)
        gluSphere(self.quadric, self.arm_radius * 1.15, 10, 8)
        self._hanging_tube(self.arm_radius, self.arm_radius * 0.95, self.upper_arm_length)

    def _draw_forearm(self):
        glColor3f(*self.coat_color)
        gluSphere(self.quadric, self.arm_radius, 10, 8)
        self._hanging_tube(self.arm_radius * 0.95, self.arm_radius * 0.9, self.forearm_length)
        glColor3f(*self.mitten_color)
        glPushMatrix()
        glTranslatef(0.0, -self.forearm_length - self.mitten_radius * 0.7, 0.0)
        self._blob(self.mitten_radius, (0.85, 1.2, 0.75))
        glTranslatef(0.0, self.mitten_radius * 0.35, self.mitten_radius * 0.6)
        self._blob(self.mitten_radius * 0.45, (0.8, 1.2, 0.8))
        glPopMatrix()

    def _draw_thigh(self):
        glColor3f(*self.trouser_color)
        gluSphere(self.quadric, self.leg_radius * 1.05, 10, 8)
        self._hanging_tube(self.leg_radius, self.leg_radius * 0.9, self.thigh_length)

    def _draw_shin(self):
        glColor3f(*self.trouser_color)
        gluSphere(self.quadric, self.leg_radius * 0.92, 10, 8)
        self._hanging_tube(self.leg_radius * 0.9, self.leg_radius * 0.85, self.shin_length)
        glColor3f(*self.boot_color)
        glPushMatrix()
        glTranslatef(0.0, -self.shin_length - self.ankle_height * 0.25, self.leg_radius * 0.6)
        self._blob(1.0, (self.leg_radius * 1.1, self.ankle_height * 0.85, self.leg_radius * 1.9))
        glPopMatrix()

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
            bones[side + "_forearm"] = chain(upper_arm, translation(0.0, -self.upper_arm_length, 0.0),
                                             rotation_x(-elbow_bend))
            hip_swing, knee_bend = pose.leg(side)
            thigh = chain(pelvis, translation(sign * self.hip_x, 0.0, 0.0), rotation_x(-hip_swing))
            bones[side + "_thigh"] = thigh
            bones[side + "_shin"] = chain(thigh, translation(0.0, -self.thigh_length, 0.0), rotation_x(knee_bend))
        return bones

    def _placement(self):
        return chain(translation(self.x, self.y, self.z), rotation_y(self.facing), scaling(self.size))

    def mitten_position(self, side):
        forearm = chain(self._placement(), self.skeleton()[side + "_forearm"])
        return transform_point(forearm, (0.0, -self.forearm_length - self.mitten_radius * 0.7, 0.0))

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
            glCallList(self.part_lists[part_name])
            glPopMatrix()
        glPopMatrix()
