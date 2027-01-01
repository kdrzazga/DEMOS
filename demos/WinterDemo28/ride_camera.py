import math

from lib.winter_demo.scooter_ride import group_middle
from lib.winter_demo.smooth_value import SmoothValue
from lib.winter_demo.vector_math import clamp01, ease


class CameraShot:
    def __init__(self, angle, radius, height, field_of_view):
        self.angle = angle
        self.radius = radius
        self.height = height
        self.field_of_view = field_of_view


class RideCamera:
    def __init__(self, course, hills, rides, jump_hills, santa, christmas_tree):
        self.course = course
        self.hills = hills
        self.rides = rides
        self.jump_hills = jump_hills
        self.santa = santa
        self.christmas_tree = christmas_tree
        self.tree_clearance = christmas_tree.crown_radius + 3.4
        self.detour_reach = 20.0
        self.riding_shots = (CameraShot(215.0, 15.0, 6.5, 55.0), CameraShot(12.0, 12.0, 2.2, 46.0),
                             CameraShot(-75.0, 11.0, 2.0, 40.0), CameraShot(165.0, 11.0, 3.4, 60.0),
                             CameraShot(48.0, 14.0, 4.2, 44.0))
        self.riding_turn_speed = 7.0
        self.riding_shots_with_santa = (CameraShot(205.0, 17.0, 5.5, 52.0), CameraShot(28.0, 18.0, 3.2, 48.0),
                                        CameraShot(-68.0, 15.0, 2.6, 52.0), CameraShot(160.0, 16.0, 3.8, 54.0),
                                        CameraShot(55.0, 16.0, 4.0, 50.0))
        self.focus_towards_santa = 5.0
        self.farewell_shot = CameraShot(180.0, 13.0, 3.0, 54.0)
        self.farewell_time = 7.0
        self.watching_farewell = False
        self.fox_shot = CameraShot(90.0, 9.5, 1.15, 48.0)
        self.fox_turn_quickness = 1.5
        self.watching_fox = False
        self.side_shot = CameraShot(0.0, 6.6, 0.75, 50.0)
        self.side_turn = (62.0, 118.0)
        self.back_shot = CameraShot(180.0, 7.2, 2.5, 48.0)
        self.jump_views = ("side", "side", "back", "back", "back", "side", "back", "side", "side",
                           "side", "back", "back", "side", "back", "back", "side", "back")
        self.jump_lead = 33.0
        self.jump_tail = 11.0
        self.widest_turn = 115.0
        self.kid_clearance = 4.2
        self.rise_over_kid = 2.0
        self.turning_back = False
        self.focus_height = 0.85
        self.flight_follow = 0.65
        self.lowest = 0.6
        self.jump_number = -1
        self.shot_number = 0
        self.jumping = None
        self.shot_time = 0.0
        self.full_turns = 0.0
        opening = self.riding_shots[0]
        self.angle = SmoothValue(opening.angle, 1.0)
        self.radius = SmoothValue(opening.radius, 1.7)
        self.height = SmoothValue(opening.height, 1.7)
        self.field_of_view = SmoothValue(opening.field_of_view, 1.7)
        self.focus_along = SmoothValue(0.0, 2.2)
        self.focus_lane = SmoothValue(0.0, 2.2)
        self.focus_share = SmoothValue(0.0, 2.2)
        self.focus_flight = SmoothValue(0.0, 7.0)
        self.zoom = opening.field_of_view
        self.eye = (0.0, 0.0, 0.0)
        self.target = (0.0, 0.0, 1.0)
        self.update(0.0)

    def watch_fox(self):
        if not self.watching_fox:
            self.watching_fox = True
            self.angle.quickness = self.fox_turn_quickness
            self._change_shot(None)

    def _coming_jump(self):
        if self.watching_fox:
            return None
        for hill in self.jump_hills:
            for ride in self.rides:
                if hill in ride.own_hills:
                    ahead = self.course.gap_ahead(ride.distance, hill.distance)
                    if -self.jump_tail < ahead < self.jump_lead:
                        return hill, ride
        return None

    def _change_shot(self, jump):
        if jump is not None:
            self.jump_number += 1
        elif self.jumping is not None:
            self._pick_riding_shot()
        self.jumping = jump
        self.shot_time = 0.0
        self.turning_back = False
        if jump is not None and self._jump_view() == "side":
            forward_turn = self._turn_to(self._shot().angle)
            self.turning_back = True
            self.turning_back = self._turn_to(self._shot().angle) < forward_turn
        goal = self._shot().angle
        self.full_turns = round((self.angle.value - goal) / 360.0) * 360.0

    def _turn_to(self, angle):
        return abs((angle - self.angle.value + 180.0) % 360.0 - 180.0)

    def _riding_shot(self):
        shots = self.riding_shots_with_santa if self.santa.riding_along() else self.riding_shots
        return shots[self.shot_number % len(shots)]

    def _pick_riding_shot(self):
        for _ in self.riding_shots:
            self.shot_number += 1
            if self._turn_to(self._riding_shot().angle) < self.widest_turn:
                return

    def _farewell(self):
        return self.santa.leaving and self.santa.leaving_for < self.farewell_time

    def _farewell_angle(self, middle):
        distance = middle + self.focus_along.value
        x, z = self.course.spot(distance, self.focus_lane.value)
        towards_santa = math.degrees(math.atan2(self.santa.ride.x - x, self.santa.ride.z - z))
        goal = towards_santa - math.degrees(self.course.heading(distance)) + self.farewell_shot.angle
        return self.angle.value + (goal - self.angle.value + 180.0) % 360.0 - 180.0

    def _jump_view(self):
        return self.jump_views[self.jump_number % len(self.jump_views)]

    def _shot(self):
        if self.watching_fox:
            return self.fox_shot
        if self.jumping is None:
            shot = self._riding_shot()
            return CameraShot(shot.angle + self.riding_turn_speed * self.shot_time, shot.radius, shot.height,
                              shot.field_of_view)
        if self._jump_view() == "back":
            return self.back_shot
        hill, ride = self.jumping
        ahead = self.course.gap_ahead(ride.distance, hill.distance)
        passed = clamp01((self.jump_lead - ahead) / (self.jump_lead + self.jump_tail))
        start, end = reversed(self.side_turn) if self.turning_back else self.side_turn
        turn = start + (end - start) * passed
        side = 1.0 if ride.lane >= 0.0 else -1.0
        return CameraShot(side * turn, self.side_shot.radius, self.side_shot.height, self.side_shot.field_of_view)

    def _follow_focus(self, middle, dt):
        if self.jumping is None:
            along, lane, share, flight = self.focus_towards_santa * self.santa.companionship(), 0.0, 0.0, 0.0
        else:
            ride = self.jumping[1]
            along, lane, share = ride.distance - middle, ride.lane, 1.0
            flight = ride.y - self.hills.land_height(ride.x, ride.z)
        self.focus_along.approach(along, dt)
        self.focus_lane.approach(lane, dt)
        self.focus_share.approach(share, dt)
        self.focus_flight.approach(flight, dt)

    def update(self, dt):
        self.shot_time += dt
        jump = self._coming_jump()
        farewell = self._farewell()
        if jump != self.jumping or farewell != self.watching_farewell:
            self._change_shot(jump)
        self.watching_farewell = farewell
        middle = group_middle(self.rides)
        shot = self.farewell_shot if farewell else self._shot()
        self.angle.approach(self._farewell_angle(middle) if farewell else shot.angle + self.full_turns, dt)
        self.radius.approach(shot.radius, dt)
        self.height.approach(shot.height, dt)
        self.field_of_view.approach(shot.field_of_view, dt)
        self._follow_focus(middle, dt)
        self._look(middle)
        self.zoom = self.field_of_view.value

    def _in_front_of_tree(self, x, z):
        towards_road = self.christmas_tree.towards_road
        sine, cosine = math.sin(towards_road), math.cos(towards_road)
        offset_x, offset_z = x - self.christmas_tree.x, z - self.christmas_tree.z
        in_front = offset_x * sine + offset_z * cosine
        beside = abs(offset_x * cosine - offset_z * sine)
        missing = max(0.0, self.tree_clearance - in_front)
        push = missing * missing / (missing + 1.0) * ease(1.0 - beside / self.detour_reach)
        return x + sine * push, z + cosine * push

    def _look(self, middle):
        focus_distance = middle + self.focus_along.value
        x, z = self.course.spot(focus_distance, self.focus_lane.value)
        flight = self.focus_flight.value * self.focus_share.value * self.flight_follow
        ground = self.hills.land_height(x, z)
        self.target = (x, ground + self.focus_height + flight, z)
        around = self.course.heading(focus_distance) + math.radians(self.angle.value)
        eye_x = x + math.sin(around) * self.radius.value
        eye_z = z + math.cos(around) * self.radius.value
        eye_x, eye_z = self._in_front_of_tree(eye_x, eye_z)
        height = max(self.hills.land_height(eye_x, eye_z) + self.height.value,
                     self.hills.surface_height(eye_x, eye_z) + self.lowest)
        nearest = min(math.hypot(ride.x - eye_x, ride.z - eye_z) for ride in self.rides)
        height += self.rise_over_kid * ease(1.0 - nearest / self.kid_clearance)
        self.eye = (eye_x, height, eye_z)
