import math

import numpy
from OpenGL.GL import *
from OpenGL.GLU import gluBuild2DMipmaps

from lib.animals.butterfly import ButterflyShape
from lib.vector3 import Vector3


class Mesh:

    def __init__(self, positions, colors, texture_corners, indices):
        self.positions = numpy.ascontiguousarray(positions, dtype=numpy.float32)
        self.colors = numpy.ascontiguousarray(colors, dtype=numpy.float32)
        self.texture_corners = numpy.ascontiguousarray(texture_corners, dtype=numpy.float32)
        self.indices = numpy.ascontiguousarray(indices, dtype=numpy.uint32)

    @staticmethod
    def joined(meshes):
        first_indices = numpy.cumsum([0] + [len(mesh.positions) for mesh in meshes[:-1]])
        return Mesh(numpy.concatenate([mesh.positions for mesh in meshes]),
                    numpy.concatenate([mesh.colors for mesh in meshes]),
                    numpy.concatenate([mesh.texture_corners for mesh in meshes]),
                    numpy.concatenate([mesh.indices + first for mesh, first in zip(meshes, first_indices)]))

    @staticmethod
    def grid_indices(row_count, column_count):
        rows, columns = numpy.meshgrid(numpy.arange(row_count - 1), numpy.arange(column_count - 1), indexing="ij")
        corner = (rows * column_count + columns).ravel()
        return numpy.stack((corner, corner + 1, corner + column_count + 1,
                            corner, corner + column_count + 1, corner + column_count), axis=1).ravel()

    def compile(self):
        display_list = glGenLists(1)
        glPushClientAttrib(GL_CLIENT_VERTEX_ARRAY_BIT)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.positions)
        glColorPointer(3, GL_FLOAT, 0, self.colors)
        glTexCoordPointer(2, GL_FLOAT, 0, self.texture_corners)
        glNewList(display_list, GL_COMPILE)
        glDrawElements(GL_TRIANGLES, len(self.indices), GL_UNSIGNED_INT, self.indices)
        glEndList()
        glPopClientAttrib()
        return display_list


class Shading:

    def __init__(self):
        direction = numpy.array((0.35, 0.3, 0.88))
        self.light_direction = direction / numpy.linalg.norm(direction)
        self.ambient = 0.5

    def of_translucent_wing(self, normals):
        return self.ambient + (1.0 - self.ambient) * numpy.abs(normals @ self.light_direction)

    def of_solid_body(self, normals):
        return self.ambient + (1.0 - self.ambient) * numpy.clip(normals @ self.light_direction, 0.0, 1.0)


class Wing:

    def __init__(self, region, first_texture_column, vein_count, height_above_body, flap_delay):
        self.region = region
        self.first_texture_column = first_texture_column
        self.vein_count = vein_count
        self.height_above_body = height_above_body
        self.flap_delay = flap_delay
        self.ring_count = 9
        self.segment_count = 40
        self.dome_height = 0.07
        self.pleat_height = 0.014
        self.tip_delay = 0.35
        self.rest_degrees = 18.0
        self.flap_degrees = 52.0
        self.edge_inset = 0.985

    def mesh(self, flap_phase, side, shading):
        radii, angles = numpy.meshgrid(numpy.linspace(0.0, 1.0, self.ring_count),
                                       numpy.linspace(0.0, 2.0 * math.pi, self.segment_count + 1), indexing="ij")
        u = radii * numpy.cos(angles)
        v = radii * numpy.sin(angles)
        flapped = self._flapped(*self._flat(u, v), self._relief(radii, angles), flap_phase)
        normals = self._normals(flapped)
        brightness = shading.of_translucent_wing(normals * (side, 1.0, 1.0)).reshape(-1, 1)
        texture_corners = numpy.stack((self.first_texture_column + 0.25 * (1.0 + u * self.edge_inset),
                                       0.5 * (1.0 + v * self.edge_inset)), axis=-1)
        return Mesh((flapped * (side, 1.0, 1.0)).reshape(-1, 3), numpy.repeat(brightness, 3, axis=1),
                    texture_corners.reshape(-1, 2), Mesh.grid_indices(self.ring_count, self.segment_count + 1))

    def _flat(self, u, v):
        cosine, sine = math.cos(self.region.angle), math.sin(self.region.angle)
        along, across = u * self.region.semi_axes[0], v * self.region.semi_axes[1]
        x = self.region.center[0] + along * cosine - across * sine
        y = self.region.center[1] + along * sine + across * cosine
        return numpy.maximum(x, 0.0), y

    def _relief(self, radii, angles):
        dome = self.dome_height * (1.0 - radii * radii)
        pleats = self.pleat_height * radii * numpy.cos(2.0 * self.vein_count * angles)
        return self.height_above_body + dome + pleats

    def _flapped(self, x, y, relief, flap_phase):
        phase = flap_phase - self.flap_delay - self.tip_delay * x
        angle = numpy.radians(self.rest_degrees + self.flap_degrees * numpy.sin(phase))
        return numpy.stack((x * numpy.cos(angle) - relief * numpy.sin(angle), y,
                            x * numpy.sin(angle) + relief * numpy.cos(angle)), axis=-1)

    @staticmethod
    def _normals(points):
        outward, around = numpy.gradient(points, axis=(0, 1))
        normals = numpy.cross(outward, around)
        normals[0] = normals[1].mean(axis=0)
        lengths = numpy.linalg.norm(normals, axis=-1, keepdims=True)
        return normals / numpy.maximum(lengths, 1e-9)


class BodyBuilder:

    def __init__(self, shape, shading):
        self.shape = shape
        self.shading = shading
        self.eye_color = (120, 40, 45)
        self.stack_count = 10
        self.abdomen_stack_count = 28
        self.slice_count = 12
        self.tube_sides = 6
        self.tube_steps = 8
        self.leg_radius = 0.014
        self.antenna_club_length = 1.6

    def mesh(self):
        parts = [self._ellipsoid((0.0, -0.40, -0.02), (0.105, 0.54, 0.105), self._abdomen_colors,
                                 self.abdomen_stack_count),
                 self._ellipsoid((0.0, 0.34, 0.0), (0.14, 0.36, 0.15), self._plain(self.shape.body_color),
                                 self.stack_count),
                 self._ellipsoid((0.0, 0.80, 0.01), (0.11, 0.13, 0.11), self._plain(self.shape.body_color),
                                 self.stack_count)]
        for side in (-1.0, 1.0):
            parts.append(self._ellipsoid((side * 0.085, 0.85, 0.04), (0.05, 0.06, 0.055), self._plain(self.eye_color),
                                         self.stack_count))
            parts.extend(self._antenna(side))
            parts.extend(self._legs(side))
        return Mesh.joined(parts)

    @staticmethod
    def _plain(color):
        return lambda positions: numpy.broadcast_to(numpy.array(color, dtype=float), positions.shape)

    def _abdomen_colors(self, positions):
        ringed = self.shape.is_body_ring(positions[:, 1])[:, None]
        return numpy.where(ringed, self.shape.body_ring_color, self.shape.body_color)

    def _antenna(self, side):
        tip_x, tip_y = self.shape.antenna_tip
        base = numpy.array((side * self.shape.antenna_base[0], self.shape.antenna_base[1] + 0.03, 0.07))
        bend = numpy.array((side * 0.16, 1.30, 0.34))
        tip = numpy.array((side * tip_x, tip_y, 0.36))
        color = self._plain(self.shape.antenna_color)
        club_radius = self.shape.antenna_tip_radius * 0.8
        return [self._tube(self._curve(base, bend, tip), self.shape.antenna_width, color),
                self._ellipsoid(tip, (club_radius, club_radius * self.antenna_club_length, club_radius), color,
                                self.stack_count)]

    def _legs(self, side):
        color = self._plain(self.shape.antenna_color)
        for hip_y, foot_y in ((0.52, 0.78), (0.34, 0.30), (0.16, -0.16)):
            hip = numpy.array((side * 0.07, hip_y, -0.10))
            knee = numpy.array((side * 0.34, (hip_y + foot_y) / 2.0, -0.14))
            foot = numpy.array((side * 0.30, foot_y, -0.42))
            yield self._tube(self._curve(hip, knee, foot), self.leg_radius, color)

    def _curve(self, start, bend, end):
        share = numpy.linspace(0.0, 1.0, self.tube_steps + 1)[:, None]
        return (1.0 - share) ** 2 * start + 2.0 * share * (1.0 - share) * bend + share ** 2 * end

    def _tube(self, path, radius, colors_at):
        directions = numpy.gradient(path, axis=0)
        directions /= numpy.linalg.norm(directions, axis=1, keepdims=True)
        first = numpy.cross(directions, (0.0, 0.31, 0.95))
        first /= numpy.linalg.norm(first, axis=1, keepdims=True)
        second = numpy.cross(directions, first)
        around = numpy.linspace(0.0, 2.0 * math.pi, self.tube_sides + 1)[None, :, None]
        normals = first[:, None, :] * numpy.cos(around) + second[:, None, :] * numpy.sin(around)
        positions = path[:, None, :] + normals * radius
        return self._shaded_grid(positions, normals, colors_at)

    def _ellipsoid(self, center, semi_axes, colors_at, stack_count):
        polar, azimuth = numpy.meshgrid(numpy.linspace(0.0, math.pi, stack_count + 1),
                                        numpy.linspace(0.0, 2.0 * math.pi, self.slice_count + 1), indexing="ij")
        unit = numpy.stack((numpy.sin(polar) * numpy.cos(azimuth), numpy.cos(polar),
                            numpy.sin(polar) * numpy.sin(azimuth)), axis=-1)
        normals = unit / numpy.array(semi_axes)
        normals /= numpy.linalg.norm(normals, axis=-1, keepdims=True)
        return self._shaded_grid(numpy.array(center) + unit * numpy.array(semi_axes), normals, colors_at)

    def _shaded_grid(self, positions, normals, colors_at):
        row_count, column_count = positions.shape[:2]
        flat_positions = positions.reshape(-1, 3)
        brightness = self.shading.of_solid_body(normals.reshape(-1, 3))[:, None]
        return Mesh(flat_positions, colors_at(flat_positions) / 255.0 * brightness,
                    numpy.zeros((len(flat_positions), 2)), Mesh.grid_indices(row_count, column_count))


class ButterflyModel:

    def __init__(self):
        self.shape = ButterflyShape()
        self.shading = Shading()
        self.flap_pose_count = 32
        pattern = self.shape.pattern
        self.wings = (Wing(self.shape.hindwing, 0.5, pattern.hindwing_vein_count, 0.0, 0.3),
                      Wing(self.shape.forewing, 0.0, pattern.forewing_vein_count, 0.03, 0.0))
        self.body_list = None
        self.wing_lists = []

    def prepare(self):
        self.body_list = self.body_mesh().compile()
        self.wing_lists = [self.wings_mesh(2.0 * math.pi * pose / self.flap_pose_count).compile()
                           for pose in range(self.flap_pose_count)]

    def body_mesh(self):
        return BodyBuilder(self.shape, self.shading).mesh()

    def wings_mesh(self, flap_phase):
        return Mesh.joined([wing.mesh(flap_phase, side, self.shading) for wing in self.wings for side in (-1.0, 1.0)])

    def draw(self, paint, flap_phase):
        pose = round(flap_phase / (2.0 * math.pi) * self.flap_pose_count) % self.flap_pose_count
        glDisable(GL_TEXTURE_2D)
        glCallList(self.body_list)
        glEnable(GL_TEXTURE_2D)
        paint.bind()
        glCallList(self.wing_lists[pose])


class WingPaint:

    def __init__(self, hue):
        self.wing_texels = 256
        self.shape = ButterflyShape()
        self.shape.pattern.hue = hue
        self.texture_id = None

    def prepare(self):
        pixels = numpy.ascontiguousarray(self.pixels())
        height, width = pixels.shape[:2]
        self.texture_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGBA, width, height, GL_RGBA, GL_UNSIGNED_BYTE, pixels.tobytes())

    def pixels(self):
        return numpy.concatenate((self._wing_pixels(True), self._wing_pixels(False)), axis=1)

    def _wing_pixels(self, is_forewing):
        axis = (numpy.arange(self.wing_texels) + 0.5) / self.wing_texels * 2.0 - 1.0
        u, v = numpy.meshgrid(axis, axis)
        colors = self.shape.pattern.colorize(u, v, u * u + v * v, is_forewing)
        opaque = numpy.full(u.shape + (1,), 255.0)
        return numpy.clip(numpy.concatenate((colors, opaque), axis=-1), 0.0, 255.0).astype(numpy.uint8)

    def bind(self):
        glBindTexture(GL_TEXTURE_2D, self.texture_id)

    def discard(self):
        glDeleteTextures([self.texture_id])


class Butterfly:

    def __init__(self, model, paint, position, size):
        self.model = model
        self.paint = paint
        self.position = position
        self.size = size
        self.heading = Vector3(0.0, 0.0, -1.0)
        self.upward = Vector3(0.0, 1.0, 0.0)
        self.flap_frequency = 2.5
        self.flap_phase = 0.0
        self.model_wingspan = 3.4

    def update(self, seconds):
        self.flap_phase = (self.flap_phase + 2.0 * math.pi * self.flap_frequency * seconds) % (2.0 * math.pi)

    def placement_matrix(self):
        scale = self.size / self.model_wingspan
        forward = self.heading.normalized()
        right = forward.cross(self.upward).normalized()
        back = right.cross(forward)
        return (*(right * scale), 0.0, *(forward * scale), 0.0, *(back * scale), 0.0, *self.position, 1.0)

    def draw(self):
        glPushAttrib(GL_ENABLE_BIT | GL_TEXTURE_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_CULL_FACE)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        glPushMatrix()
        glMultMatrixf(self.placement_matrix())
        self.model.draw(self.paint, self.flap_phase)
        glPopMatrix()
        glPopAttrib()
