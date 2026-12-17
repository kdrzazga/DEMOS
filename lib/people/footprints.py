import math
import numpy
from OpenGL.GL import *


class Footprints:
    def __init__(self, color=(130 / 255, 130 / 255, 130 / 255)):
        self.color = color
        self.highlight_color = (0.35, 0.95, 1.0)
        self.length = 0.11
        self.width = 0.065
        self.lift = 0.03
        self.outline_segments = 10
        self.coordinates = []
        self.vertex_array = None

    def add(self, x, y, z, facing):
        heading = math.radians(facing)
        forward = (math.sin(heading), math.cos(heading))
        across = (math.cos(heading), -math.sin(heading))
        height = y + self.lift
        rim = []
        for segment in range(self.outline_segments):
            angle = math.tau * segment / self.outline_segments
            along = math.cos(angle) * self.length
            aside = math.sin(angle) * self.width
            rim.append((x + forward[0] * along + across[0] * aside, height,
                        z + forward[1] * along + across[1] * aside))
        for segment in range(self.outline_segments):
            self.coordinates.extend((x, height, z))
            self.coordinates.extend(rim[segment])
            self.coordinates.extend(rim[(segment + 1) % self.outline_segments])
        self.vertex_array = None

    def count(self):
        return len(self.coordinates) // (9 * self.outline_segments)

    def _draw_triangles(self):
        glEnableClientState(GL_VERTEX_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.vertex_array)
        glDrawArrays(GL_TRIANGLES, 0, len(self.vertex_array) // 3)
        glDisableClientState(GL_VERTEX_ARRAY)

    def _draw_highlight(self, highlight):
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthFunc(GL_LEQUAL)
        glColor4f(*self.highlight_color, highlight)
        self._draw_triangles()

    def draw(self, highlight=0.0):
        if not self.coordinates:
            return
        if self.vertex_array is None:
            self.vertex_array = numpy.array(self.coordinates, dtype=numpy.float32)
        glPushAttrib(GL_ENABLE_BIT | GL_POLYGON_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        glDisable(GL_CULL_FACE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-1.0, -2.0)
        glColor3f(*self.color)
        glNormal3f(0.0, 1.0, 0.0)
        self._draw_triangles()
        if highlight > 0.0:
            self._draw_highlight(highlight)
        glPopAttrib()
