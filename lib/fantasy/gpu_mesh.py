import ctypes
import math

import numpy
from OpenGL.GL import *


def byte_offset(count):
    return ctypes.c_void_p(int(count))


def filled_buffer(target, array, usage):
    buffer = int(glGenBuffers(1))
    glBindBuffer(target, buffer)
    glBufferData(target, array.nbytes, array, usage)
    return buffer


class View:

    def __init__(self, coarseness=1.0):
        self.coarseness = coarseness
        modelview = numpy.asarray(glGetFloatv(GL_MODELVIEW_MATRIX), dtype=numpy.float64).reshape(4, 4)
        projection = numpy.asarray(glGetFloatv(GL_PROJECTION_MATRIX), dtype=numpy.float64).reshape(4, 4)
        viewport_height = max(int(glGetIntegerv(GL_VIEWPORT)[3]), 1)
        combined = modelview @ projection
        planes = [combined[:, 3] + sign * combined[:, axis] for axis in range(3) for sign in (1.0, -1.0)]
        planes = numpy.array(planes)
        self.planes = planes / numpy.linalg.norm(planes[:, :3], axis=1, keepdims=True)
        self.eye = -modelview[:3, :3] @ modelview[3, :3]
        self.pixel_angle = 2.0 / (projection[1, 1] * viewport_height)

    def distance(self, point):
        return float(numpy.linalg.norm(numpy.asarray(point) - self.eye))

    def sees_sphere(self, center, radius):
        return bool(numpy.all(self.planes[:, :3] @ numpy.asarray(center) + self.planes[:, 3] > -radius))

    def sees_boxes(self, lows, highs):
        visible = numpy.ones(len(lows), dtype=bool)
        for plane in self.planes:
            farthest = numpy.where(plane[:3] > 0.0, highs, lows)
            visible &= farthest @ plane[:3] + plane[3] > 0.0
        return visible

    def sees_box(self, low, high):
        return bool(self.sees_boxes(numpy.asarray(low)[None, :], numpy.asarray(high)[None, :])[0])


class DetailGovernor:

    def __init__(self):
        self.coarseness = 1.0
        self.coarsest = 6.0
        self.step = 1.4
        self.slow_frame = 1.0 / 48.0
        self.frames_judged = 30
        self.seconds = 0.0
        self.frames = 0

    def judge(self, seconds):
        self.seconds += seconds
        self.frames += 1
        if self.frames < self.frames_judged:
            return
        if self.seconds / self.frames > self.slow_frame:
            self.coarseness = min(self.coarsest, self.coarseness * self.step)
        self.seconds = 0.0
        self.frames = 0


class StaticMesh:

    def __init__(self, arrays, chunk_length=None):
        positions, normals, colors, indices = arrays
        self.vertices = numpy.ascontiguousarray(numpy.concatenate((positions, normals, colors), axis=1),
                                                dtype=numpy.float32)
        self.stride = self.vertices.shape[1] * self.vertices.itemsize
        triangles = numpy.asarray(indices, dtype=numpy.uint32).reshape(-1, 3)
        self.starts = numpy.array((0,))
        self.ends = numpy.array((len(triangles),))
        if chunk_length is not None:
            triangles = self.chunked(positions, triangles, chunk_length)
        self.indices = numpy.ascontiguousarray(triangles.reshape(-1))
        self.lows, self.highs = self.bounds(positions, triangles)
        self.vertex_buffer = None
        self.index_buffer = None

    def chunked(self, positions, triangles, chunk_length):
        middles = positions[triangles].mean(axis=1)
        cells = numpy.floor(middles[:, (0, 2)] / chunk_length).astype(numpy.int64)
        cells -= cells.min(axis=0)
        keys = cells[:, 0] * (cells[:, 1].max() + 1) + cells[:, 1]
        order = numpy.argsort(keys, kind="stable")
        edges = numpy.flatnonzero(numpy.diff(keys[order])) + 1
        self.starts = numpy.concatenate(((0,), edges))
        self.ends = numpy.concatenate((edges, (len(triangles),)))
        return triangles[order]

    def bounds(self, positions, triangles):
        corners = positions[triangles]
        lows = numpy.minimum.reduceat(corners.min(axis=1), self.starts, axis=0)
        highs = numpy.maximum.reduceat(corners.max(axis=1), self.starts, axis=0)
        return lows.astype(numpy.float64), highs.astype(numpy.float64)

    def upload(self):
        if self.vertex_buffer is not None:
            return
        self.vertex_buffer = filled_buffer(GL_ARRAY_BUFFER, self.vertices, GL_STATIC_DRAW)
        self.index_buffer = filled_buffer(GL_ELEMENT_ARRAY_BUFFER, self.indices, GL_STATIC_DRAW)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)

    def visible_spans(self, view, offset, scale):
        if view is None:
            return [(0, int(self.ends[-1]))]
        offset = numpy.asarray(offset)
        visible = view.sees_boxes(offset + scale * self.lows, offset + scale * self.highs)
        spans = []
        for start, end in zip(self.starts[visible], self.ends[visible]):
            if spans and spans[-1][1] == start:
                spans[-1] = (spans[-1][0], int(end))
            else:
                spans.append((int(start), int(end)))
        return spans

    def draw(self, view=None, offset=(0.0, 0.0, 0.0), scale=1.0):
        spans = self.visible_spans(view, offset, scale)
        if not spans:
            return
        self.upload()
        glBindBuffer(GL_ARRAY_BUFFER, self.vertex_buffer)
        glVertexPointer(3, GL_FLOAT, self.stride, byte_offset(0))
        glNormalPointer(GL_FLOAT, self.stride, byte_offset(12))
        glColorPointer(3, GL_FLOAT, self.stride, byte_offset(24))
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.index_buffer)
        for start, end in spans:
            glDrawElements(GL_TRIANGLES, 3 * (end - start), GL_UNSIGNED_INT, byte_offset(12 * start))
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)


class SkinMesh:

    def __init__(self, skin):
        self.skin = skin
        self.cells = (0.003, 0.006, 0.012, 0.024)
        self.worthwhile_saving = 0.85
        self.pixels_per_cell = 2.5
        self.levels = self.simplified_levels()
        self.position_buffer = None
        self.normal_buffer = None
        self.color_buffer = None

    def simplified_levels(self):
        skin = self.skin
        levels = [[0.0, skin.indices, None]]
        facing = (skin.rest_normals > 0.0) @ numpy.array((1, 2, 4))
        for cell in self.cells:
            places = numpy.floor(skin.rest_positions / cell).astype(numpy.int64) + 4096
            keys = ((((places[:, 0] << 13) | places[:, 1]) << 13 | places[:, 2]) << 3 | facing) << 6 | skin.bones
            _, first, inverse = numpy.unique(keys, return_index=True, return_inverse=True)
            triangles = first[inverse][skin.indices].reshape(-1, 3)
            kept = ((triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2])
                    & (triangles[:, 2] != triangles[:, 0]))
            indices = numpy.ascontiguousarray(triangles[kept].reshape(-1).astype(numpy.uint32))
            if len(indices) < self.worthwhile_saving * len(levels[-1][1]):
                levels.append([cell, indices, None])
        return levels

    def level_for(self, pixel_size):
        chosen = self.levels[0]
        for level in self.levels[1:]:
            if level[0] <= pixel_size * self.pixels_per_cell:
                chosen = level
        return chosen

    def upload(self):
        if self.position_buffer is not None:
            return
        skin = self.skin
        self.position_buffer = filled_buffer(GL_ARRAY_BUFFER, skin.positions, GL_STREAM_DRAW)
        self.normal_buffer = filled_buffer(GL_ARRAY_BUFFER, skin.normals, GL_STREAM_DRAW)
        self.color_buffer = filled_buffer(GL_ARRAY_BUFFER, skin.colors, GL_STATIC_DRAW)
        for level in self.levels:
            level[2] = filled_buffer(GL_ELEMENT_ARRAY_BUFFER, level[1], GL_STATIC_DRAW)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        skin.changed_positions = None
        skin.changed_normals = None

    @staticmethod
    def refresh(buffer, array, span):
        if span is None:
            return
        glBindBuffer(GL_ARRAY_BUFFER, buffer)
        start, end = span
        if end - start == len(array):
            glBufferData(GL_ARRAY_BUFFER, array.nbytes, array, GL_STREAM_DRAW)
        else:
            part = array[start:end]
            glBufferSubData(GL_ARRAY_BUFFER, start * array.strides[0], part.nbytes, part)

    def draw(self, pixel_size):
        self.upload()
        skin = self.skin
        self.refresh(self.position_buffer, skin.positions, skin.changed_positions)
        self.refresh(self.normal_buffer, skin.normals, skin.changed_normals)
        skin.changed_positions = None
        skin.changed_normals = None
        _, indices, index_buffer = self.level_for(pixel_size)
        glBindBuffer(GL_ARRAY_BUFFER, self.position_buffer)
        glVertexPointer(3, GL_FLOAT, 0, byte_offset(0))
        glBindBuffer(GL_ARRAY_BUFFER, self.normal_buffer)
        glNormalPointer(GL_FLOAT, 0, byte_offset(0))
        glBindBuffer(GL_ARRAY_BUFFER, self.color_buffer)
        glColorPointer(3, GL_FLOAT, 0, byte_offset(0))
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, index_buffer)
        glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, byte_offset(0))
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)


class SwiftSkin:

    def __init__(self, skin):
        count = len(skin.order)
        bones = numpy.empty(count, dtype=numpy.int64)
        for number, start, end in skin.slices:
            bones[start:end] = number
        parents = numpy.full(count, -1, dtype=numpy.int64)
        parents[skin.blended] = skin.blend_parents
        weights = numpy.ones((count, 1), dtype=numpy.float32)
        weights[skin.blended] = skin.blend_weights
        arranged = numpy.lexsort((parents, bones))
        inverse = numpy.empty(count, dtype=numpy.uint32)
        inverse[arranged] = numpy.arange(count, dtype=numpy.uint32)
        self.order = skin.order[arranged]
        self.indices = numpy.ascontiguousarray(inverse[skin.indices])
        self.bones = bones[arranged]
        self.weights = weights[arranged]
        self.colors = numpy.ascontiguousarray(skin.colors[arranged], dtype=numpy.float32)
        self.rest_positions = numpy.ascontiguousarray(skin.rest_positions[arranged], dtype=numpy.float32)
        self.rest_normals = numpy.ascontiguousarray(skin.rest_normals[arranged], dtype=numpy.float32)
        self.positions = numpy.ascontiguousarray(skin.positions[arranged], dtype=numpy.float32)
        self.normals = numpy.ascontiguousarray(skin.normals[arranged], dtype=numpy.float32)
        self.groups = self.grouped(self.bones, parents[arranged])
        self.changed_positions = None
        self.changed_normals = None

    @staticmethod
    def grouped(bones, parents):
        edges = numpy.flatnonzero(numpy.diff(bones) | numpy.diff(parents)) + 1
        starts = numpy.concatenate(((0,), edges))
        ends = numpy.concatenate((edges, (len(bones),)))
        return [(int(bones[start]), int(parents[start]), int(start), int(end)) for start, end in zip(starts, ends)]

    def arrays(self):
        return self.positions, self.normals, self.colors, self.indices

    def lowest(self):
        return float(self.positions[:, 1].min())

    def deform(self, matrices, positions=None, normals=None):
        source = self.rest_positions if positions is None else numpy.asarray(positions, dtype=numpy.float32)[self.order]
        source_normals = self.rest_normals if normals is None else numpy.asarray(normals, dtype=numpy.float32)[
            self.order]
        self.deform_arranged(matrices, source, source_normals)

    def deform_arranged(self, matrices, source, source_normals=None):
        source_normals = self.rest_normals if source_normals is None else source_normals
        matrices = numpy.asarray(matrices, dtype=numpy.float32)
        for group in self.groups:
            self.turn_group(matrices, group, source, self.positions, True)
            self.turn_group(matrices, group, source_normals, self.normals, False)
        self.changed_positions = (0, len(self.positions))
        self.changed_normals = (0, len(self.normals))

    def turn_group(self, matrices, group, source, target, moved):
        bone, parent, start, end = group
        origin, result = source[start:end], target[start:end]
        if parent < 0:
            numpy.matmul(origin, matrices[bone, :3, :3].T, out=result)
            if moved:
                result += matrices[bone, :3, 3]
            return
        own = origin @ matrices[bone, :3, :3].T
        numpy.matmul(origin, matrices[parent, :3, :3].T, out=result)
        if moved:
            own += matrices[bone, :3, 3]
            result += matrices[parent, :3, 3]
        own -= result
        own *= self.weights[start:end]
        result += own

    def turn_bone(self, matrices, bone, source):
        matrices = numpy.asarray(matrices, dtype=numpy.float32)
        spans = [group for group in self.groups if group[0] == bone]
        for group in spans:
            self.turn_group(matrices, group, source, self.positions, True)
        self.changed_positions = (spans[0][2], spans[-1][3])


class Sway:

    def __init__(self, skin, swings):
        self.rest = skin.rest_positions
        self.positions = self.rest.copy()
        self.swings = []
        for axis, amount, offset in swings:
            amount = numpy.asarray(amount, dtype=numpy.float64)[skin.order]
            offset = numpy.asarray(offset, dtype=numpy.float64)[skin.order]
            moving = numpy.abs(amount) > 1e-6
            self.swings.append((axis, None if moving.all() else numpy.flatnonzero(moving),
                                (amount * numpy.cos(offset))[moving].astype(numpy.float32),
                                (amount * numpy.sin(offset))[moving].astype(numpy.float32)))

    def swing(self, phases):
        for (axis, moving, with_sine, with_cosine), phase in zip(self.swings, phases):
            shift = with_sine * math.sin(phase) + with_cosine * math.cos(phase)
            if moving is None:
                self.positions[:, axis] = self.rest[:, axis] + shift
            else:
                self.positions[moving, axis] = self.rest[moving, axis] + shift
        return self.positions


class SwiftFigure:

    def accelerate(self):
        names = [name for name, value in vars(self).items() if hasattr(value, "blend_parents")]
        self.gpu_meshes = {}
        for name in names:
            skin = SwiftSkin(getattr(self, name))
            setattr(self, name, skin)
            self.gpu_meshes[id(skin.indices)] = SkinMesh(skin)
        self.pixel_size = 0.0

    def upload(self):
        for mesh in self.gpu_meshes.values():
            mesh.upload()

    def look_from(self, view, center, size, reach=None):
        distance = max(view.distance(center) - size * 0.5, 0.05)
        self.pixel_size = view.coarseness * view.pixel_angle * distance * self.model.total_height / size
        return view.sees_sphere(center, reach or size)

    def draw(self, positions, normals, colors, indices):
        self.gpu_meshes[id(indices)].draw(self.pixel_size)
