import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective

from demos.WinterDemo28.ride_camera import RideCamera
from demos.WinterDemo28.roadside_forest import RoadsideForest
from lib.pygame_demo import PygameDemo
from lib.winter_demo.breakaway_ride import BreakawayRide
from lib.winter_demo.demo_music import DemoMusic
from lib.winter_demo.loop_course import LoopCourse
from lib.winter_demo.penguin_visitors import PenguinVisitors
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
        self.snowing_lap = 3
        self.igloo_place = (45.0, -11.5)
        self.igloo_turn = -20.0
        self.music_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "Xmas_Funs.mp3")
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
        self.course = LoopCourse()
        self.jump_hills = [JumpHill(self.course, share * self.course.length, self.lanes[lane])
                           for share, lane in self.jump_places]
        self.hills = SnowHills(self.jump_hills, seed=28)
        self.forest = RoadsideForest(self.course, self.hills, seed=28)
        self.rides = self._create_rides()
        self.lap_rider = self.rides[1]
        self.lap_start = self.lap_rider.distance
        self.laps_done = 0
        self.tracks = [SnowTracks(ride, self.hills) for ride in self.rides]
        self.spray = SnowSpray(self.hills, seed=28)
        self.snowfall = TravellingSnow(seed=28)
        self.santa = SantaCompanion(self.course, self.hills, self.rides, seed=28)
        self.rides[self.breakaway_rider].present = self.santa.present
        self.fans = SnowmanFans(self.course, self.hills, self.rides, *self.fans_stretch)
        self.igloo = self._create_igloo()
        self.penguins = PenguinVisitors(self.course, self.hills, self.rides, self.santa.present, self.forest.trees)
        self.camera = RideCamera(self.course, self.hills, self.rides, self.jump_hills, self.santa)

    def _create_igloo(self):
        distance, lane = self.igloo_place
        x, z = self.course.spot(distance, lane)
        track_x, track_z = self.course.spot(distance, 0.0)
        facing = math.degrees(math.atan2(track_x - x, track_z - z)) + self.igloo_turn
        igloo = SmokingIgloo(x, z, facing, self.hills, seed=28)
        self.forest.make_room(x, z, igloo.radius + 1.0)
        return igloo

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

    def step(self):
        delta_seconds = min(self.longest_frame, self.clock.get_time() / 1000.0)
        self._advance(delta_seconds)
        self._count_laps()
        self.music.update(delta_seconds)
        self._draw()
        if self.music.finished():
            self.running = False

    def _count_laps(self):
        laps = int((self.lap_rider.distance - self.lap_start) / self.course.length)
        if laps > self.laps_done:
            self.laps_done = laps
            self.log_frame("Lap %d " % laps)
            if laps + 1 >= self.snowing_lap:
                self.snowfall.start()

    def _advance(self, delta_seconds):
        for ride, tracks in zip(self.rides, self.tracks):
            ride.update(delta_seconds)
            tracks.update()
            if not ride.parked:
                self.spray.follow(ride, delta_seconds)
        self.spray.update(delta_seconds)
        self.santa.update(delta_seconds)
        self.fans.update(delta_seconds)
        self.penguins.update(delta_seconds)
        self.igloo.update(delta_seconds)
        self.camera.update(delta_seconds)
        self.snowfall.update(delta_seconds, self.camera.eye)

    def _draw(self):
        eye, target, field_of_view = self.camera.eye, self.camera.target, self.camera.field_of_view.value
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
        view_cone = ViewCone(eye, target, field_of_view, self.width / self.height)
        self.forest.draw(view_cone)
        self.fans.draw(view_cone)
        for ride in self.rides:
            ride.draw()
        self.santa.draw()
        self.penguins.draw()
        self.igloo.draw(view_cone)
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
