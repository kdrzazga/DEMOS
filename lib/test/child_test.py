import math
import os
import sys
import pygame
from pygame.locals import DOUBLEBUF, OPENGL, QUIT, KEYDOWN, K_ESCAPE
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.people.child import Child
from lib.people.child_pose import release_pose, scooping_snow_pose, standing_pose, wind_up_pose


class ChildTest:
    def __init__(self, width=900, height=700):
        self.width = width
        self.height = height
        self.clock = pygame.time.Clock()
        self.elapsed = 0.0
        self.sky_color = (0.36, 0.42, 0.50)
        self.ground_color = (0.82, 0.86, 0.92)
        self.pose_hold = 1.2
        self.pose_blend = 0.6
        self.pose_cycle = (standing_pose(), scooping_snow_pose(), standing_pose(),
                           wind_up_pose("right"), release_pose("right"))
        pygame.init()
        pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL)
        pygame.display.set_caption("Child Test")
        self._init_gl()
        self.children = (Child(-1.1, 0.0, 0.0, coat_color=(0.80, 0.16, 0.14), trouser_color=(0.16, 0.22, 0.45),
                               cap_color=(0.95, 0.80, 0.20), mitten_color=(0.20, 0.55, 0.25), build=0.8, seed=1),
                         Child(0.0, 0.0, 0.0, coat_color=(0.18, 0.42, 0.78), trouser_color=(0.25, 0.25, 0.28),
                               cap_color=(0.85, 0.20, 0.45), mitten_color=(0.90, 0.85, 0.30), build=1.0, seed=2),
                         Child(1.1, 0.0, 0.0, coat_color=(0.25, 0.60, 0.30), trouser_color=(0.45, 0.20, 0.18),
                               cap_color=(0.20, 0.30, 0.70), mitten_color=(0.85, 0.30, 0.15), build=1.35,
                               size=1.1, seed=3))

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
        size = 12.0
        glVertex3f(-size, 0.0, -size)
        glVertex3f(-size, 0.0, size)
        glVertex3f(size, 0.0, size)
        glVertex3f(size, 0.0, -size)
        glEnd()

    def _current_pose(self):
        step_length = self.pose_hold + self.pose_blend
        step_index = int(self.elapsed / step_length)
        within_step = self.elapsed - step_index * step_length
        current = self.pose_cycle[step_index % len(self.pose_cycle)]
        following = self.pose_cycle[(step_index + 1) % len(self.pose_cycle)]
        progress = max(0.0, (within_step - self.pose_hold) / self.pose_blend)
        return current.blend(following, progress * progress * (3.0 - 2.0 * progress))

    def run(self):
        running = True
        while running:
            delta_seconds = self.clock.tick(60) / 1000.0
            self.elapsed += delta_seconds
            for event in pygame.event.get():
                if event.type == QUIT:
                    running = False
                elif event.type == KEYDOWN and event.key == K_ESCAPE:
                    running = False
            pose = self._current_pose()
            for child in self.children:
                child.pose = pose
                child.update(delta_seconds)
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            orbit = self.elapsed * 0.25
            gluLookAt(math.sin(orbit) * 4.0, 1.4, math.cos(orbit) * 4.0, 0.0, 0.6, 0.0, 0.0, 1.0, 0.0)
            glLightfv(GL_LIGHT0, GL_POSITION, (0.5, 1.0, 0.6, 0.0))
            self._draw_ground()
            for child in self.children:
                child.draw()
            pygame.display.flip()
        pygame.quit()


def main():
    ChildTest().run()


if __name__ == "__main__":
    main()
