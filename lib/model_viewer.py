import math

import pygame
from pygame.locals import DOUBLEBUF, KEYDOWN, K_ESCAPE, OPENGL, QUIT
from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective

from lib.orbit_camera import orbit_point


class ModelViewer:

    def __init__(self, title, width=900, height=700):
        self.title = title
        self.width = width
        self.height = height
        self.frames_per_second = 60
        self.elapsed = 0.0
        self.running = False
        self.field_of_view = 50.0
        self.near_plane = 0.1
        self.far_plane = 100.0
        self.sky_color = (0.36, 0.42, 0.50)
        self.ground_color = (0.62, 0.66, 0.72)
        self.ground_size = None
        self.lit = True
        self.key_light = True
        self.light_position = (0.5, 1.0, 0.6, 0.0)
        self.light_diffuse = (1.0, 0.98, 0.92, 1.0)
        self.light_ambient = (0.35, 0.40, 0.48, 1.0)
        self.scene_ambient = (0.35, 0.40, 0.48, 1.0)
        self.orbit_speed = 0.3
        self.orbit_radius = 5.0
        self.orbit_height = 2.0
        self.look_at = (0.0, 0.0, 0.0)

    def build(self):
        pass

    def update(self, delta_seconds):
        pass

    def draw(self):
        pass

    def on_key(self, key):
        pass

    def camera(self):
        return self.orbit_eye(self.orbit_radius, self.orbit_height), self.look_at

    def orbit_eye(self, radius, height):
        return orbit_point(0.0, 0.0, radius, height, self.elapsed * self.orbit_speed)

    def framing_radius(self, width, depth, margin):
        half_height_angle = math.radians(self.field_of_view / 2.0)
        half_width_tangent = math.tan(half_height_angle) * self.width / self.height
        reach = math.hypot(width, depth) / 2.0
        return reach / half_width_tangent + reach * margin

    def run(self):
        pygame.init()
        pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL)
        pygame.display.set_caption(self.title)
        self._init_gl()
        self.build()
        clock = pygame.time.Clock()
        self.running = True
        while self.running:
            delta_seconds = clock.tick(self.frames_per_second) / 1000.0
            self.elapsed += delta_seconds
            self._handle_events()
            self.update(delta_seconds)
            self._draw_frame()
            pygame.display.flip()
        pygame.quit()

    def _init_gl(self):
        glViewport(0, 0, self.width, self.height)
        glEnable(GL_DEPTH_TEST)
        if self.lit:
            self._init_lighting()
        glClearColor(*self.sky_color, 1.0)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.field_of_view, self.width / self.height, self.near_plane, self.far_plane)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

    def _init_lighting(self):
        glEnable(GL_LIGHTING)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glShadeModel(GL_SMOOTH)
        glEnable(GL_NORMALIZE)
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, self.scene_ambient)
        if self.key_light:
            glEnable(GL_LIGHT0)
            glLightfv(GL_LIGHT0, GL_DIFFUSE, self.light_diffuse)
            glLightfv(GL_LIGHT0, GL_AMBIENT, self.light_ambient)

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                self.running = False
            elif event.type == KEYDOWN:
                self.on_key(event.key)

    def _draw_frame(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        eye, target = self.camera()
        gluLookAt(*eye, *target, 0.0, 1.0, 0.0)
        if self.lit and self.key_light:
            glLightfv(GL_LIGHT0, GL_POSITION, self.light_position)
        if self.ground_size is not None:
            self._draw_ground(self.ground_size)
        self.draw()

    def _draw_ground(self, size):
        glColor3f(*self.ground_color)
        glNormal3f(0.0, 1.0, 0.0)
        glBegin(GL_QUADS)
        glVertex3f(-size, 0.0, -size)
        glVertex3f(-size, 0.0, size)
        glVertex3f(size, 0.0, size)
        glVertex3f(size, 0.0, -size)
        glEnd()
