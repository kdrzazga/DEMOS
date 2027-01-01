import math
import os
import random

from OpenGL.GL import *
from OpenGL.GLU import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh
from lib.modelling.piece_model import PieceModel
from lib.people.snowball import SnowSplash
from lib.winter_demo.vector_math import ease, lerp


class SkyPresent:
    def __init__(self, target, ground_height, flight_time, seed=0):
        self.target = target
        self.ground_height = ground_height
        self.flight_time = flight_time
        self.random_generator = random.Random(seed)
        self.size = 1.0
        self.box_height = 0.34
        self.lid_height = 0.09
        self.inside_color = (0.42, 0.05, 0.08)
        self.lid_flight_time = 1.1
        self.lid_flight_distance = 1.7
        self.lid_flight_height = 1.3
        self.lid_flip = 720.0
        self.rattle_angle = 3.0
        self.rattle_speed = 38.0
        self.rattling = False
        self.lid_direction = None
        self.open_for = 0.0
        self.idle_time = 0.0
        self.box_color = (0.85, 0.12, 0.16)
        self.ribbon_color = (0.98, 0.82, 0.22)
        self.ribbon_light_color = (1.0, 0.94, 0.62)
        self.model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "present.npz")
        self.total_spin = 540.0
        self.wobble_angle = 20.0
        self.wobble_speed = 6.0
        self.sink = 0.05
        self.splash_count = 2
        self.trail_color = (1.0, 0.90, 0.45)
        self.trail_taper = 0.6
        self.trail_fade = 1.5
        self.trail_width = 3.0
        self.trail_spacing = 1.0 / 60.0
        self.sparkle_size = 5.0
        self.sparkle_every = 4
        self.start = None
        self.end = None
        self.position = None
        self.flying_for = 0.0
        self.since_launch = 0.0
        self.landed = False
        self.landed_for = 0.0
        self.trail = []
        self.splashes = []
        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)
        self.box_list = None
        self.lid_list = None
        self.box_ribbon_list = None
        self.lid_ribbon_list = None
        self.bow_list = None
        self.bow_scale = 1.0
        self.ribbon_wrapped = True

    def launched(self):
        return self.start is not None

    def _half_height(self):
        return self.box_height * 0.5 * self.size

    def launch(self, position):
        target_x, target_z = self.target
        self.start = position
        self.end = (target_x, self.ground_height(target_x, target_z) + self._half_height() - self.sink, target_z)
        self.position = position

    def rattle(self):
        self.rattling = True

    def open(self, lid_direction):
        self.rattling = False
        self.lid_direction = lid_direction

    def opened(self):
        return self.lid_direction is not None

    def mouth(self):
        return self.end[0], self.end[1] + self._half_height(), self.end[2]

    def _progress(self):
        return ease(self.flying_for / self.flight_time)

    def update(self, dt):
        for splash in self.splashes:
            splash.update(dt)
        self.splashes = [splash for splash in self.splashes if not splash.finished()]
        if not self.launched():
            return
        self.since_launch += dt
        if self.landed:
            self.landed_for += dt
            self.idle_time += dt
            if self.opened():
                self.open_for += dt
            if self.landed_for >= self.trail_fade:
                self.trail = []
            return
        self.flying_for = min(self.flight_time, self.flying_for + dt)
        self.position = lerp(self.start, self.end, self._progress())
        if not self.trail or self.since_launch - self.trail[-1][0] >= self.trail_spacing:
            self.trail.append((self.since_launch, self.position))
        if self.flying_for >= self.flight_time:
            self.landed = True
            ground = (self.end[0], self.end[1] - self._half_height(), self.end[2])
            for _ in range(self.splash_count):
                self.splashes.append(SnowSplash(ground, self.random_generator, self.quadric))

    def prepare(self):
        if self.box_list is None:
            model = PieceModel(self.model_path)
            colors = {"paper": self.box_color, "inside": self.inside_color, "ribbon": self.ribbon_color,
                      "ribbon_light": self.ribbon_light_color}
            self.box_list = compile_mesh(*model.part("box", colors))
            self.lid_list = compile_mesh(*model.part("lid", colors))
            self.box_ribbon_list = compile_mesh(*model.part("box_ribbon", colors))
            self.lid_ribbon_list = compile_mesh(*model.part("lid_ribbon", colors))
            self.bow_list = compile_mesh(*model.part("bow", colors))

    def _draw_bow(self):
        if self.bow_scale <= 0.0:
            return
        glPushMatrix()
        glTranslatef(0.0, self.lid_height * 0.5, 0.0)
        glScalef(self.bow_scale, self.bow_scale, self.bow_scale)
        glTranslatef(0.0, -self.lid_height * 0.5, 0.0)
        draw_mesh(self.bow_list)
        glPopMatrix()

    def _place_flying_lid(self):
        flight = min(1.0, self.open_for / self.lid_flight_time)
        direction_x, direction_z = self.lid_direction
        x = self.end[0] + direction_x * self.lid_flight_distance * flight
        z = self.end[2] + direction_z * self.lid_flight_distance * flight
        start_y = self.end[1] + (self.box_height - self.lid_height) * 0.5 * self.size
        rest_y = self.ground_height(x, z) + self.lid_height * 0.5 * self.size
        y = start_y + (rest_y - start_y) * flight + 4.0 * self.lid_flight_height * flight * (1.0 - flight)
        glTranslatef(x, y, z)
        glRotatef(self.lid_flip * flight, direction_z, 0.0, -direction_x)
        glScalef(self.size, self.size, self.size)

    def _draw_present(self):
        progress = self._progress()
        glPushMatrix()
        glTranslatef(*self.position)
        glRotatef(self.total_spin * progress, 0.0, 1.0, 0.0)
        wobble = self.wobble_angle * (1.0 - progress) * math.sin(self.wobble_speed * self.flying_for)
        glRotatef(wobble, 1.0, 0.0, 0.0)
        glScalef(self.size, self.size, self.size)
        draw_mesh(self.box_list)
        if self.ribbon_wrapped:
            draw_mesh(self.box_ribbon_list)
        if not self.opened():
            glTranslatef(0.0, (self.box_height - self.lid_height) * 0.5, 0.0)
            if self.rattling:
                glRotatef(self.rattle_angle * math.sin(self.rattle_speed * self.idle_time), 0.0, 0.0, 1.0)
            draw_mesh(self.lid_list)
            if self.ribbon_wrapped:
                draw_mesh(self.lid_ribbon_list)
            self._draw_bow()
        glPopMatrix()
        if self.opened():
            glPushMatrix()
            self._place_flying_lid()
            draw_mesh(self.lid_list)
            glPopMatrix()

    def _trail_alpha(self, born):
        taper = 1.0 - self.trail_taper * min(1.0, (self.since_launch - born) / self.flight_time)
        return taper * max(0.0, 1.0 - self.landed_for / self.trail_fade)

    def _draw_trail(self):
        if len(self.trail) < 2:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_DEPTH_BUFFER_BIT | GL_LINE_BIT | GL_POINT_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glLineWidth(self.trail_width)
        glBegin(GL_LINE_STRIP)
        for born, point in self.trail:
            glColor4f(*self.trail_color, self._trail_alpha(born) * 0.8)
            glVertex3f(*point)
        glEnd()
        glPointSize(self.sparkle_size)
        glBegin(GL_POINTS)
        for born, point in self.trail[::self.sparkle_every]:
            glColor4f(1.0, 1.0, 1.0, self._trail_alpha(born))
            glVertex3f(*point)
        glEnd()
        glPopAttrib()

    def draw(self):
        for splash in self.splashes:
            splash.draw()
        if not self.launched():
            return
        self.prepare()
        self._draw_present()
        self._draw_trail()
