import math

from lib.animals.fox import Fox, galloping_pose, trotting_pose
from lib.animals.fox_cub import FoxCub
from lib.animals.paw_prints import PawPrints
from lib.winter_demo.caption_visit import CaptionVisit
from lib.winter_demo.running_fox import RunningFox
from lib.winter_demo.scooter_ride import group_middle
from lib.winter_demo.vector_math import ease


class FoxScenes:
    def __init__(self, course, hills, rides, igloo, closing_scene):
        self.course = course
        self.hills = hills
        self.rides = rides
        self.mother = RunningFox(Fox(0.0, 0.0, 0.0, size=1.35), PawPrints(hills.surface_height, size=1.4))
        self.cub = RunningFox(FoxCub(0.0, 0.0, 0.0, size=0.85), PawPrints(hills.surface_height, size=1.2),
                              stride_share=0.62)
        self.foxes = (self.mother, self.cub)
        self.camera_lead = 3.4
        self.chase_start = 122.7
        self.chase_lane = 6.0
        self.chase_gap = -4.6
        self.chase_gain = 4.9
        self.catching_up_time = 1.5
        self.giving_up_after = 2.2
        self.giving_up_time = 1.4
        self.chase_stride = 2.3
        self.chase_reach = 1.5
        self.kids_glance = -35.0
        self.noticing_distance = 26.0
        self.looking_around = 40.0
        self.sniffing_period = 9.0
        self.sniffing_time = 2.0
        self.door_place = self._door_place(igloo)
        self.caption_visit = CaptionVisit(self.mother, self.cub, closing_scene.first_letter_edge(),
                                          math.degrees(closing_scene.facing), -1.0, 129.7, hills.surface_height,
                                          pace=1.8)
        self.chasing = False

    def _door_place(self, igloo):
        beside_door = 0.75
        before_door = igloo.igloo.tunnel_far_z * igloo.size + 0.45
        facing = math.radians(igloo.facing)
        return (igloo.x + math.cos(facing) * beside_door + math.sin(facing) * before_door,
                igloo.z - math.sin(facing) * beside_door + math.cos(facing) * before_door, igloo.facing - 15.0)

    def chase_coming(self, elapsed):
        return elapsed >= self.chase_start - self.camera_lead

    def _chase(self, elapsed, dt):
        running_for = elapsed - self.chase_start
        running = 0.0 <= running_for <= self.giving_up_after + self.giving_up_time
        if running and not self.chasing:
            self.mother.rest()
        self.chasing = running
        if not running:
            return
        closeness = (ease(running_for / self.catching_up_time)
                     - ease((running_for - self.giving_up_after) / self.giving_up_time))
        distance = group_middle(self.rides) + self.chase_gap + self.chase_gain * closeness
        x, z = self.course.spot(distance, self.chase_lane)
        self.mother.gait = galloping_pose
        self.mother.place(x, z, math.degrees(self.course.heading(distance)), self.hills.surface_height)
        self.mother.move(distance, self.chase_stride, self.chase_reach, self.kids_glance * closeness, elapsed, dt)
        self.mother.gait = trotting_pose

    def _wait_at_door(self, elapsed, dt):
        x, z, facing = self.door_place
        self.cub.place(x, z, facing, self.hills.surface_height)
        nearest = min(self.rides, key=lambda ride: math.hypot(ride.x - x, ride.z - z))
        if math.hypot(nearest.x - x, nearest.z - z) < self.noticing_distance:
            head_turn, sniffing = self.cub.turn_towards(nearest.x, nearest.z), 0.0
        else:
            head_turn = self.looking_around * math.sin(elapsed * 0.9)
            sniffing_for = elapsed % self.sniffing_period
            sniffing = ease(sniffing_for / 0.4) * ease((self.sniffing_time - sniffing_for) / 0.4)
        self.cub.move(0.0, 1.0, 1.0, head_turn * (1.0 - sniffing), elapsed, dt, sniffing)

    def update(self, elapsed, dt):
        for running_fox in self.foxes:
            running_fox.outside = False
        self._chase(elapsed, dt)
        if elapsed < self.caption_visit.start_time:
            self._wait_at_door(elapsed, dt)
        self.caption_visit.update(elapsed, dt)

    def warm_up(self):
        for running_fox in self.foxes:
            running_fox.fox.draw()

    def draw(self, view_cone):
        for running_fox in self.foxes:
            running_fox.paw_prints.draw()
        for running_fox in self.foxes:
            running_fox.draw(view_cone)
