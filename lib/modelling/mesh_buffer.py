import ctypes

import numpy
from OpenGL.GL import *


class MeshStorage:
    def __init__(self):
        self.in_buffers = False


mesh_storage = MeshStorage()


class MeshBuffer:
    def __init__(self, positions, normals, colors=None, texture_coordinates=None, indices=None, texture=None):
        self.texture = texture
        self.start = ctypes.c_void_p(0)
        self.indexed = indices is not None
        self.count = len(indices) if self.indexed else len(positions)
        columns = [column for column in (positions, normals, colors, texture_coordinates) if column is not None]
        self.vertices = numpy.hstack(columns).astype(numpy.float32)
        self.vertex_array = glGenVertexArrays(1)
        glBindVertexArray(self.vertex_array)
        self._upload(GL_ARRAY_BUFFER, self.vertices)
        if self.indexed:
            self._upload(GL_ELEMENT_ARRAY_BUFFER, numpy.ascontiguousarray(indices, dtype=numpy.uint32))
        self._describe(colors is not None, texture_coordinates is not None)
        glBindVertexArray(0)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        self.vertices = None

    def _upload(self, target, values):
        glBindBuffer(target, glGenBuffers(1))
        glBufferData(target, values.nbytes, values, GL_STATIC_DRAW)

    def _describe(self, colored, mapped):
        float_size = 4
        stride = self.vertices.shape[1] * float_size
        glEnableClientState(GL_VERTEX_ARRAY)
        glVertexPointer(3, GL_FLOAT, stride, ctypes.c_void_p(0))
        glEnableClientState(GL_NORMAL_ARRAY)
        glNormalPointer(GL_FLOAT, stride, ctypes.c_void_p(3 * float_size))
        offset = 6
        if colored:
            glEnableClientState(GL_COLOR_ARRAY)
            glColorPointer(3, GL_FLOAT, stride, ctypes.c_void_p(offset * float_size))
            offset += 3
        if mapped:
            glEnableClientState(GL_TEXTURE_COORD_ARRAY)
            glTexCoordPointer(2, GL_FLOAT, stride, ctypes.c_void_p(offset * float_size))

    def _draw_triangles(self):
        glBindVertexArray(self.vertex_array)
        if self.indexed:
            glDrawElements(GL_TRIANGLES, self.count, GL_UNSIGNED_INT, self.start)
        else:
            glDrawArrays(GL_TRIANGLES, 0, self.count)
        glBindVertexArray(0)

    def draw(self):
        if self.texture is None:
            self._draw_triangles()
            return
        glEnable(GL_TEXTURE_2D)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        self._draw_triangles()
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)


def draw_mesh(mesh):
    if isinstance(mesh, MeshBuffer):
        mesh.draw()
    else:
        glCallList(mesh)
