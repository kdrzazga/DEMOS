import math

from lib.animals.fox import Fox
from lib.animals.fox_cub import FoxCub
from lib.animals.paw_prints import PawPrints
from lib.winter_demo.caption_visit import CaptionVisit
from lib.winter_demo.running_fox import CubDash, RunningFox


class FoxRoute:
    def __init__(self, waypoints, start_time, speed, stride_length, stride_reach, glance_width=0.0,
                 with_cub=True):
        self.start_time = start_time
        self.speed = speed
        self.stride_length = stride_length
        self.stride_reach = stride_reach
        self.glance_width = glance_width
        self.with_cub = with_cub
        self.samples_per_leg = 24
        self.heading_reach = 0.4
        self.points = self._smooth(waypoints)
        self.distances = [0.0]
        for start, end in zip(self.points, self.points[1:]):
            self.distances.append(self.distances[-1] + math.dist(start, end))
        self.length = self.distances[-1]

    def _smooth(self, waypoints):
        points = []
        for index in range(len(waypoints) - 1):
            before, start = waypoints[max(index - 1, 0)], waypoints[index]
            end, after = waypoints[index + 1], waypoints[min(index + 2, len(waypoints) - 1)]
            for sample in range(self.samples_per_leg):
                local = sample / self.samples_per_leg
                points.append(tuple(0.5 * (2 * b + (c - a) * local + (2 * a - 5 * b + 4 * c - d) * local ** 2
                                           + (3 * b - a - 3 * c + d) * local ** 3)
                                    for a, b, c, d in zip(before, start, end, after)))
        return points + [waypoints[-1]]

    def travelled(self, elapsed):
        return (elapsed - self.start_time) * self.speed

    def spot(self, distance):
        distance = max(0.0, min(self.length, distance))
        index = next((index for index in range(1, len(self.distances)) if self.distances[index] >= distance),
                     len(self.distances) - 1)
        share = (distance - self.distances[index - 1]) / (self.distances[index] - self.distances[index - 1])
        return tuple(start + (end - start) * share for start, end in zip(self.points[index - 1], self.points[index]))

    def facing(self, distance):
        behind, ahead = self.spot(distance - self.heading_reach), self.spot(distance + self.heading_reach)
        return math.degrees(math.atan2(ahead[0] - behind[0], ahead[1] - behind[1]))


class FoxOutings:
    def __init__(self, path, land, hut):
        self.path = path
        self.land = land
        self.hut = hut
        self.run_delay = 1.3
        self.run_speed = 7.5
        self.mother = RunningFox(Fox(0.0, 0.0, 0.0, size=1.2), PawPrints(self._ground_height, size=1.3))
        self.cub = RunningFox(FoxCub(0.0, 0.0, 0.0, size=0.7),
                              PawPrints(self._ground_height, size=1.1, largest_count=900),
                              stride_share=0.62, aside=0.45, behind=0.35, glance_delay=1.7,
                              dash=CubDash(start_time=24.1, lead=6.7, dash_time=1.6))
        self.foxes = (self.mother, self.cub)
        self.caption_visit = None
        self.routes = [self._across_path(), self._past_hut()]
        self.route = None

    def _across_path(self):
        lane_before_meadow = 12.0
        middle_time = 3.2
        reach = 12.0
        speed = 2.8
        middle = self.path.spot(lane_before_meadow)
        ends = [tuple(place + along * aside for place, along in zip(middle, self.path.side)) for aside in (-reach, reach)]
        return FoxRoute(ends, middle_time - reach / speed, speed, stride_length=1.02, stride_reach=1.4)

    def _past_hut(self):
        right_and_ahead_of_hut = ((13.0, 12.5), (9.0, 14.5), (4.5, 15.6), (0.8, 15.0), (-2.5, 12.6), (-6.0, 11.0),
                                  (-9.0, 8.0), (-11.5, 9.0), (-14.0, 11.3), (-17.3, 11.2), (-19.5, 9.2), (-19.9, 6.7))
        heading = math.radians(self.hut.facing)
        ahead, right = (math.sin(heading), math.cos(heading)), (math.cos(heading), -math.sin(heading))
        waypoints = [(self.hut.x + right[0] * aside + ahead[0] * front, self.hut.z + right[1] * aside + ahead[1] * front)
                     for aside, front in right_and_ahead_of_hut]
        return FoxRoute(waypoints, 19.5, 2.2, stride_length=0.95, stride_reach=1.25, glance_width=35.0)

    def run_behind_snowmen(self, clearing_spot, snowman_arc_radius, fly_by_start):
        gap_behind_snowmen = 4.8
        first_angle, last_angle, waypoint_count = 122.0, 215.0, 8
        deeper_into_wood = ((-8.6, -7.4), (-10.9, -6.7), (-14.7, -8.0))
        radius = snowman_arc_radius + gap_behind_snowmen
        waypoints = []
        for index in range(waypoint_count):
            angle = math.radians(first_angle + (last_angle - first_angle) * index / (waypoint_count - 1))
            waypoints.append((clearing_spot[0] + math.sin(angle) * radius, clearing_spot[1] + math.cos(angle) * radius))
        waypoints += [(clearing_spot[0] + aside, clearing_spot[1] + ahead) for aside, ahead in deeper_into_wood]
        self.routes.append(FoxRoute(waypoints, fly_by_start + self.run_delay, self.run_speed,
                                    stride_length=1.8, stride_reach=1.7, with_cub=False))

    def visit_caption(self, caption, start_time):
        edge = (caption.row_right(0), caption.row_baseline(0) - 0.35)
        self.caption_visit = CaptionVisit(self.mother, self.cub, edge, 0.0, 1.0, start_time, self._ground_height)

    def _ground_height(self, x, z):
        offset = [place - end for place, end in zip((x, z), self.path.spot(0.0))]
        before_meadow = -sum(part * along for part, along in zip(offset, self.path.direction))
        height = self.land.surface_height(x, z)
        if not 0.0 < before_meadow < self.path.straight_part:
            return height
        return height + self.path.height_across(sum(part * across for part, across in zip(offset, self.path.side)))

    def _follow_route(self, elapsed, eye, dt):
        route = next((route for route in self.routes if 0.0 <= route.travelled(elapsed) <= route.length), None)
        if route is not self.route:
            self.route = route
            if route is not None:
                for running_fox in self.foxes:
                    running_fox.set_out(route, eye)
        if route is None:
            return
        self.mother.run(route, elapsed, eye, dt, self._ground_height)
        if route.with_cub:
            self.cub.run(route, elapsed, eye, dt, self._ground_height, self.mother.fox)

    def update(self, elapsed, eye, dt):
        for running_fox in self.foxes:
            running_fox.outside = False
        self._follow_route(elapsed, eye, dt)
        if self.caption_visit is not None:
            self.caption_visit.update(elapsed, dt)

    def warm_up(self):
        for running_fox in self.foxes:
            running_fox.fox.draw()

    def draw(self, view_cone):
        for running_fox in self.foxes:
            running_fox.paw_prints.draw()
        for running_fox in self.foxes:
            running_fox.draw(view_cone)
