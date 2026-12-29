import math

from lib.vector3 import Vector3


class EllipticTrack:

    def __init__(self, half_width, half_height):
        self.half_width = half_width
        self.half_height = half_height
        self.length = 2.0 * math.pi * math.sqrt((half_width ** 2 + half_height ** 2) / 2.0)

    def right_and_up(self, travelled):
        angle = 2.0 * math.pi * travelled / self.length
        return self.half_width * math.sin(angle), self.half_height * math.cos(angle)


class RectangularTrack:

    def __init__(self, half_width, half_height):
        self.half_width = half_width
        self.half_height = half_height
        self.length = 4.0 * (half_width + half_height)

    def right_and_up(self, travelled):
        width, height = 2.0 * self.half_width, 2.0 * self.half_height
        left = travelled % self.length
        if left < width:
            return left - self.half_width, self.half_height
        left -= width
        if left < height:
            return self.half_width, self.half_height - left
        left -= height
        if left < width:
            return self.half_width - left, -self.half_height
        return -self.half_width, left - width - self.half_height


class DanceClock:

    def __init__(self):
        self.seconds = 0.0


class DancePlace:

    def __init__(self, track, speed, start_share, middle, image_right, normal, clock):
        self.track = track
        self.speed = speed
        self.start = start_share * track.length
        self.middle = middle
        self.image_right = image_right
        self.normal = normal
        self.clock = clock
        self.pull = 3.0
        self.responsiveness = 9.0
        self.size = 0.6
        self.settling_distance = 6.0

    def position(self, seconds):
        right, up = self.track.right_and_up(self.start + self.speed * seconds)
        return self.middle + self.image_right * right + Vector3(0.0, up, 0.0)

    def wanted_velocity(self, position):
        step = 0.02
        place = self.position(self.clock.seconds)
        velocity = (self.position(self.clock.seconds + step) - place) * (1.0 / step)
        return velocity + (place - position) * self.pull

    def closeness(self, position):
        distance = (self.position(self.clock.seconds) - position).length()
        return max(1.0 - distance / self.settling_distance, 0.0)


class BillboardDance:

    def __init__(self, wall_screen):
        bottom_left, bottom_right, top_right, _ = wall_screen.corners
        self.middle = (bottom_left + top_right) * 0.5
        self.normal = wall_screen.face.normal
        self.image_right = (bottom_left - bottom_right).normalized()
        self.clock = DanceClock()
        self.nearest_to_screen = 0.5
        self.farthest_from_screen = 2.2
        self.slowest_speed = 3.0
        self.fastest_speed = 7.0
        self.circle_radii = (1.8, 3.0)
        self.ellipse_half_widths = (3.2, 5.2)
        self.ellipse_half_heights = (2.9, 1.7)
        self.rectangle_half_widths = (2.6, 5.4)
        self.rectangle_half_heights = (2.0, 2.8)
        self.speed_shuffle = 7
        self.start_spread = 0.618

    def update(self, seconds):
        self.clock.seconds += seconds

    def places(self, count):
        return [self._place(number, count) for number in range(count)]

    def _place(self, number, count):
        share = number / max(count - 1, 1)
        speed_share = (number * self.speed_shuffle % count) / max(count - 1, 1)
        distance = self._between((self.nearest_to_screen, self.farthest_from_screen), share)
        return DancePlace(self._track(number, share), self._between((self.slowest_speed, self.fastest_speed), speed_share),
                          number * self.start_spread % 1.0, self.middle + self.normal * distance, self.image_right,
                          self.normal, self.clock)

    def _track(self, number, share):
        shape = number % 3
        if shape == 0:
            radius = self._between(self.circle_radii, share)
            return EllipticTrack(radius, radius)
        if shape == 1:
            return EllipticTrack(self._between(self.ellipse_half_widths, share),
                                 self._between(self.ellipse_half_heights, share))
        return RectangularTrack(self._between(self.rectangle_half_widths, share),
                                self._between(self.rectangle_half_heights, share))

    @staticmethod
    def _between(limits, share):
        return limits[0] + (limits[1] - limits[0]) * share
