import math

import numpy
from OpenGL.GL import *

from demos.WinterDemo27.sparkles import view_axes
from lib.winter_demo.vector_math import clamp01, ease, lerp


class SantaSky:
    def __init__(self, glide, usual_color, field_of_view, aspect):
        self.glide = glide
        self.usual_color = usual_color
        self.clear_color = (0.50, 0.76, 0.98)
        self.clearing_leg = 0
        self.aspect = aspect
        self.half_height_per_distance = math.tan(math.radians(field_of_view) * 0.5)
        self.ahead_of_sleigh = 3.0
        self.above_sleigh = 0.7
        self.narrow_bend = 14.0
        self.wide_bend = 1.5
        self.edge_softness = 0.45
        self.filling_share = 0.2
        self.columns = 72
        self.rows = 48
        self.since_start = 0.0
        across, height = numpy.meshgrid(numpy.linspace(-aspect, aspect, self.columns + 1),
                                        numpy.linspace(-1.0, 1.0, self.rows + 1))
        self.points = numpy.stack((across.ravel(), height.ravel()), axis=1).astype(numpy.float32)
        corners = numpy.arange((self.columns + 1) * (self.rows + 1)).reshape(self.rows + 1, self.columns + 1)
        self.quads = numpy.stack((corners[:-1, :-1], corners[:-1, 1:], corners[1:, 1:], corners[1:, :-1]),
                                 axis=-1).reshape(-1).astype(numpy.uint32)

    def update(self, since_start):
        self.since_start = since_start

    def progress(self):
        leg = self.glide.legs[self.clearing_leg]
        return clamp01((self.since_start - self.glide.leg_start(self.clearing_leg)) / leg.duration)

    def spreading(self):
        return self.glide.visible and self.glide.leg_index == self.clearing_leg

    def haze_color(self):
        return lerp(self.usual_color, self.clear_color, ease(self.progress()))

    def _parabola_tip(self, eye, target):
        ride = self.glide.ride
        facing = math.radians(ride.facing)
        heading = numpy.array((math.sin(facing), 0.0, math.cos(facing)))
        tip = numpy.array((ride.x, ride.y + self.above_sleigh * ride.size, ride.z))
        tip = tip + heading * self.ahead_of_sleigh * ride.size
        right, up, forward = view_axes(eye, target)
        away = tip - numpy.asarray(eye)
        screen_half_height = self.half_height_per_distance * (away @ forward)
        direction = 1.0 if heading @ right >= 0.0 else -1.0
        return away @ right / screen_half_height, away @ up / screen_half_height, direction

    def clearness(self, eye, target):
        progress = self.progress()
        tip_x, tip_y, direction = self._parabola_tip(eye, target)
        bend = self.narrow_bend + (self.wide_bend - self.narrow_bend) * ease(progress)
        behind_tip = (tip_x - self.points[:, 0]) * direction
        inside = (behind_tip - bend * (self.points[:, 1] - tip_y) ** 2) / self.edge_softness
        inside = numpy.clip(inside, 0.0, 1.0)
        inside = inside * inside * (3.0 - 2.0 * inside)
        filling = ease(clamp01((progress - 1.0 + self.filling_share) / self.filling_share))
        return inside + (1.0 - inside) * filling

    def shades(self, eye, target):
        clearness = self.clearness(eye, target)[:, None]
        return (numpy.array(self.usual_color) * (1.0 - clearness)
                + numpy.array(self.clear_color) * clearness).astype(numpy.float32)

    def apply(self):
        haze = self.haze_color()
        glClearColor(*haze, 1.0)
        glFogfv(GL_FOG_COLOR, (*haze, 1.0))

    def draw(self, eye, target):
        if not self.spreading():
            return
        shades = self.shades(eye, target)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(-self.aspect, self.aspect, -1.0, 1.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glPushAttrib(GL_ENABLE_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT | GL_LIGHTING_BIT)
        for feature in (GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_TEXTURE_2D, GL_CULL_FACE, GL_BLEND):
            glDisable(feature)
        glDepthMask(GL_FALSE)
        glShadeModel(GL_SMOOTH)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(2, GL_FLOAT, 0, self.points)
        glColorPointer(3, GL_FLOAT, 0, shades)
        glDrawElements(GL_QUADS, len(self.quads), GL_UNSIGNED_INT, self.quads)
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
