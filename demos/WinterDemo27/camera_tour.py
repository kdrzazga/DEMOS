import math

from lib.winter_demo.vector_math import ease


def blend_views(first, second, amount):
    return tuple(tuple(start + (end - start) * amount for start, end in zip(first_point, second_point))
                 for first_point, second_point in zip(first, second))


class CircleShot:
    def __init__(self, center, look_height, radius, eye_height, approach, circle, retreat):
        self.center = center
        self.look_height = look_height
        self.radius = radius
        self.eye_height = eye_height
        self.approach = approach
        self.circle = circle
        self.retreat = retreat
        self.early_turn = 0.35

    def duration(self):
        return self.approach + self.circle + self.retreat

    def view(self, moment):
        turn_start = self.approach * (1.0 - self.early_turn)
        turn_end = self.approach + self.circle + self.retreat * self.early_turn
        angle = math.tau * ease((moment - turn_start) / (turn_end - turn_start))
        x, ground, z = self.center
        eye = (x + math.sin(angle) * self.radius, ground + self.eye_height, z + math.cos(angle) * self.radius)
        return eye, (x, ground + self.look_height, z)

    def blended(self, moment, before, after):
        arriving = ease(moment / self.approach)
        leaving = ease((moment - self.approach - self.circle) / self.retreat)
        return blend_views(blend_views(before, self.view(moment), arriving), after, leaving)


class CameraTour:
    def __init__(self, walkers, kids_center, penguin_spot, ground_height, pair_start, wave_start):
        self.followed_pair = walkers
        self.ground_height = ground_height
        self.pair_approach = 2.6
        self.pair_hold = 1.8
        self.pair_look_height = 0.45
        self.pair_eye_offset = (1.1, 1.15, 3.1)
        self.kids_shot = CircleShot(self._on_ground(kids_center), 0.55, 4.2, 3.0, approach=2.5, circle=6.5, retreat=3.4)
        self.wave_shot = CircleShot(self._on_ground(penguin_spot), 0.45, 2.1, 0.95, approach=2.0, circle=5.5, retreat=2.8)
        self.pair_start = pair_start
        self.kids_start = pair_start + self.pair_approach + self.pair_hold
        self.kids_end = self.kids_start + self.kids_shot.duration()
        self.wave_start = wave_start
        self.wave_end = wave_start + self.wave_shot.duration()
        self.finale_start = None
        self.finale_view = None
        self.finale_approach = 3.5
        self.sway_left = 4.0
        self.sway_right = 0.9
        self.sway_upward = 0.22
        self.sway_period = 7.0
        self.sway_fade = 2.0

    def _on_ground(self, spot):
        return spot[0], self.ground_height(*spot), spot[1]

    def _pair_view(self):
        count = len(self.followed_pair)
        x, y, z = (sum(getattr(walker.penguin, axis) for walker in self.followed_pair) / count for axis in "xyz")
        eye = tuple(place + offset for place, offset in zip((x, y, z), self.pair_eye_offset))
        return eye, (x, y + self.pair_look_height, z)

    def begin_finale(self, since_start, view):
        self.finale_start = since_start
        self.finale_view = view

    def _swaying(self, view, since_start):
        swaying_for = since_start - self.kids_end + self.kids_shot.retreat
        strength = ease(swaying_for / self.sway_fade)
        phase = math.tau * swaying_for / self.sway_period
        eye, target = view
        sideways = (self.sway_right - self.sway_left + (self.sway_right + self.sway_left) * math.sin(phase)) / 2.0
        swayed_eye = (eye[0] + sideways * strength,
                      eye[1] + self.sway_upward * strength * math.sin(phase * 2.0), eye[2])
        return swayed_eye, target

    def view(self, since_start, front_view):
        front_view = self._swaying(front_view, since_start)
        if self.finale_view is not None:
            return blend_views(front_view, self.finale_view, ease((since_start - self.finale_start) / self.finale_approach))
        if self.pair_start < since_start < self.kids_end:
            arriving = ease((since_start - self.pair_start) / self.pair_approach)
            pair_view = blend_views(front_view, self._pair_view(), arriving)
            return self.kids_shot.blended(since_start - self.kids_start, pair_view, front_view)
        if self.wave_start < since_start < self.wave_end:
            return self.wave_shot.blended(since_start - self.wave_start, front_view, front_view)
        return front_view
