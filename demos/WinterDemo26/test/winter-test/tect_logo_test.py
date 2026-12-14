import os
import sys
import math
import pygame
from pygame.locals import DOUBLEBUF, OPENGL, QUIT, KEYDOWN, K_ESCAPE, K_1, K_2, K_r
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from demos.WinterDemo26.settings import TectLogoEntrance
from demos.WinterDemo26.tect_logo import TectLogo


class TectLogoTest:
    def __init__(self):
        self.width = 900
        self.height = 700
        self.clock = pygame.time.Clock()
        self.elapsed = 0.0
        self.orbiting = False
        self.entrance = TectLogoEntrance()
        pygame.init()
        pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL)
        pygame.display.set_caption("TECT Logo Test")
        self._init_gl()
        self.logo = TectLogo(0.0, 0.0, 0.0)

    def _init_gl(self):
        glViewport(0, 0, self.width, self.height)
        glEnable(GL_DEPTH_TEST)
        glClearColor(0.07, 0.03, 0.10, 1.0)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(50.0, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)

    def _draw_entrance(self):
        remaining = 1.0 - min(1.0, self.elapsed / self.entrance.spin)
        self.logo.draw(spin=-360.0 * self.entrance.turns * remaining ** 3,
                       growth=min(1.0, self.elapsed / self.entrance.growth))

    def _draw_orbit(self):
        self.logo.draw(spin=math.degrees(self.elapsed * 0.6))

    def run(self):
        running = True
        while running:
            self.elapsed += self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == QUIT:
                    running = False
                elif event.type == KEYDOWN:
                    if event.key == K_ESCAPE:
                        running = False
                    elif event.key in (K_1, K_2, K_r):
                        self.orbiting = event.key == K_2 or (event.key == K_r and self.orbiting)
                        self.elapsed = 0.0
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            gluLookAt(0.0, 0.0, 2.8, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
            if self.orbiting:
                self._draw_orbit()
            else:
                self._draw_entrance()
            pygame.display.flip()
        pygame.quit()


def main():
    print("Press 1 for the entrance spin, 2 for a slow endless turn, R to replay")
    TectLogoTest().run()


if __name__ == "__main__":
    main()
