import math

from OpenGL.GL import *

from lib.winter_demo.vector_math import clamp01, lerp


class Comet:
    def __init__(self, aspect):
        self.aspect = aspect
        self.start_time = 5.35
        self.flight_time = 1.4
        self.start = (0.77 * aspect, 1.04)
        self.end = (0.77 * aspect + 0.23, 0.46)
        self.tail_length = 0.5
        self.tail_steps = 16
        self.tail_half_width = 0.017
        self.head_radius = 0.018
        self.glow_radius = 0.075
        self.disc_segments = 24
        self.core_color = (1.0, 1.0, 1.0)
        self.glow_color = (1.0, 0.95, 0.70)
        self.fade_in = 0.1
        self.fade_out = 0.35

    def _progress(self, elapsed):
        return (elapsed - self.start_time) / self.flight_time

    def _brightness(self, progress):
        return clamp01(progress / self.fade_in) * clamp01((1.0 - progress) / self.fade_out)

    def _draw_disc(self, center, radius, color, opacity):
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*color, opacity)
        glVertex2f(*center)
        glColor4f(*color, 0.0)
        for segment in range(self.disc_segments + 1):
            around = math.tau * segment / self.disc_segments
            glVertex2f(center[0] + math.cos(around) * radius, center[1] + math.sin(around) * radius)
        glEnd()

    def _draw_tail(self, head, direction, length, brightness):
        across = (-direction[1], direction[0])
        for side in (-1.0, 1.0):
            glBegin(GL_TRIANGLE_STRIP)
            for step in range(self.tail_steps + 1):
                behind = step / self.tail_steps
                middle = tuple(place - along * length * behind for place, along in zip(head, direction))
                half_width = self.tail_half_width * (1.0 - 0.8 * behind)
                color = lerp(self.core_color, self.glow_color, behind)
                glColor4f(*color, brightness * (1.0 - behind) ** 1.5)
                glVertex2f(*middle)
                glColor4f(*self.glow_color, 0.0)
                glVertex2f(*(place + part * side * half_width for place, part in zip(middle, across)))
            glEnd()

    def _draw_streak(self, progress):
        head = tuple(first + (last - first) * progress for first, last in zip(self.start, self.end))
        travel = math.dist(self.start, self.end)
        direction = tuple((last - first) / travel for first, last in zip(self.start, self.end))
        brightness = self._brightness(progress)
        self._draw_disc(head, self.glow_radius, self.glow_color, brightness * 0.6)
        self._draw_tail(head, direction, self.tail_length, brightness)
        self._draw_disc(head, self.head_radius * 1.6, self.core_color, brightness)

    def draw(self, elapsed):
        progress = self._progress(elapsed)
        if not 0.0 < progress < 1.0:
            return
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0.0, self.aspect, 0.0, 1.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        for feature in (GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(feature)
        glDepthMask(GL_FALSE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self._draw_streak(progress)
        glPopAttrib()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
