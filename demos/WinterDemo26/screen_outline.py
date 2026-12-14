import math
from OpenGL.GL import *


class ScreenOutline:
    def __init__(self, big_screen):
        self.big_screen = big_screen
        self.line_pixels = 2.0
        self.gap = 0.015
        self.lift = 0.012
        self.steady_grey = 0.50
        self.dim_grey = 0.30
        self.bright_grey = 0.85
        self.lit_share = 0.5

    def _grey(self, music_beat):
        if music_beat is None:
            return self.steady_grey
        since_beat = music_beat - math.floor(music_beat)
        return self.bright_grey if since_beat < self.lit_share else self.dim_grey

    def draw(self, brightness, music_beat=None):
        screen = self.big_screen
        left, right = -screen.width / 2.0 - self.gap, screen.width / 2.0 + self.gap
        bottom, top = screen.lift - self.gap, screen.lift + screen.height + self.gap
        front = screen.frame_depth / 2.0 + self.lift
        grey = self._grey(music_beat) * brightness
        glPushMatrix()
        glTranslatef(screen.x, screen.y, screen.z)
        glDisable(GL_LIGHTING)
        glColor3f(grey, grey, grey)
        glLineWidth(self.line_pixels)
        glBegin(GL_LINE_LOOP)
        for corner_x, corner_y in ((left, bottom), (right, bottom), (right, top), (left, top)):
            glVertex3f(corner_x, corner_y, front)
        glEnd()
        glLineWidth(1.0)
        glEnable(GL_LIGHTING)
        glPopMatrix()
