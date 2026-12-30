import math

from lib.winter_demo.vector_math import clamp01, ease, lerp


class KidsCloseUp:
    def __init__(self, meadow_center, ground_height, ride_end):
        self.meadow_center = meadow_center
        self.ground_level = ground_height(*meadow_center)
        self.circle_count = 1.5
        self.distance = 4.7
        self.eye_height = 1.9
        self.look_height = 0.6
        self.drift_angle = 9.0
        self.circling_start = ride_end + 1.2
        self.step_back_duration = 3.1
        self.step_back_start = None

    def step_back_after(self, circling_end):
        self.step_back_start = circling_end - 0.3

    def _close_view(self, elapsed):
        center_x, center_z = self.meadow_center
        angle = math.radians(self.drift_angle * math.sin((elapsed - self.circling_start) * math.tau / 9.0))
        eye = (center_x + math.sin(angle) * self.distance, self.ground_level + self.eye_height,
               center_z + math.cos(angle) * self.distance)
        return eye, (center_x, self.ground_level + self.look_height, center_z)

    def view(self, elapsed, landing_view):
        if self.step_back_start is None:
            return self._close_view(elapsed)
        stepped_back = ease(clamp01((elapsed - self.step_back_start) / self.step_back_duration))
        return tuple(lerp(close, landing, stepped_back)
                     for close, landing in zip(self._close_view(elapsed), landing_view))
