import math

from demos.retro_neons.flight import FlightCamera, FlightPath
from lib.vector3 import Vector3


class ScreenView:

    def __init__(self, corners, normal):
        bottom_left, bottom_right, top_right, top_left = corners
        self.center = (bottom_left + top_right) * 0.5
        self.normal = normal
        self.width = (bottom_right - bottom_left).length()
        self.height = (top_left - bottom_left).length()
        self.across = (bottom_right - bottom_left).normalized()
        self.upward = (top_left - bottom_left).normalized()

    def distance_filling(self, share_of_view, field_of_view, view_aspect):
        half_view = math.tan(math.radians(field_of_view / 2.0))
        distance_fitting_height = self.height / 2.0 / half_view
        distance_fitting_width = self.width / 2.0 / (half_view * view_aspect)
        return max(distance_fitting_height, distance_fitting_width) / share_of_view

    def is_hidden_by(self, obstacle_point, eye, margin):
        toward_screen = (self.center - eye).dot(self.normal)
        toward_obstacle = (obstacle_point - eye).dot(self.normal)
        if toward_obstacle >= 0.0 or toward_obstacle <= toward_screen:
            return False
        on_screen_plane = eye + (obstacle_point - eye) * (toward_screen / toward_obstacle)
        from_center = on_screen_plane - self.center
        return (abs(from_center.dot(self.across)) < self.width / 2.0 + margin
                and abs(from_center.dot(self.upward)) < self.height / 2.0 + margin)


class LampObstacles:

    def __init__(self, street_lamps):
        self.sample_spacing = 0.5
        self.points = []
        for base, arm_direction in street_lamps.lamps:
            pole_top = base + Vector3(0.0, street_lamps.pole_height, 0.0)
            self.points.extend(self._points_between(base, pole_top))
            self.points.extend(self._points_between(pole_top, pole_top + arm_direction * street_lamps.arm_reach))

    def _points_between(self, start, end):
        step_count = max(1, math.ceil((end - start).length() / self.sample_spacing))
        return [start + (end - start) * (step / step_count) for step in range(step_count + 1)]

    def nearest_point_to(self, position):
        return min(self.points, key=lambda point: (point - position).length())

    def distance_to(self, position):
        return (self.nearest_point_to(position) - position).length()

    def hide(self, view, eye, margin):
        return any(view.is_hidden_by(point, eye, margin) for point in self.points)


class TourKey:

    def __init__(self, seconds, eye, target):
        self.seconds = seconds
        self.eye = eye
        self.target = target

    def values(self):
        return (*self.eye, *self.target)


class LampDodgingFlight:

    def __init__(self, lamp_obstacles, field_of_view, view_aspect):
        self.lamp_obstacles = lamp_obstacles
        self.field_of_view = field_of_view
        self.view_aspect = view_aspect
        self.holds_final_view = False
        self.viewpoint_lamp_clearance = 2.5
        self.screen_edge_lamp_margin = 0.8
        self.viewpoint_rise_step = 0.5
        self.viewpoint_highest_rise = 14.0
        self.viewpoint_side_step = 0.75
        self.viewpoint_widest_side_step = 8.0
        self.flight_lamp_clearance = 1.8
        self.flight_check_step_seconds = 0.1
        self.detour_overshoot = 0.6
        self.most_detours = 16
        self.closest_detour_to_key_seconds = 0.35
        self.keys = []
        self.path = None

    def _plan_through(self, keys):
        self.keys = keys
        self.path = FlightPath(keys)
        self._bend_flight_around_lamps()

    def _key(self, seconds, view, share_of_view):
        distance = view.distance_filling(share_of_view, self.field_of_view, self.view_aspect)
        return TourKey(seconds, self._viewpoint_clear_of_lamps(view, distance), view.center)

    def _viewpoint_clear_of_lamps(self, view, distance):
        straight_ahead = view.center + view.normal * distance
        best_viewpoint = straight_ahead
        smallest_shift = None
        for rise in self._steps_up_to(self.viewpoint_highest_rise, self.viewpoint_rise_step):
            for side_shift in self._steps_either_way(self.viewpoint_widest_side_step, self.viewpoint_side_step):
                shift = rise + abs(side_shift)
                if smallest_shift is not None and shift >= smallest_shift:
                    continue
                shifted = straight_ahead + Vector3(0.0, rise, 0.0) + view.across * side_shift
                viewpoint = view.center + (shifted - view.center).normalized() * distance
                if self._viewpoint_is_clear(view, viewpoint):
                    best_viewpoint = viewpoint
                    smallest_shift = shift
        return best_viewpoint

    def _viewpoint_is_clear(self, view, viewpoint):
        return (self.lamp_obstacles.distance_to(viewpoint) >= self.viewpoint_lamp_clearance
                and not self.lamp_obstacles.hide(view, viewpoint, self.screen_edge_lamp_margin))

    @staticmethod
    def _steps_up_to(limit, step):
        return [index * step for index in range(int(limit / step) + 1)]

    def _steps_either_way(self, limit, step):
        one_way = self._steps_up_to(limit, step)
        return one_way + [-shift for shift in one_way[1:]]

    def _bend_flight_around_lamps(self):
        for _ in range(self.most_detours):
            detour = self._first_detour_needed()
            if detour is None:
                return
            self.keys.append(detour)
            self.keys.sort(key=lambda key: key.seconds)
            self.path = FlightPath(self.keys)

    def _first_detour_needed(self):
        key_times = [key.seconds for key in self.keys]
        step_count = int(self.duration / self.flight_check_step_seconds)
        for step in range(1, step_count):
            seconds = step * self.flight_check_step_seconds
            if min(abs(seconds - key_time) for key_time in key_times) < self.closest_detour_to_key_seconds:
                continue
            eye, target = self.eye_and_target(seconds)
            nearest_lamp_point = self.lamp_obstacles.nearest_point_to(eye)
            away_from_lamp = eye - nearest_lamp_point
            if away_from_lamp.length() < self.flight_lamp_clearance:
                pushed_eye = nearest_lamp_point + self._direction_away(away_from_lamp) * (self.flight_lamp_clearance
                                                                                         + self.detour_overshoot)
                return TourKey(seconds, pushed_eye, target)
        return None

    @staticmethod
    def _direction_away(away_from_lamp):
        if away_from_lamp.length() < 0.01:
            return Vector3(0.0, 1.0, 0.0)
        return away_from_lamp.normalized()

    @property
    def duration(self):
        return self.path.duration

    def eye_and_target(self, seconds):
        eye_x, eye_y, eye_z, target_x, target_y, target_z = self.path.sample(seconds)
        return Vector3(eye_x, eye_y, eye_z), Vector3(target_x, target_y, target_z)


class ScreenTour(LampDodgingFlight):

    def __init__(self, balcony_eye, balcony_target, c64_view, credits_view, scroll_view, lamp_obstacles,
                 field_of_view, view_aspect):
        super().__init__(lamp_obstacles, field_of_view, view_aspect)
        self.wide_share_of_view = 0.5
        self.close_share_of_view = 0.95
        self.c64_arrival_seconds = 5.0
        self.c64_close_seconds = 8.0
        self.c64_wide_again_seconds = 10.5
        self.credits_close_seconds = 15.0
        self.credits_wide_again_seconds = 17.5
        self.scroll_close_seconds = 22.0
        self.sequence_seconds = 25.0
        self.return_seconds = 4.0
        self.scroll_close_share_of_view = 0.6
        self.scroll_drift_share_of_view = 0.66
        keys = [TourKey(0.0, balcony_eye, balcony_target),
                self._key(self.c64_arrival_seconds, c64_view, self.wide_share_of_view),
                self._key(self.c64_close_seconds, c64_view, self.close_share_of_view),
                self._key(self.c64_wide_again_seconds, c64_view, self.wide_share_of_view)]
        if credits_view is not None:
            keys.append(self._key(self.credits_close_seconds, credits_view, self.close_share_of_view))
            keys.append(self._key(self.credits_wide_again_seconds, credits_view, self.wide_share_of_view))
        keys.append(self._key(self.scroll_close_seconds, scroll_view, self.scroll_close_share_of_view))
        keys.append(self._key(self.sequence_seconds, scroll_view, self.scroll_drift_share_of_view))
        keys.append(TourKey(self.sequence_seconds + self.return_seconds, balcony_eye, balcony_target))
        self._plan_through(keys)


class ScreenApproach(LampDodgingFlight):

    def __init__(self, start_eye, start_target, screen_view, lamp_obstacles, field_of_view, view_aspect):
        super().__init__(lamp_obstacles, field_of_view, view_aspect)
        self.holds_final_view = True
        self.travel_seconds = 5.0
        self.share_of_view = 1.0
        self.farthest_share_of_view = 0.25
        farthest_distance = screen_view.distance_filling(self.farthest_share_of_view, field_of_view, view_aspect)
        clear_viewpoint = self._viewpoint_clear_of_lamps(screen_view, farthest_distance)
        self.direction_from_screen = (clear_viewpoint - screen_view.center).normalized()
        distance = screen_view.distance_filling(self.share_of_view, field_of_view, view_aspect)
        self._plan_through([TourKey(0.0, start_eye, start_target),
                            TourKey(self.travel_seconds, screen_view.center + self.direction_from_screen * distance,
                                    screen_view.center)])


class CameraTurn:

    def __init__(self, start_eye, start_target, end_eye, end_target):
        self.duration = 4.0
        self.holds_final_view = True
        self.start_eye = start_eye
        self.end_eye = end_eye
        self.start_distance = (start_target - start_eye).length()
        self.end_distance = (end_target - end_eye).length()
        self.start_yaw_degrees, self.start_pitch_degrees = FlightCamera.heading_of(start_target - start_eye)
        end_yaw_degrees, self.end_pitch_degrees = FlightCamera.heading_of(end_target - end_eye)
        self.turn_degrees = (end_yaw_degrees - self.start_yaw_degrees + 180.0) % 360.0 - 180.0

    def eye_and_target(self, seconds):
        progress = min(max(seconds / self.duration, 0.0), 1.0)
        eased = progress * progress * (3.0 - 2.0 * progress)
        eye = self.start_eye + (self.end_eye - self.start_eye) * eased
        yaw = math.radians(self.start_yaw_degrees + self.turn_degrees * eased)
        pitch = math.radians(self.start_pitch_degrees + (self.end_pitch_degrees - self.start_pitch_degrees) * eased)
        distance = self.start_distance + (self.end_distance - self.start_distance) * eased
        direction = Vector3(math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))
        return eye, eye + direction * distance


class PulsingRetreat:

    def __init__(self, approach, screen_view, open_ground):
        self.screen_view = screen_view
        self.field_of_view = approach.field_of_view
        self.view_aspect = approach.view_aspect
        self.direction_from_screen = approach.direction_from_screen
        self.holds_final_view = True
        self.zoom_out_seconds = 1.5
        self.pulse_share_ranges = ((0.5, 0.9), (0.3, 0.8))
        self.pulse_range_seconds = 3.0
        self.pulses_per_range = 2
        self.retreat_seconds = 4.0
        self.retreat_share_of_view = 0.25
        self.retreat_angle_degrees = 45.0
        toward_open_ground = (open_ground - screen_view.center).dot(screen_view.across)
        self.sideways = screen_view.across * (1.0 if toward_open_ground > 0.0 else -1.0)
        self.share_keys = self._plan_shares(approach.share_of_view)
        self.retreat_start_seconds = self.share_keys[-2][0]

    def _plan_shares(self, starting_share):
        seconds = self.zoom_out_seconds
        share_keys = [(0.0, starting_share), (seconds, self.pulse_share_ranges[0][0])]
        half_pulse_seconds = self.pulse_range_seconds / self.pulses_per_range / 2.0
        for smallest_share, largest_share in self.pulse_share_ranges:
            for share in (largest_share, smallest_share) * self.pulses_per_range:
                seconds += half_pulse_seconds
                share_keys.append((seconds, share))
        share_keys.append((seconds + self.retreat_seconds, self.retreat_share_of_view))
        return share_keys

    @property
    def duration(self):
        return self.share_keys[-1][0]

    @staticmethod
    def _eased_progress(seconds, start, end):
        progress = min(max((seconds - start) / (end - start), 0.0), 1.0)
        return progress * progress * (3.0 - 2.0 * progress)

    def _share_of_view(self, seconds):
        for (start, start_share), (end, end_share) in zip(self.share_keys, self.share_keys[1:]):
            if seconds < end:
                return start_share + (end_share - start_share) * self._eased_progress(seconds, start, end)
        return self.share_keys[-1][1]

    def eye_and_target(self, seconds):
        angle = math.radians(self.retreat_angle_degrees
                             * self._eased_progress(seconds, self.retreat_start_seconds, self.duration))
        direction = (self.direction_from_screen * math.cos(angle) + self.sideways * math.sin(angle)).normalized()
        distance = self.screen_view.distance_filling(self._share_of_view(seconds), self.field_of_view,
                                                     self.view_aspect)
        return self.screen_view.center + direction * distance, self.screen_view.center


class ScreenArcs:

    def __init__(self, retreat):
        self.screen_view = retreat.screen_view
        self.field_of_view = retreat.field_of_view
        self.view_aspect = retreat.view_aspect
        self.direction_from_screen = retreat.direction_from_screen
        self.sideways = retreat.sideways
        self.near_edge_degrees = retreat.retreat_angle_degrees
        self.far_edge_degrees = -40.0
        self.near_edge_share_of_view = retreat.retreat_share_of_view
        self.far_edge_share_of_view = 0.4
        self.middle_share_of_view = 0.55
        self.there_and_back_seconds = 18.0
        self.holds_final_view = True
        self.duration = math.inf

    def eye_and_target(self, seconds):
        edge_to_edge = math.cos(2.0 * math.pi * seconds / self.there_and_back_seconds)
        middle_degrees = (self.near_edge_degrees + self.far_edge_degrees) / 2.0
        reach_degrees = (self.near_edge_degrees - self.far_edge_degrees) / 2.0
        angle = math.radians(middle_degrees + reach_degrees * edge_to_edge)
        direction = (self.direction_from_screen * math.cos(angle) + self.sideways * math.sin(angle)).normalized()
        edge_share_of_view = self.near_edge_share_of_view if edge_to_edge > 0.0 else self.far_edge_share_of_view
        share_of_view = (self.middle_share_of_view
                         + (edge_share_of_view - self.middle_share_of_view) * edge_to_edge * edge_to_edge)
        distance = self.screen_view.distance_filling(share_of_view, self.field_of_view, self.view_aspect)
        return self.screen_view.center + direction * distance, self.screen_view.center
