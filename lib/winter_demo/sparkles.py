import numpy
from OpenGL.GL import *


def view_axes(eye, target):
    forward = numpy.subtract(target, eye).astype(float)
    forward /= numpy.linalg.norm(forward)
    right = numpy.cross(forward, (0.0, 1.0, 0.0))
    right /= numpy.linalg.norm(right)
    return right, numpy.cross(right, forward), forward


class SparkleStars:
    def __init__(self):
        self.waist = 0.24
        self.waist_opacity = 0.8
        self.hidden_by_scenery = True
        self.outline = self._star_outline()

    def _star_outline(self):
        around = numpy.arange(8) * numpy.pi / 4.0
        reach = numpy.where(numpy.arange(8) % 2 == 0, 1.0, self.waist)
        rim = numpy.stack((numpy.sin(around) * reach, numpy.cos(around) * reach), axis=1)
        return numpy.concatenate((numpy.zeros((1, 2)), rim)).astype(numpy.float32)

    def geometry(self, centers, sizes, colors, opacities, eye, target):
        right, up, _ = view_axes(eye, target)
        spokes = self.outline[:, :1] * right + self.outline[:, 1:] * up
        vertices = centers[:, None, :] + sizes[:, None, None] * spokes[None, :, :]
        fades = numpy.array([1.0] + [0.0, self.waist_opacity] * 4)
        shades = numpy.empty((len(centers), 9, 4), dtype=numpy.float32)
        shades[:, :, :3] = colors[:, None, :]
        shades[:, :, 3] = opacities[:, None] * fades
        rim = numpy.arange(8)
        triangles = numpy.stack((numpy.zeros(8, dtype=int), rim + 1, (rim + 1) % 8 + 1), axis=1).reshape(-1)
        indices = (numpy.arange(len(centers))[:, None] * 9 + triangles).reshape(-1)
        return vertices.reshape(-1, 3).astype(numpy.float32), shades.reshape(-1, 4), indices.astype(numpy.uint32)

    def draw(self, centers, sizes, colors, opacities, eye, target):
        if len(centers) == 0:
            return
        vertices, shades, indices = self.geometry(centers, sizes, colors, opacities, eye, target)
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        for feature in (GL_LIGHTING, GL_FOG, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(feature)
        if not self.hidden_by_scenery:
            glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, vertices)
        glColorPointer(4, GL_FLOAT, 0, shades)
        glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
