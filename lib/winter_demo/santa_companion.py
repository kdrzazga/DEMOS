import math

from lib.winter_demo.santa_ride import SantaRide
from lib.winter_demo.scooter_ride import group_middle
from lib.winter_demo.sky_present import SkyPresent
from lib.winter_demo.smooth_value import SmoothValue
from lib.winter_demo.vector_math import clamp01, ease


class SantaCompanion:
    def __init__(self, course, hills, rides, seed=0):
        self.course = course
        self.hills = hills
        self.rides = rides
        self.laps_before_joining = 1.0
        self.joining_time = 6.0
        self.far_behind = -62.0
        self.lead = 10.0
        self.starting_height = 24.0
        self.starting_lane = 7.0
        self.hover = 1.0
        self.hill_samples = (-4.0, -2.0, 0.0, 2.0, 4.0, 6.0, 8.0)
        self.steepest_pitch = 22.0
        self.ride = SantaRide(0.0, 0.0, 0.0, size=1.1, seed=seed)
        self.laps_together = 0.5
        self.leaving_time = 10.0
        self.leaving_acceleration = 5.0
        self.climb = 0.9
        self.present_drop_time = 2.2
        self.present_ahead = 44.0
        self.present_lane = 8.0
        self.present = SkyPresent((0.0, 0.0), hills.surface_height, 2.0, seed=seed + 1)
        self.present.size = 2.0
        self.leaving_for = 0.0
        self.leaving = False
        self.gone = False
        self.settled_middle = None
        self.leaving_spot = (0.0, 0.0)
        self.first_middle = self._middle()
        self.joining_for = 0.0
        self.arriving = False
        self.height = SmoothValue(0.0, 5.0)
        self.pitch = SmoothValue(0.0, 5.0)

    def _middle(self):
        return group_middle(self.rides)

    def progress(self):
        return clamp01(self.joining_for / self.joining_time)

    def joined(self):
        return ease(self.progress())

    def companionship(self):
        return self.joined() * (1.0 - ease(self.leaving_for / 2.0))

    def riding_along(self):
        return self.arriving and not self.leaving

    def _along(self):
        progress = self.progress()
        return self.far_behind + (self.lead - self.far_behind) * (1.0 - (1.0 - progress) ** 2)

    def _clear_height(self, distance, lane):
        return max(self.hills.surface_height(*self.course.spot(distance + ahead, lane)) for ahead in self.hill_samples)

    def _place(self, middle, dt):
        distance = middle + self._along()
        lane = self.starting_lane * (1.0 - self.joined())
        self.ride.x, self.ride.z = self.course.spot(distance, lane)
        self.ride.facing = math.degrees(self.course.heading(distance))
        height = self._clear_height(distance, lane) + self.hover + self.starting_height * (1.0 - self.joined()) ** 1.3
        if dt <= 0.0:
            self.height.value = height
        self.ride.y = self.height.approach(height, dt)
        self._tilt(self.rides[0].speed * 1.5, dt)

    def _drop_present(self):
        self.present.target = self.course.spot(self._middle() + self.present_ahead, self.present_lane)
        self.present.launch((self.ride.x, self.ride.y + self.ride.size, self.ride.z))

    def _start_leaving(self):
        self.leaving = True
        self.leaving_spot = (self.ride.x, self.ride.z)

    def _fly_away(self, dt):
        self.leaving_for += dt
        if self.leaving_for > self.leaving_time:
            self.leaving = False
            self.gone = True
            return
        self.ride.update(dt)
        heading = math.radians(self.ride.facing)
        speed = self.rides[0].speed + self.leaving_acceleration * self.leaving_for
        travelled = (self.rides[0].speed + speed) / 2.0 * self.leaving_for
        self.ride.x = self.leaving_spot[0] + math.sin(heading) * travelled
        self.ride.z = self.leaving_spot[1] + math.cos(heading) * travelled
        ground = max(self.hills.surface_height(self.ride.x + math.sin(heading) * ahead,
                                               self.ride.z + math.cos(heading) * ahead) for ahead in self.hill_samples)
        self.ride.y = self.height.approach(ground + self.hover + self.climb * self.leaving_for ** 2, dt)
        self._tilt(speed, dt)
        if self.leaving_for >= self.present_drop_time and not self.present.launched():
            self._drop_present()

    def _tilt(self, speed, dt):
        pitch = -math.degrees(math.atan2(self.height.speed, speed))
        self.ride.pitch = self.pitch.approach(max(-self.steepest_pitch, min(self.steepest_pitch, pitch)), dt)

    def update(self, dt):
        self.present.update(dt)
        if self.gone:
            return
        if self.leaving:
            self._fly_away(dt)
            return
        middle = self._middle()
        if not self.arriving:
            if middle - self.first_middle < self.laps_before_joining * self.course.length:
                return
            self.arriving = True
            self._place(middle, 0.0)
            return
        self.joining_for += dt
        self.ride.update(dt)
        self._place(middle, dt)
        if self.settled_middle is None and self.progress() >= 1.0:
            self.settled_middle = middle
        if self.settled_middle is not None and middle - self.settled_middle > self.laps_together * self.course.length:
            self._start_leaving()

    def warm_up(self):
        self.ride.draw()
        self.present.prepare()

    def draw(self):
        self.present.draw()
        if self.arriving and not self.gone:
            self.ride.draw()
