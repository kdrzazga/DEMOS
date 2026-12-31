import math

from lib.misc.sweets.captioned_candy import CaptionedCandy
from lib.winter_demo.vector_math import ease


class GreetingCandy:
    def __init__(self, font_path, field_of_view, aspect):
        self.half_height_per_distance = math.tan(math.radians(field_of_view) * 0.5)
        self.aspect = aspect
        self.starting_size = 0.24
        self.final_size = 1.6
        self.screen_share = 0.94
        self.flight_time = 5.0
        self.climb = 1.9
        self.approach_run = 1.5
        self.spins = 2.0
        self.starting_roll = 200.0
        self.sway_angle = 1.0
        self.sway_period = 5.0
        self.blink_delay = 0.5
        self.blink_count = 1
        self.blink_period = 0.8
        self.closing_blink_start = None
        self.closing_blink_count = 2
        self.candy = CaptionedCandy(self.starting_size, (0.82, 0.06, 0.10), (0.98, 0.78, 0.22), (1.0, 0.92, 0.62),
                                    caption_lines=("Happy", "New Year"), font_path=font_path)
        self.candy.line_overlap = 0.95
        self.path = None
        self.final_yaw = 0.0
        self.final_pitch = 0.0
        self.visible = False
        self.arrived = False

    def prepare(self):
        self.candy.prepare()

    def _final_distance(self):
        caption_width = self.candy.caption_width * self.final_size
        to_caption = caption_width / (2.0 * self.half_height_per_distance * self.aspect * self.screen_share)
        return to_caption + self.candy.core_radii[2] * self.final_size

    def launch(self, start, view):
        eye, target = view
        length = math.dist(eye, target)
        gaze = tuple((end - begin) / length for begin, end in zip(eye, target))
        final = tuple(place + part * self._final_distance() for place, part in zip(eye, gaze))
        above_box = (start[0], start[1] + self.climb, start[2])
        run_up = tuple(place + part * self.approach_run for place, part in zip(final, gaze))
        self.path = (start, above_box, run_up, final)
        self.final_yaw = math.degrees(math.atan2(-gaze[0], -gaze[2]))
        self.final_pitch = math.degrees(math.asin(gaze[1]))

    def _path_point(self, progress):
        rest = 1.0 - progress
        weights = (rest ** 3, 3.0 * rest * rest * progress, 3.0 * rest * progress * progress, progress ** 3)
        return tuple(sum(weight * point[axis] for weight, point in zip(weights, self.path)) for axis in range(3))

    def _blink_glow(self, blinking_for, blink_count):
        blinks_done = blinking_for / self.blink_period
        if not 0.0 <= blinks_done <= blink_count:
            return 0.0
        return 0.5 - 0.5 * math.cos(math.tau * blinks_done)

    def _outline_glow(self, shown_for):
        glow = self._blink_glow(shown_for - self.blink_delay, self.blink_count)
        if self.closing_blink_start is None:
            return glow
        return max(glow, self._blink_glow(shown_for - self.closing_blink_start, self.closing_blink_count))

    def closing_blink_duration(self):
        return self.closing_blink_count * self.blink_period

    def blink_again_after(self, since_first_blinking):
        self.closing_blink_start = self.blinking_ends() - self.flight_time + since_first_blinking

    def blinking_ends(self):
        return self.flight_time + self.blink_delay + self.blink_count * self.blink_period

    def update(self, since_launch):
        self.visible = self.path is not None and since_launch >= 0.0
        if not self.visible:
            return
        self.arrived = since_launch >= self.flight_time
        progress = ease(since_launch / self.flight_time)
        unsettled = (1.0 - progress) ** 1.5
        swaying_for = max(0.0, since_launch - self.flight_time)
        sway = self.sway_angle * math.sin(math.tau * swaying_for / self.sway_period)
        candy = self.candy
        candy.x, candy.y, candy.z = self._path_point(progress)
        candy.size = self.starting_size + (self.final_size - self.starting_size) * progress ** 2
        candy.yaw = self.final_yaw + 360.0 * self.spins * unsettled + sway
        candy.pitch = self.final_pitch
        candy.roll = self.starting_roll * unsettled
        candy.outline_glow = self._outline_glow(since_launch - self.flight_time)

    def draw(self):
        if self.visible:
            self.candy.draw()
