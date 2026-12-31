import math

from lib.winter_demo.scooter_ride import group_middle
from lib.winter_demo.vector_math import ease, lerp


def looking_angles(start, end):
    x, y, z = (goal - place for place, goal in zip(start, end))
    return math.atan2(x, z), math.atan2(y, math.hypot(x, z))


def shortest_turn(start, end):
    return (end - start + math.pi) % math.tau - math.pi


def turned(angles, goal, yaw_gap, share):
    return angles[0] + yaw_gap * share, angles[1] + (goal[1] - angles[1]) * share


class BombVisit:
    def __init__(self, course, hills, rides, christmas_tree, tree_distance):
        self.course = course
        self.hills = hills
        self.rides = rides
        self.christmas_tree = christmas_tree
        self.leaving_before = 74.0
        self.flight_time = 3.5
        self.flight_rise = 3.0
        self.watching_time = 2.0
        self.circling_time = 2.8
        self.circling_early = 5.0
        self.circling_angle = math.radians(108.0)
        self.chase_time = 3.8
        self.chase_rise = 1.2
        self.passed_by = 1.5
        self.turning_time = 0.8
        self.viewing_distance = 1.35
        self.viewing_height = 0.12
        self.field_of_view = 44.0
        self.sway_across = 0.32
        self.sway_up = 0.13
        self.sway_speeds = (1.25, 0.9)
        self.leaving_distance = tree_distance - self.leaving_before
        self.away_for = 0.0
        self.circling_for = 0.0
        self.watching_for = 0.0
        self.chasing_for = 0.0
        self.state = "waiting"
        self.last_bomb_view = (0.0, 0.0)
        self.bomb_center = christmas_tree.close_up_bomb.center()
        self.first_view = math.atan2(*christmas_tree.approach)
        self.turning_side = math.copysign(1.0, shortest_turn(self.first_view, christmas_tree.towards_road))
        self.eye_distance = course.nearest_distance(*self._resting_eye()[::2])

    def _view_direction(self):
        circled = self.circling_angle * ease(self.circling_for / self.circling_time)
        angle = self.first_view + self.turning_side * circled
        return math.sin(angle), math.cos(angle)

    def _resting_eye(self):
        x, y, z = self.bomb_center
        across, along = self._view_direction()
        return x + across * self.viewing_distance, y + self.viewing_height, z + along * self.viewing_distance

    def _swaying_eye(self):
        x, y, z = self._resting_eye()
        out_x, out_z = self._view_direction()
        settled = ease(self.away_for / self.flight_time)
        across = self.sway_across * settled * math.sin(self.away_for * self.sway_speeds[0])
        up = self.sway_up * settled * math.sin(self.away_for * self.sway_speeds[1])
        return x + out_z * across, y + up, z - out_x * across

    def visiting(self):
        return self.state in ("visiting", "chasing")

    def _all_passed(self):
        return min(ride.distance for ride in self.rides) > self.eye_distance + self.passed_by

    def _advance(self, dt):
        if self.state == "waiting" and group_middle(self.rides) >= self.leaving_distance:
            self.state = "visiting"
        if not self.visiting():
            return
        self.away_for += dt
        if group_middle(self.rides) > self.eye_distance - self.circling_early:
            self.circling_for += dt
        if self.state == "visiting" and self._all_passed():
            self.watching_for += dt
            if self.watching_for >= self.watching_time:
                self.state = "chasing"
        if self.state == "chasing":
            self.chasing_for += dt
            if self.chasing_for >= self.chase_time:
                self.state = "finished"

    def update(self, dt, camera):
        self._advance(dt)
        self.christmas_tree.show_close_up(self.visiting())
        if not self.visiting():
            return
        going = self.away_for / self.flight_time
        returning = self.chasing_for / self.chase_time
        share = ease(going) * (1.0 - ease(returning))
        eye = lerp(camera.eye, self._swaying_eye(), share)
        rise = (self.flight_rise * math.sin(math.pi * min(1.0, going)) ** 2
                + self.chase_rise * math.sin(math.pi * min(1.0, returning)) ** 2)
        eye = (eye[0], max(eye[1] + rise, self.hills.surface_height(eye[0], eye[2]) + camera.lowest), eye[2])
        towards_bomb = looking_angles(eye, self.bomb_center)
        if self.state == "visiting":
            self.last_bomb_view = towards_bomb
        if self.state == "visiting":
            riding_view = looking_angles(camera.eye, camera.target)
            yaw, pitch = turned(riding_view, towards_bomb, shortest_turn(riding_view[0], towards_bomb[0]),
                                ease(going * 1.25))
        else:
            towards_kids = looking_angles(eye, camera.target)
            half_turn = self.turning_side * ((towards_kids[0] - self.last_bomb_view[0]) * self.turning_side % math.tau)
            yaw, pitch = turned(self.last_bomb_view, towards_kids, half_turn, ease(self.chasing_for / self.turning_time))
        camera.eye = eye
        camera.target = (eye[0] + math.sin(yaw) * math.cos(pitch) * 10.0, eye[1] + math.sin(pitch) * 10.0,
                         eye[2] + math.cos(yaw) * math.cos(pitch) * 10.0)
        camera.zoom += (self.field_of_view - camera.zoom) * share
