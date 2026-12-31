import math

import numpy

from lib.winter_demo.scooter_ride import ScooterRide
from lib.winter_demo.vector_math import ease


class BreakawayRide(ScooterRide):
    def __init__(self, *ride_settings, **ride_options):
        self.present = None
        self.stop_lap = 3
        self.sprint_length = 125.0
        self.crossing = (70.0, 34.0)
        self.passing_lane_gap = 1.9
        self.behind_present = 3.9
        self.corner_radius = 2.5
        self.top_speed = 17.5
        self.acceleration = 4.0
        self.braking = 4.5
        self.crawling_speed = 0.3
        self.leaving_group_time = 2.5
        self.present_nod = 12.0
        self.widest_look = 75.0
        self.path = None
        self.travelled = 0.0
        self.away_for = 0.0
        self.parked = False
        super().__init__(*ride_settings, **ride_options)

    def group_share(self):
        return 1.0 - ease(self.away_for / self.leaving_group_time)

    def _present_distance(self):
        return self.course.nearest_distance(*self.present.target) + (self.stop_lap - 1) * self.course.length

    def _plan_path(self, present_distance):
        present_x, present_z = self.present.target
        track_x, track_z = self.course.spot(present_distance, 0.0)
        heading = self.course.heading(present_distance)
        present_lane = (present_x - track_x) * math.cos(heading) - (present_z - track_z) * math.sin(heading)
        side = math.copysign(1.0, present_lane)
        passing_lane = present_lane - side * self.passing_lane_gap
        corner_start = present_distance + self.behind_present - self.corner_radius
        crossing_start = present_distance - self.crossing[0]
        start_lane = self._current_lane()
        points = []
        for distance in numpy.arange(self.distance, corner_start, 0.25):
            crossed = ease((distance - crossing_start) / self.crossing[1])
            points.append((float(distance), start_lane + (passing_lane - start_lane) * crossed))
        for step in range(1, 21):
            angle = math.pi / 2.0 * step / 20.0
            points.append((corner_start + math.sin(angle) * self.corner_radius,
                           passing_lane + side * (1.0 - math.cos(angle)) * self.corner_radius))
        self.path_distances = numpy.array([distance for distance, _ in points])
        self.path = numpy.array([self.course.spot(distance, lane) for distance, lane in points])
        steps = numpy.hypot(*numpy.diff(self.path, axis=0).T)
        self.path_lengths = numpy.concatenate(((0.0,), numpy.cumsum(steps)))
        along = numpy.gradient(self.path, self.path_lengths, axis=0)
        self.path_headings = numpy.unwrap(numpy.arctan2(along[:, 0], along[:, 1]))

    def _on_path(self, values):
        return float(numpy.interp(self.travelled, self.path_lengths, values))

    def _move(self, dt):
        if self.path is None:
            if self.present is None or not self.present.landed:
                return super()._move(dt)
            present_distance = self._present_distance()
            if self.distance < present_distance - self.sprint_length:
                return super()._move(dt)
            self._plan_path(present_distance)
            self.own_hills = []
        self.elapsed += dt
        self.away_for += dt
        left = float(self.path_lengths[-1]) - self.travelled
        self.parked = left <= 0.0
        braking_speed = max(self.crawling_speed, math.sqrt(2.0 * self.braking * max(0.0, left)))
        self.speed = min(self.top_speed, self.speed + self.acceleration * dt, braking_speed)
        step = min(max(0.0, left), self.speed * dt)
        self.travelled += step
        self.scooter.drive(step)
        self.distance = self._on_path(self.path_distances)
        self.x, self.z = self._on_path(self.path[:, 0]), self._on_path(self.path[:, 1])
        self.heading = self._on_path(self.path_headings)

    def _look(self, seated):
        glance, nod = super()._look(seated)
        if self.path is None:
            return glance, nod
        towards_present = math.atan2(self.present.target[0] - self.x, self.present.target[1] - self.z) - self.heading
        towards_present = math.degrees((towards_present + math.pi) % math.tau - math.pi)
        look = max(-self.widest_look, min(self.widest_look, towards_present))
        stopping = ease(1.0 - self.speed / 6.0)
        return glance + (look - glance) * stopping, nod + self.present_nod * stopping
