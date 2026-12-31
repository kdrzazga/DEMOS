import math

from OpenGL.GL import *

from lib.winter_demo.vector_math import clamp01, cross, dot, ease, lerp, unit


class PulledRibbon:
    def __init__(self, present, ground_height):
        self.present = present
        self.size = present.size
        self.ground_height = ground_height
        self.grab_time = 0.3
        self.untie_time = 0.6
        self.slide_start = 0.8
        self.slide_time = 0.85
        self.knot_lift = 0.03 * self.size
        self.half_width = 0.032 * self.size
        self.arm_half_width = 0.036 * self.size
        self.surface_gap = 0.006 * self.size
        self.point_count = 18
        self.bow_length = 0.45 * self.size
        self.shortest_length = 0.12 * self.size
        self.gravity = 9.0
        self.drag = 4.0
        self.simulation_step = 1.0 / 120.0
        self.tightening_rounds = 14
        self.box_half_size = 0.23 * self.size
        self.box_half_height = present.box_height * 0.5 * self.size
        self.light_direction = (0.39, 0.79, 0.47)
        self.color = present.ribbon_color
        self.light_color = present.ribbon_light_color
        self.points = []
        self.previous_points = []
        self.pulled_for = 0.0
        self.unspent_time = 0.0
        self.arm_path = self._lay_arm_path()
        self.arm_length = sum(math.dist(start, end) for start, end in zip(self.arm_path, self.arm_path[1:]))

    def _lay_arm_path(self):
        lid_top = self.box_half_height + self.surface_gap
        lid_edge = self.box_half_size - 0.006 * self.size + self.surface_gap
        box_edge = 0.21 * self.size + self.surface_gap
        lid_bottom = self.box_half_height - self.present.lid_height * self.size
        return ((0.0, lid_top), (lid_edge, lid_top), (lid_edge, lid_bottom), (box_edge, lid_bottom),
                (box_edge, -self.box_half_height))

    def duration(self):
        return self.slide_start + self.slide_time

    def _untied(self):
        return ease((self.pulled_for - self.grab_time) / self.untie_time)

    def _slid(self):
        return ease((self.pulled_for - self.slide_start) / self.slide_time)

    def loose(self):
        return self.pulled_for >= self.duration()

    def _knot(self):
        x, y, z = self.present.end
        return x, y + self.box_half_height + self.knot_lift, z

    def _length(self, hand):
        length = self.shortest_length + self.bow_length * self._untied() + self.arm_length * self._slid()
        return length if self.loose() else max(length, math.dist(hand, self._knot()))

    def update(self, pulled_for, hand, dt):
        self.pulled_for = pulled_for
        self.present.bow_scale = 1.0 - self._untied()
        self.present.ribbon_wrapped = self._slid() <= 0.0
        if pulled_for < self.grab_time:
            return
        if not self.points:
            self.points = [lerp(hand, self._knot(), index / (self.point_count - 1)) for index in range(self.point_count)]
            self.previous_points = list(self.points)
        self.unspent_time = min(self.unspent_time + dt, 0.1)
        while self.unspent_time >= self.simulation_step:
            self.unspent_time -= self.simulation_step
            self._simulate(hand)
        self.points[0] = hand

    def _simulate(self, hand):
        step = self.simulation_step
        kept_speed = 1.0 - self.drag * step
        fall = self.gravity * step * step
        moved = [tuple(now + (now - before) * kept_speed - (fall if axis == 1 else 0.0)
                       for axis, (now, before) in enumerate(zip(point, previous)))
                 for point, previous in zip(self.points, self.previous_points)]
        self.previous_points = self.points
        spacing = self._length(hand) / (self.point_count - 1)
        for _ in range(self.tightening_rounds):
            moved[0] = hand
            if not self.loose():
                moved[-1] = self._knot()
            for index in range(self.point_count - 1):
                start, end = moved[index], moved[index + 1]
                distance = max(math.dist(start, end), 1e-6)
                share = (distance - spacing) / distance * 0.5
                moved[index] = lerp(start, end, share)
                moved[index + 1] = lerp(end, start, share)
        self.points = [self._above_surfaces(point) for point in moved]

    def _above_surfaces(self, point):
        x, y, z = point
        lowest = self.ground_height(x, z) + 0.015
        center_x, center_y, center_z = self.present.end
        if max(abs(x - center_x), abs(z - center_z)) < self.box_half_size:
            lowest = max(lowest, center_y + self.box_half_height + self.surface_gap)
        return x, max(y, lowest), z

    def _draw_band(self, points, across, half_width):
        glBegin(GL_QUAD_STRIP)
        for index, point in enumerate(points):
            along = tuple(end - start for start, end in zip(points[max(index - 1, 0)],
                                                            points[min(index + 1, len(points) - 1)]))
            normal = cross(along, across)
            if math.hypot(*normal) < 1e-6:
                normal = self.light_direction
            normal = unit(normal)
            if dot(normal, self.light_direction) < 0.0:
                normal = tuple(-part for part in normal)
            glNormal3f(*normal)
            for side, color in ((-1.0, self.color), (1.0, self.light_color)):
                glColor3f(*color)
                glVertex3f(*(place + part * side * half_width for place, part in zip(point, across)))
        glEnd()

    def _draw_streamer(self):
        start, end = self.points[0], self.points[-1]
        run_x, run_z = end[0] - start[0], end[2] - start[2]
        run = math.hypot(run_x, run_z)
        across = (-run_z / run, 0.0, run_x / run) if run > 0.03 else (0.7, 0.0, 0.7)
        self._draw_band(self.points, across, self.half_width)

    def _draw_arms(self):
        left = self.arm_length * (1.0 - self._slid())
        path = [self.arm_path[0]]
        for start, end in zip(self.arm_path, self.arm_path[1:]):
            reach = math.dist(start, end)
            share = clamp01(left / reach)
            path.append(tuple(first + (last - first) * share for first, last in zip(start, end)))
            left -= reach
            if left <= 0.0:
                break
        x, y, z = self.present.end
        for direction_x, direction_z in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
            points = [(x + direction_x * out, y + height, z + direction_z * out) for out, height in path]
            self._draw_band(points, (direction_z, 0.0, direction_x), self.arm_half_width)

    def draw(self):
        if not self.points:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT)
        glDisable(GL_CULL_FACE)
        self._draw_streamer()
        if 0.0 < self._slid() < 1.0:
            self._draw_arms()
        glPopAttrib()
