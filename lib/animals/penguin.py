import math

import numpy
from OpenGL.GL import *
from OpenGL.GLU import *

from lib.animals.shark import hermite_profile, smoothstep

SIDE_SIGNS = {"left": 1.0, "right": -1.0}


class PenguinPose:
    def __init__(self):
        self.lean = 0.0
        self.waddle = 0.0
        self.head_turn = 0.0
        self.head_nod = 0.0
        self.flipper_raise = {"left": 0.0, "right": 0.0}
        self.foot_lift = {"left": 0.0, "right": 0.0}

    def blend(self, other, amount):
        blended = PenguinPose()
        for name in ("lean", "waddle", "head_turn", "head_nod"):
            setattr(blended, name, getattr(self, name) + (getattr(other, name) - getattr(self, name)) * amount)
        for side in SIDE_SIGNS:
            blended.flipper_raise[side] = (self.flipper_raise[side]
                                           + (other.flipper_raise[side] - self.flipper_raise[side]) * amount)
            blended.foot_lift[side] = self.foot_lift[side] + (other.foot_lift[side] - self.foot_lift[side]) * amount
        return blended


def grid_normals(positions, outward_hints):
    around = numpy.roll(positions, -1, axis=1) - numpy.roll(positions, 1, axis=1)
    along = numpy.gradient(positions, axis=0)
    normals = numpy.cross(around, along)
    lengths = numpy.linalg.norm(normals, axis=2, keepdims=True)
    normals = numpy.where(lengths > 1e-9, normals / numpy.maximum(lengths, 1e-9), outward_hints)
    facing_inward = numpy.sum(normals * outward_hints, axis=2, keepdims=True) < 0.0
    return numpy.where(facing_inward, -normals, normals)


def emit_grid(positions, normals, colors):
    rings, columns = positions.shape[:2]
    for ring in range(rings - 1):
        glBegin(GL_QUAD_STRIP)
        for column in range(columns + 1):
            wrapped = column % columns
            for row in (ring, ring + 1):
                glColor3f(*colors[row, wrapped])
                glNormal3f(*normals[row, wrapped])
                glVertex3f(*positions[row, wrapped])
        glEnd()


def mixed(first, second, amount):
    first, second = numpy.asarray(first), numpy.asarray(second)
    return first + (second - first) * amount[..., None]


class Penguin:
    def __init__(self, x, y, z, height=0.7, beak_size=1.0, obesity=1.0, facing=0.0):
        self.x = x
        self.y = y
        self.z = z
        self.height = height
        self.beak_size = beak_size
        self.obesity = obesity
        self.facing = facing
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

        self.body_rings = 30
        self.body_columns = 40
        self.head_rings = 18
        self.head_columns = 28
        self.beak_rings = 12
        self.beak_columns = 16

        self.body_bottom = 0.035 * height
        self.body_knots = (0.0, 0.04, 0.14, 0.32, 0.52, 0.72, 0.86, 0.95, 1.0)
        self.body_radii = (0.0, 0.58, 0.87, 1.0, 0.96, 0.78, 0.56, 0.42, 0.38)
        self.body_half_width = 0.23 * height
        self.body_half_depth = 0.21 * height
        self.belly_bulge = 0.12 * obesity
        self.belly_half_angles = ((0.0, 0.55, 0.85, 1.0), (82.0, 76.0, 52.0, 40.0))
        self.belly_edge_softness = 9.0

        self.head_radii = (0.105 * height, 0.112 * height, 0.122 * height)
        self.head_center_y = height - self.head_radii[1]
        self.head_forward = 0.025 * height
        self.neck_y = self.head_center_y - self.head_radii[1] * 0.35
        self.body_height = self.neck_y - self.body_bottom

        self.beak_length = 0.13 * height * beak_size
        self.beak_base_radius = 0.032 * height * beak_size ** 0.5
        self.beak_flatten = 0.72
        self.beak_droop = 0.18
        self.beak_base = (0.0, -0.14 * self.head_radii[1], 0.86 * self.head_radii[2])

        self.eye_direction = (0.60, 0.30, 0.74)
        self.eye_radius = 0.016 * height
        self.eye_ring_scale = 1.4

        self.shoulder_height_fraction = 0.72
        self.flipper_length = 0.36 * height
        self.flipper_width = 0.085 * height
        self.flipper_thickness = 0.022 * height
        self.flipper_rest_spread = 10.0

        self.foot_spacing = 0.075 * height * obesity ** 0.5
        self.foot_forward = 0.07 * height
        self.foot_size = (0.05 * height, 0.022 * height, 0.075 * height)
        self.toe_length = 0.045 * height
        self.toe_spread = 28.0
        self.highest_foot_lift = 0.08 * height

        self.tail_length = 0.11 * height
        self.tail_radius = 0.045 * height

        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)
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

    def _body_mesh(self):
        along = numpy.linspace(0.0, 1.0, self.body_rings)
        angles = numpy.linspace(0.0, math.tau, self.body_columns, endpoint=False)
        radius = hermite_profile(self.body_knots, self.body_radii, along)[:, None]
        growth = self._width_growth(along)[:, None]
        sine, cosine = numpy.sin(angles)[None, :], numpy.cos(angles)[None, :]
        bulge = 1.0 + self.belly_bulge * numpy.clip(cosine, 0.0, 1.0) * numpy.sin(math.pi * along)[:, None]
        x = radius * self.body_half_width * growth * sine
        z = radius * self.body_half_depth * growth * cosine * bulge
        y = numpy.broadcast_to((self.body_bottom + along * self.body_height)[:, None], x.shape)
        positions = numpy.stack((x, y, z), axis=2)
        hints = numpy.stack((sine * numpy.ones_like(x), numpy.zeros_like(x), cosine * numpy.ones_like(x)), axis=2)
        hints[0, :] = (0.0, -1.0, 0.0)
        normals = grid_normals(positions, hints)
        half_angles = numpy.radians(numpy.interp(along, *self.belly_half_angles))[:, None]
        softness = math.radians(self.belly_edge_softness)
        belly = smoothstep(numpy.cos(half_angles + softness), numpy.cos(half_angles - softness),
                           cosine * numpy.ones_like(x))
        chest = smoothstep(0.74, 0.97, along)[:, None] * belly * 0.85
        colors = mixed(mixed(self.back_color, self.belly_color, belly), self.chest_color, chest)
        return positions, normals, colors

    def _head_mesh(self):
        polar = numpy.linspace(0.0, math.pi, self.head_rings)[:, None]
        angles = numpy.linspace(0.0, math.tau, self.head_columns, endpoint=False)[None, :]
        directions = numpy.stack((numpy.sin(polar) * numpy.sin(angles), numpy.cos(polar) * numpy.ones_like(angles),
                                  numpy.sin(polar) * numpy.cos(angles)), axis=2)
        radii = numpy.array(self.head_radii)
        positions = directions * radii
        normals = directions / (radii * radii)
        normals /= numpy.linalg.norm(normals, axis=2, keepdims=True)
        side, up, front = directions[..., 0], directions[..., 1], directions[..., 2]
        ear = (smoothstep(0.42, 0.62, numpy.abs(side)) * smoothstep(-0.88, -0.62, up)
               * (1.0 - smoothstep(0.05, 0.28, up)) * (1.0 - smoothstep(0.30, 0.58, front)))
        return positions, normals, mixed(self.back_color, self.ear_color, ear)

    def _beak_mesh(self):
        along = numpy.linspace(0.0, 1.0, self.beak_rings)[:, None]
        angles = numpy.linspace(0.0, math.tau, self.beak_columns, endpoint=False)[None, :]
        radius = self.beak_base_radius * (1.0 - along) ** 0.75
        base_x, base_y, base_z = self.beak_base
        center_y = base_y - self.beak_droop * self.beak_length * along * along
        center_z = base_z + self.beak_length * along
        x = base_x + radius * numpy.cos(angles)
        y = center_y + radius * self.beak_flatten * numpy.sin(angles)
        z = center_z * numpy.ones_like(x)
        positions = numpy.stack((x, y, z), axis=2)
        hints = numpy.stack((numpy.cos(angles) * numpy.ones_like(x), numpy.sin(angles) * numpy.ones_like(x),
                             numpy.zeros_like(x)), axis=2)
        hints[-1, :] = (0.0, 0.0, 1.0)
        normals = grid_normals(positions, hints)
        stripe = (smoothstep(-0.05, -0.4, numpy.sin(angles)) * numpy.ones_like(x)
                  * (1.0 - smoothstep(0.7, 0.92, along)))
        return positions, normals, mixed(self.beak_color, self.beak_stripe_color, stripe)

    def _sphere_at(self, center, radius, color):
        glColor3f(*color)
        glPushMatrix()
        glTranslatef(*center)
        gluSphere(self.quadric, radius, 12, 10)
        glPopMatrix()

    def _draw_eyes(self):
        direction = numpy.array(self.eye_direction) / numpy.linalg.norm(self.eye_direction)
        radii = numpy.array(self.head_radii)
        for side_sign in (1.0, -1.0):
            signed = direction * (side_sign, 1.0, 1.0)
            surface = signed * radii
            normal = signed / (radii * radii)
            normal /= numpy.linalg.norm(normal)
            self._sphere_at(surface - normal * self.eye_radius * 0.6, self.eye_radius * self.eye_ring_scale,
                            self.eye_ring_color)
            self._sphere_at(surface + normal * self.eye_radius * 0.15, self.eye_radius, self.eye_color)
            spark = surface + normal * self.eye_radius * 0.95 + numpy.array((0.0, 0.4, 0.0)) * self.eye_radius
            self._sphere_at(spark, self.eye_radius * 0.3, self.spark_color)

    def _draw_tail(self):
        glColor3f(*self.back_color)
        glPushMatrix()
        glTranslatef(0.0, self.body_bottom + 0.08 * self.body_height, -self.body_half_depth * 0.75 * self.obesity)
        glRotatef(150.0, 1.0, 0.0, 0.0)
        glScalef(1.0, 0.45, 1.0)
        gluCylinder(self.quadric, self.tail_radius, 0.0, self.tail_length, 12, 2)
        glPopMatrix()

    def _draw_body(self):
        emit_grid(*self._body_mesh())
        self._draw_tail()

    def _draw_head(self):
        emit_grid(*self._head_mesh())
        emit_grid(*self._beak_mesh())
        self._draw_eyes()

    def _draw_flipper(self):
        glColor3f(*self.back_color)
        glPushMatrix()
        glTranslatef(0.0, -self.flipper_length * 0.45, 0.0)
        glRotatef(-8.0, 1.0, 0.0, 0.0)
        glScalef(self.flipper_thickness, self.flipper_length * 0.5, self.flipper_width)
        gluSphere(self.quadric, 1.0, 16, 12)
        glPopMatrix()

    def _draw_foot(self):
        glColor3f(*self.foot_color)
        width, thickness, length = self.foot_size
        glPushMatrix()
        glScalef(width, thickness, length * 0.6)
        gluSphere(self.quadric, 1.0, 14, 8)
        glPopMatrix()
        for toe in (-1.0, 0.0, 1.0):
            glPushMatrix()
            glRotatef(toe * self.toe_spread, 0.0, 1.0, 0.0)
            glTranslatef(0.0, 0.0, length * 0.35)
            glScalef(thickness * 0.8, thickness * 0.7, self.toe_length)
            gluSphere(self.quadric, 1.0, 8, 6)
            glPopMatrix()

    def _compile(self, draw_part):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        draw_part()
        glEndList()
        return display_list

    def _build_parts(self):
        self.part_lists = {"body": self._compile(self._draw_body),
                           "head": self._compile(self._draw_head),
                           "flipper": self._compile(self._draw_flipper),
                           "foot": self._compile(self._draw_foot)}

    def _draw_feet(self):
        for side, side_sign in SIDE_SIGNS.items():
            glPushMatrix()
            glTranslatef(side_sign * self.foot_spacing, self.foot_size[1] * 0.6
                         + self.pose.foot_lift[side] * self.highest_foot_lift, self.foot_forward)
            glCallList(self.part_lists["foot"])
            glPopMatrix()

    def _draw_flippers(self):
        for side, side_sign in SIDE_SIGNS.items():
            glPushMatrix()
            glTranslatef(*self.shoulder_position(side))
            glRotatef(side_sign * (self.flipper_rest_spread + self.pose.flipper_raise[side]), 0.0, 0.0, 1.0)
            glCallList(self.part_lists["flipper"])
            glPopMatrix()

    def _draw_head_part(self):
        glPushMatrix()
        glTranslatef(0.0, self.head_center_y, self.head_forward)
        glRotatef(self.pose.head_turn, 0.0, 1.0, 0.0)
        glRotatef(self.pose.head_nod, 1.0, 0.0, 0.0)
        glCallList(self.part_lists["head"])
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
        glCallList(self.part_lists["body"])
        self._draw_flippers()
        self._draw_head_part()
        glPopMatrix()
