import math
import os
import sys

import pygame

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

import OpenGL

OpenGL.ERROR_CHECKING = False

from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective

from demos.WinterDemo28.bomb_visit import BombVisit
from demos.WinterDemo28.closing_scene import ClosingScene
from demos.WinterDemo28.fox_scenes import FoxScenes
from demos.WinterDemo28.huge_christmas_tree import HugeChristmasTree
from demos.WinterDemo28.ride_camera import RideCamera
from demos.WinterDemo28.roadside_forest import RoadsideForest
from lib.modelling.mesh_buffer import mesh_storage
from lib.pygame_demo import PygameDemo
from lib.winter_demo.breakaway_ride import BreakawayRide
from lib.winter_demo.demo_music import DemoMusic
from lib.winter_demo.lasting_tracks import LastingTracks
from lib.winter_demo.loop_course import LoopCourse
from lib.winter_demo.penguin_visitors import PenguinVisitors
from lib.winter_demo.present_glance import PresentGlance
from lib.winter_demo.ribbon_opener import RibbonOpener
from lib.winter_demo.santa_companion import SantaCompanion
from lib.winter_demo.scooter_ride import ScooterRide
from lib.winter_demo.scooter_rider import ScooterRider
from lib.winter_demo.smoking_igloo import SmokingIgloo
from lib.winter_demo.snow_hills import JumpHill, SnowHills
from lib.winter_demo.snow_scooter import SnowScooter, SnowScooterModels
from lib.winter_demo.snow_spray import SnowSpray
from lib.winter_demo.snow_tracks import SnowTracks
from lib.winter_demo.snowman_fans import SnowmanFans
from lib.winter_demo.travelling_snow import TravellingSnow
from lib.winter_demo.view_cone import ViewCone
from lib.winter_demo.winter_kids import winter_kid_looks


class WinterDemo28(PygameDemo):
    def __init__(self, windowed=False, triggered=False):
        super().__init__(1100, 700, "Winter Demo 28", fps=60, opengl=True,
                         windowed=windowed, triggered=triggered)

    def setup(self):
        mesh_storage.in_buffers = True
        self.sky_color = (0.50, 0.76, 0.98)
        self.sun_diffuse = (1.0, 0.98, 0.92)
        self.sun_ambient = (0.35, 0.40, 0.48)
        self.sun_direction = (0.7, 0.75, 0.5, 0.0)
        self.view_distance = 420.0
        self.fog_start = 60.0
        self.fog_end = 300.0
        self.longest_frame = 0.1
        self.scooter_colors = ((0.10, 0.30, 0.72), (0.80, 0.07, 0.09), (0.95, 0.42, 0.05))
        self.lanes = (3.3, 0.0, -3.3)
        self.head_starts = (4.5, 0.0, -4.5)
        self.jump_places = ((0.14, 0), (0.39, 2), (0.64, 1), (0.87, 0))
        self.fans_stretch = (130.0, 186.0)
        self.breakaway_rider = 2
        self.lasting_tracks_rider = 0
        self.snowing_lap = 3
        self.igloo_place = (45.0, -11.5)
        self.igloo_turn = -20.0
        self.huge_tree_place = (233.0, -12.0)
        self.huge_tree_growth = 3.0
        self.closing_place = (60.0, 12.0)
        self.music_length = 134.0
        self.music_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "Xmas_Funs.mp3")
        self.lap_keys = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_4: 4, pygame.K_5: 5,
                         pygame.K_KP1: 1, pygame.K_KP2: 2, pygame.K_KP3: 3, pygame.K_KP4: 4, pygame.K_KP5: 5}
        self.requested_lap = None
        self.fast_forward_step = 1.0 / 30.0
        self._init_gl()
        self.music = DemoMusic(self.music_path)
        self._build_scenery()
        self.synchronized_start = True

    def start_music(self):
        self.music.start()

    def warm_up(self):
        self._draw()
        self.santa.warm_up()
        self.penguins.warm_up()
        self.fans.warm_up()
        self.closing_scene.warm_up()
        self.fox_scenes.warm_up()
        for ride in self.rides:
            ride.draw()

    def _init_gl(self):
        for feature in (GL_DEPTH_TEST, GL_LIGHTING, GL_LIGHT0, GL_COLOR_MATERIAL, GL_NORMALIZE, GL_FOG):
            glEnable(feature)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glShadeModel(GL_SMOOTH)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (*self.sun_diffuse, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (*self.sun_ambient, 1.0))
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (*self.sun_ambient, 1.0))
        glClearColor(*self.sky_color, 1.0)
        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, (*self.sky_color, 1.0))
        glFogf(GL_FOG_START, self.fog_start)
        glFogf(GL_FOG_END, self.fog_end)

    def _build_scenery(self):
        self.elapsed = 0.0
        self.course = LoopCourse()
        self.jump_hills = [JumpHill(self.course, share * self.course.length, self.lanes[lane])
                           for share, lane in self.jump_places]
        self.hills = SnowHills(self.jump_hills, seed=28)
        self.forest = RoadsideForest(self.course, self.hills, seed=28)
        self.rides = self._create_rides()
        self.lap_rider = self.rides[1]
        self.lap_start = self.lap_rider.distance
        self.laps_done = 0
        self.tracks = [self._create_tracks(index) for index in range(len(self.rides))]
        self.spray = SnowSpray(self.hills, seed=28)
        self.snowfall = TravellingSnow(seed=28)
        self.santa = SantaCompanion(self.course, self.hills, self.rides, seed=28)
        self.rides[self.breakaway_rider].present = self.santa.present
        self.fans = SnowmanFans(self.course, self.hills, self.rides, *self.fans_stretch)
        self.igloo = self._create_igloo()
        self.christmas_tree = self._create_christmas_tree()
        self.closing_scene = ClosingScene(self.course, self.hills, *self.closing_place, self.music_length)
        self.forest.make_room(self.closing_scene.x, self.closing_scene.z, self.closing_scene.room_radius)
        self.penguins = PenguinVisitors(self.course, self.hills, self.rides, self.santa.present, self.forest.trees)
        self.ribbon_opener = RibbonOpener(self.rides[self.breakaway_rider], self.course, self.hills, self.rides,
                                          self.penguins)
        self.present_glance = PresentGlance(self.ribbon_opener)
        self.camera = RideCamera(self.course, self.hills, self.rides, self.jump_hills, self.santa,
                                 self.christmas_tree)
        self.fox_scenes = FoxScenes(self.course, self.hills, self.rides, self.igloo, self.closing_scene)
        self.bomb_visit = BombVisit(self.course, self.hills, self.rides, self.christmas_tree, self.huge_tree_place[0])

    def _create_tracks(self, rider):
        tracks_kind = LastingTracks if rider == self.lasting_tracks_rider else SnowTracks
        return tracks_kind(self.rides[rider], self.hills)

    def _create_igloo(self):
        distance, lane = self.igloo_place
        x, z = self.course.spot(distance, lane)
        track_x, track_z = self.course.spot(distance, 0.0)
        facing = math.degrees(math.atan2(track_x - x, track_z - z)) + self.igloo_turn
        igloo = SmokingIgloo(x, z, facing, self.hills, seed=28)
        self.forest.make_room(x, z, igloo.radius + 1.0)
        return igloo

    def _create_christmas_tree(self):
        distance, lane = self.huge_tree_place
        x, z = self.course.spot(distance, lane)
        height = self.forest.average_height() * self.huge_tree_growth
        tree = HugeChristmasTree(x, z, self.course.spot(distance, 0.0), self.course.heading(distance),
                                self.hills, self.forest.models, height, seed=28)
        self.forest.make_room(x, z, tree.crown_radius + 1.0)
        return tree

    def _create_rides(self):
        models = SnowScooterModels()
        rides = []
        for index, look in enumerate(winter_kid_looks()):
            scooter = SnowScooter(models, self.scooter_colors[index])
            own_hills = [hill for hill, (_, lane) in zip(self.jump_hills, self.jump_places) if lane == index]
            ride_kind = BreakawayRide if index == self.breakaway_rider else ScooterRide
            rides.append(ride_kind(scooter, ScooterRider(look, scooter), self.course, self.hills, self.lanes[index],
                                   self.head_starts[index], own_hills, phase=index * 2.1))
        return rides

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in self.lap_keys:
            self.trigger()
            self.requested_lap = self.lap_keys[event.key]

    def _jump_to_lap(self, lap):
        self.requested_lap = None
        if self.elapsed > 0.0 and self.laps_done >= lap - 1:
            self._build_scenery()
            self.warm_up()
        while self.laps_done < lap - 1:
            self._advance(self.fast_forward_step)
            self._count_laps()
        self.music.start(self.elapsed)
        self.skip_to(self.elapsed, round(self.elapsed * self.fps))
        self.log_frame("Jumped to lap %d " % lap)
        self.clock.tick()
        self.clock.tick()

    def step(self):
        if self.requested_lap is not None:
            self._jump_to_lap(self.requested_lap)
        delta_seconds = min(self.longest_frame, self.clock.get_time() / 1000.0)
        self._advance(delta_seconds)
        if self._count_laps():
            self.log_frame("Lap %d - done " % self.laps_done)
        self.music.update(delta_seconds)
        self._draw()
        if self.music.finished():
            self.running = False
            self._say_goodbye()

    def _process_events(self):
        super()._process_events()
        if not self.running:
            self._say_goodbye()

    def _say_goodbye(self):
        print("Demo duration " + self.time_text())
        print("Thanks for watching !")
        print("Happy New Year !!!", flush=True)

    def _count_laps(self):
        laps = int((self.lap_rider.distance - self.lap_start) / self.course.length)
        if laps <= self.laps_done:
            return False
        self.laps_done = laps
        if laps + 1 >= self.snowing_lap:
            self.snowfall.start()
        return True

    def _advance(self, delta_seconds):
        self.elapsed += delta_seconds
        for ride, tracks in zip(self.rides, self.tracks):
            ride.update(delta_seconds)
            tracks.update()
            if not ride.parked:
                self.spray.follow(ride, delta_seconds)
        self.spray.update(delta_seconds)
        self.santa.update(delta_seconds)
        self.fans.update(delta_seconds)
        self.penguins.update(delta_seconds)
        self.ribbon_opener.update(delta_seconds)
        self.igloo.update(delta_seconds)
        self.christmas_tree.update(delta_seconds)
        self.fox_scenes.update(self.elapsed, delta_seconds)
        if self.fox_scenes.chase_coming(self.elapsed):
            self.camera.watch_fox()
        self.camera.update(delta_seconds)
        self.present_glance.turn(self.camera)
        self.bomb_visit.update(delta_seconds, self.camera)
        self.closing_scene.update(delta_seconds, self.camera)
        self.snowfall.update(delta_seconds, self.camera.eye)

    def _draw_mirrored(self, view_cone):
        glLightfv(GL_LIGHT0, GL_POSITION, self.sun_direction)
        self.hills.draw()
        self.forest.draw_reflected(view_cone)
        self.christmas_tree.draw_branches()
        for ride, tracks in zip(self.rides, self.tracks):
            tracks.draw()
            if self.christmas_tree.reflects(ride):
                ride.draw()

    def _draw(self):
        eye, target, field_of_view = self.camera.eye, self.camera.target, self.camera.zoom
        view_cone = ViewCone(eye, target, field_of_view, self.width / self.height)
        self.christmas_tree.refresh_mirror(view_cone, self.rides, self._draw_mirrored)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(field_of_view, self.width / self.height, 0.1, self.view_distance)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(*eye, *target, 0.0, 1.0, 0.0)
        glLightfv(GL_LIGHT0, GL_POSITION, self.sun_direction)
        self.hills.draw()
        for tracks in self.tracks:
            tracks.draw()
        self.forest.draw(view_cone)
        self.fans.draw(view_cone)
        self.christmas_tree.draw(view_cone)
        for ride in self.rides:
            if ride.in_view(view_cone):
                ride.draw()
        self.santa.draw()
        self.penguins.draw()
        self.ribbon_opener.draw()
        self.igloo.draw(view_cone)
        self.fox_scenes.draw(view_cone)
        self.closing_scene.draw()
        self.spray.draw(eye, target)
        self.snowfall.draw(eye, target)
        self.music.draw_fade()


def main():
    args = [arg.lower() for arg in sys.argv[1:]]
    windowed = any(arg in ("w", "window", "windowed") for arg in args)
    triggered = any(arg in ("t", "trigger", "triggered") for arg in args)
    WinterDemo28(windowed=windowed, triggered=triggered).run()


if __name__ == "__main__":
    main()
