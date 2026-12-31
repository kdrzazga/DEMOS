import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pygame
from OpenGL.GL import *

from demos.retro_glasses.c64_animation import C64Animation
from lib.demo_viewer import DemoViewer


class C64AnimationViewer(DemoViewer):
    def __init__(self):
        super().__init__(1280, 800, "C64Animation test")

    def setup(self):
        self.background = (0.0, 0.0, 0.0, 1.0)
        self.animation = C64Animation()

    @property
    def screen(self):
        return self.animation.c64screen

    def on_key(self, key):
        if key == pygame.K_r:
            self.screen.restart_typing()

    def quad_half_size(self):
        window_aspect = self.width / self.height
        if self.screen.aspect > window_aspect:
            return 1.0, window_aspect / self.screen.aspect
        return self.screen.aspect / window_aspect, 1.0

    def draw(self):
        glClearColor(*self.background)
        glClear(GL_COLOR_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(-1.0, 1.0, -1.0, 1.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        self.screen.refresh()
        half_width, half_height = self.quad_half_size()
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.screen.texture_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 1.0)
        glVertex2f(-half_width, -half_height)
        glTexCoord2f(1.0, 1.0)
        glVertex2f(half_width, -half_height)
        glTexCoord2f(1.0, 0.0)
        glVertex2f(half_width, half_height)
        glTexCoord2f(0.0, 0.0)
        glVertex2f(-half_width, half_height)
        glEnd()
        glDisable(GL_TEXTURE_2D)

    def step(self):
        self.screen.update(self.delta_seconds)
        self.draw()


if __name__ == "__main__":
    C64AnimationViewer().run()
