import math
import random

from OpenGL.GL import *
from OpenGL.GLU import *

from lib.people.snowball import SnowSplash
from lib.winter_demo.vector_math import ease, lerp


def draw_box(half_x, half_y, half_z):
    faces = (((1.0, 0.0, 0.0), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))),
             ((-1.0, 0.0, 0.0), ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1))),
             ((0.0, 1.0, 0.0), ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1))),
             ((0.0, -1.0, 0.0), ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1))),
             ((0.0, 0.0, 1.0), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))),
             ((0.0, 0.0, -1.0), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))))
    glBegin(GL_QUADS)
    for normal, corners in faces:
        glNormal3f(*normal)
        for corner_x, corner_y, corner_z in corners:
            glVertex3f(corner_x * half_x, corner_y * half_y, corner_z * half_z)
    glEnd()


class SkyPresent:
    def __init__(self, target, ground_height, flight_time, seed=0):
        self.target = target
        self.ground_height = ground_height
        self.flight_time = flight_time
        self.random_generator = random.Random(seed)
        self.box_size = 0.42
        self.box_height = 0.34
        self.ribbon_width = 0.07
        self.ribbon_lift = 0.006
        self.bow_radius = 0.07
        self.lid_height = 0.09
        self.lid_overhang = 0.012
        self.wall_thickness = 0.014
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

    def launched(self):
        return self.start is not None

    def launch(self, position):
        target_x, target_z = self.target
        self.start = position
        self.end = (target_x, self.ground_height(target_x, target_z) + self.box_height * 0.5 - self.sink, target_z)
        self.position = position

    def rattle(self):
        self.rattling = True

    def open(self, lid_direction):
        self.rattling = False
        self.lid_direction = lid_direction

    def opened(self):
        return self.lid_direction is not None

    def mouth(self):
        return self.end[0], self.end[1] + self.box_height * 0.5, self.end[2]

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
            ground = (self.end[0], self.end[1] - self.box_height * 0.5, self.end[2])
            for _ in range(self.splash_count):
                self.splashes.append(SnowSplash(ground, self.random_generator, self.quadric))

    def _draw_bow(self):
        for loop_angle in (-35.0, 35.0, 145.0, 215.0):
            glPushMatrix()
            glRotatef(loop_angle, 0.0, 1.0, 0.0)
            glTranslatef(self.bow_radius * 0.8, self.bow_radius * 0.45, 0.0)
            glScalef(1.0, 0.6, 0.45)
            gluSphere(self.quadric, self.bow_radius, 10, 8)
            glPopMatrix()
        glPushMatrix()
        glTranslatef(0.0, self.bow_radius * 0.3, 0.0)
        gluSphere(self.quadric, self.bow_radius * 0.5, 10, 8)
        glPopMatrix()

    def _recorded(self, draw_part):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        draw_part()
        glEndList()
        return display_list

    def _slab(self, center, half_x, half_y, half_z):
        glPushMatrix()
        glTranslatef(*center)
        draw_box(half_x, half_y, half_z)
        glPopMatrix()

    def _draw_open_box(self):
        half_size = self.box_size * 0.5
        half_height = (self.box_height - self.lid_height * 0.5) * 0.5
        middle = half_height - self.box_height * 0.5
        half_wall = self.wall_thickness * 0.5
        half_ribbon = self.ribbon_width * 0.5
        lift = self.ribbon_lift
        for axis_x, axis_z in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
            along_x = half_wall if axis_x else half_size
            along_z = half_wall if axis_z else half_size
            glColor3f(*self.box_color)
            self._slab((axis_x * (half_size - half_wall), middle, axis_z * (half_size - half_wall)),
                       along_x, half_height, along_z)
            glColor3f(*self.inside_color)
            inner = half_size - self.wall_thickness - half_wall * 0.5
            self._slab((axis_x * inner, middle - lift, axis_z * inner), half_wall * 0.5 if axis_x else inner,
                       half_height - lift, half_wall * 0.5 if axis_z else inner)
            glColor3f(*self.ribbon_color)
            self._slab((axis_x * half_size, middle, axis_z * half_size), lift if axis_x else half_ribbon,
                       half_height, lift if axis_z else half_ribbon)
        glColor3f(*self.inside_color)
        self._slab((0.0, half_wall - self.box_height * 0.5, 0.0), half_size - lift, half_wall, half_size - lift)

    def _draw_lid(self):
        half_size = self.box_size * 0.5 + self.lid_overhang
        half_height = self.lid_height * 0.5
        half_ribbon = self.ribbon_width * 0.5
        lift = self.ribbon_lift
        glColor3f(*self.box_color)
        draw_box(half_size, half_height, half_size)
        glColor3f(*self.ribbon_color)
        draw_box(half_ribbon, half_height + lift, half_size + lift)
        draw_box(half_size + lift, half_height + lift, half_ribbon)
        glPushMatrix()
        glTranslatef(0.0, half_height, 0.0)
        self._draw_bow()
        glPopMatrix()

    def prepare(self):
        if self.box_list is None:
            self.box_list = self._recorded(self._draw_open_box)
            self.lid_list = self._recorded(self._draw_lid)

    def _place_flying_lid(self):
        flight = min(1.0, self.open_for / self.lid_flight_time)
        direction_x, direction_z = self.lid_direction
        x = self.end[0] + direction_x * self.lid_flight_distance * flight
        z = self.end[2] + direction_z * self.lid_flight_distance * flight
        start_y = self.end[1] + (self.box_height - self.lid_height) * 0.5
        rest_y = self.ground_height(x, z) + self.lid_height * 0.5
        y = start_y + (rest_y - start_y) * flight + 4.0 * self.lid_flight_height * flight * (1.0 - flight)
        glTranslatef(x, y, z)
        glRotatef(self.lid_flip * flight, direction_z, 0.0, -direction_x)

    def _draw_present(self):
        progress = self._progress()
        glPushMatrix()
        glTranslatef(*self.position)
        glRotatef(self.total_spin * progress, 0.0, 1.0, 0.0)
        wobble = self.wobble_angle * (1.0 - progress) * math.sin(self.wobble_speed * self.flying_for)
        glRotatef(wobble, 1.0, 0.0, 0.0)
        glCallList(self.box_list)
        if not self.opened():
            glTranslatef(0.0, (self.box_height - self.lid_height) * 0.5, 0.0)
            if self.rattling:
                glRotatef(self.rattle_angle * math.sin(self.rattle_speed * self.idle_time), 0.0, 0.0, 1.0)
            glCallList(self.lid_list)
        glPopMatrix()
        if self.opened():
            glPushMatrix()
            self._place_flying_lid()
            glCallList(self.lid_list)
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
