from lib.winter_demo.vector_math import clamp01, ease, lerp


class OpeningRide:
    def __init__(self, path, ground_height, duration):
        self.path = path
        self.ground_height = ground_height
        self.duration = duration
        self.starting_distance = 38.0
        self.speeding_up = 1.0
        self.slowing_down = 2.0
        self.eye_height = 1.7
        self.look_ahead = 9.0
        self.bend_smoothing = (-3.0, -1.5, 0.0, 1.5, 3.0)
        self.look_height = 1.5
        self.approach_start = duration - 1.9
        self.approach_end = duration + 1.7

    def _distance_left(self, moment):
        top_speed = self.starting_distance / (self.duration - (self.speeding_up + self.slowing_down) / 2.0)
        started = min(moment, self.speeding_up)
        steady = max(0.0, min(moment, self.duration - self.slowing_down) - self.speeding_up)
        slowed = max(0.0, moment - self.duration + self.slowing_down)
        travelled_for = (started * started / (2.0 * self.speeding_up) + steady
                         + slowed - slowed * slowed / (2.0 * self.slowing_down))
        return self.starting_distance - top_speed * travelled_for

    def _above_path(self, distance_left, height):
        nearby = [self.path.spot(distance_left + offset) for offset in self.bend_smoothing]
        x, z = (sum(places) / len(nearby) for places in zip(*nearby))
        return x, self.ground_height(x, z) + height, z

    def view(self, elapsed, first_scene_view):
        moment = max(0.0, elapsed)
        distance_left = self._distance_left(min(moment, self.duration))
        riding_eye = self._above_path(distance_left, self.eye_height)
        riding_target = self._above_path(distance_left - self.look_ahead, self.look_height)
        rising = ease(clamp01((moment - self.approach_start) / (self.approach_end - self.approach_start)))
        first_eye, first_target = first_scene_view
        ride_end = self._above_path(0.0, self.eye_height)
        eye = tuple(place + (final - end) * rising for place, final, end in zip(riding_eye, first_eye, ride_end))
        return eye, lerp(riding_target, first_target, rising)

    def finished(self, elapsed):
        return elapsed >= self.approach_end
