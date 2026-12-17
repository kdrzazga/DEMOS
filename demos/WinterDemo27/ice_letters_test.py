import math
import os
import sys
import pygame
from pygame.locals import DOUBLEBUF, OPENGL, QUIT, KEYDOWN, K_ESCAPE
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from demos.WinterDemo27.ice_letters import IceLetter
from demos.WinterDemo27.stomped_caption import StompedCaption


class IceLettersTest:
    def __init__(self, width=1100, height=700):
        self.width = width
        self.height = height
        self.clock = pygame.time.Clock()
        self.elapsed = 0.0
        self.sky_color = (0.36, 0.42, 0.50)
        self.ground_color = (0.86, 0.90, 0.95)
        self.orbit_speed = 0.2
        self.orbit_radius = 9.0
        self.orbit_height = 6.5
        pygame.init()
        pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL)
        pygame.display.set_caption("Ice Letters Test")
        self._init_gl()
        self.caption = StompedCaption(0.0, 0.0)
        self.placed_letters = []
        for row_index, row in enumerate(self.caption.rows):
            center_z = self.caption.row_baseline(row_index) - self.caption.letter_height * 0.5
            for letter_index, character in enumerate(row):
                center_x = (self.caption.row_left(row_index) + letter_index
                            * (self.caption.letter_width + self.caption.letter_gap) + self.caption.letter_width * 0.5)
                letter = IceLetter(character, self.caption.font, self.caption.letter_width,
                                   self.caption.letter_height, seed=len(self.placed_letters) + 1)
                self.placed_letters.append((center_x, center_z, letter))

    def _init_gl(self):
        glViewport(0, 0, self.width, self.height)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glShadeModel(GL_SMOOTH)
        glEnable(GL_NORMALIZE)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (1.0, 0.98, 0.92, 1.0))
        glLightfv(GL_LIGHT0, GL_SPECULAR, (1.0, 1.0, 1.0, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.35, 0.40, 0.48, 1.0))
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.35, 0.40, 0.48, 1.0))
        glClearColor(self.sky_color[0], self.sky_color[1], self.sky_color[2], 1.0)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(50.0, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

    def _draw_ground(self):
        glColor3f(*self.ground_color)
        glNormal3f(0.0, 1.0, 0.0)
        glBegin(GL_QUADS)
        size = 14.0
        glVertex3f(-size, 0.0, -size)
        glVertex3f(-size, 0.0, size)
        glVertex3f(size, 0.0, size)
        glVertex3f(size, 0.0, -size)
        glEnd()

    def run(self):
        running = True
        while running:
            self.elapsed += self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == QUIT:
                    running = False
                elif event.type == KEYDOWN and event.key == K_ESCAPE:
                    running = False
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            orbit = self.elapsed * self.orbit_speed
            gluLookAt(math.sin(orbit) * self.orbit_radius, self.orbit_height, math.cos(orbit) * self.orbit_radius,
                      0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
            glLightfv(GL_LIGHT0, GL_POSITION, (0.5, 1.0, 0.6, 0.0))
            self._draw_ground()
            for center_x, center_z, letter in self.placed_letters:
                glPushMatrix()
                glTranslatef(center_x, 0.0, center_z)
                letter.draw()
                glPopMatrix()
            pygame.display.flip()
        pygame.quit()


def main():
    IceLettersTest().run()


if __name__ == "__main__":
    main()
