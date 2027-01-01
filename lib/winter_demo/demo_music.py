import pygame
from OpenGL.GL import *

from lib.winter_demo.vector_math import clamp01


class DemoMusic:
    def __init__(self, path, volume=1.0):
        self.fade_time = 2.0
        self.start_grace = 1.0
        self.started_at = 0.0
        self.elapsed = 0.0
        self.end = None
        self.started = False
        self.loaded = self._load(path, volume)

    def _load(self, path, volume):
        try:
            pygame.mixer.init()
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            return True
        except pygame.error:
            return False

    def start(self, from_second=0.0):
        self.started_at = from_second
        self.elapsed = from_second
        self.end = None
        if not self.loaded:
            return
        try:
            pygame.mixer.music.play(start=from_second)
            self.started = True
        except pygame.error:
            pass

    def _playing(self):
        try:
            return pygame.mixer.music.get_busy()
        except pygame.error:
            return False

    def update(self, delta_seconds):
        self.elapsed += delta_seconds
        if self.started and self.end is None and self.elapsed > self.started_at + self.start_grace and not self._playing():
            self.end = self.elapsed

    def darkness(self):
        return 0.0 if self.end is None else clamp01((self.elapsed - self.end) / self.fade_time)

    def finished(self):
        return self.darkness() >= 1.0

    def draw_fade(self):
        darkness = self.darkness()
        if darkness <= 0.0:
            return
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT)
        for feature in (GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(feature)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.0, 0.0, 0.0, darkness)
        glRectf(-1.0, -1.0, 1.0, 1.0)
        glPopAttrib()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
