import math
import os
import random
import sys
import pygame
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib import Globals
from lib.pygame_demo import PygameDemo
from lib.winter_demo.gingerbread_hut import GingerbreadHut
from lib.winter_demo.land import Land
from lib.winter_demo.snow import Snow
from lib.winter_demo.snowman2 import Snowman2, Snowman2Models
from lib.winter_demo.vector_math import clamp01, ease
from demos.WinterDemo27.forest import Forest
from demos.WinterDemo27.forest_path import ForestPath
from demos.WinterDemo27.fox_outings import FoxOutings
from demos.WinterDemo27.front_forest import FrontForest
from demos.WinterDemo27.kids_close_up import KidsCloseUp
from demos.WinterDemo27.opening_ride import OpeningRide
from demos.WinterDemo27.view_cone import ViewCone
from lib.people.child import Child
from lib.people.cloth import HerringboneCloth, NordicCloth
from lib.people.snowball_fight import SnowballFight
from lib.people.footprints import Footprints
from demos.WinterDemo27.stomped_caption import CaptionStomp, StompedCaption
from demos.WinterDemo27.snow_logo import SnowLogo
from demos.WinterDemo27.camera_path import CameraPath
from demos.WinterDemo27.camera_tour import CameraTour
from demos.WinterDemo27.ice_caption import IceCaption
from demos.WinterDemo27.snowman_target import SnowmanTarget
from demos.WinterDemo27.snow_hill import SnowHill
from demos.WinterDemo27.sled_party import SledParty
from demos.WinterDemo27.penguin_parade import PenguinParade
from demos.WinterDemo27.sky_sleigh import SkySleighGlide
from demos.WinterDemo27.caption_light_wave import CaptionLightWave
from demos.WinterDemo27.comet import Comet
from demos.WinterDemo27.lens_snow import LensSnow
from demos.WinterDemo27.lens_snowball import LensSnowball
from demos.WinterDemo27.santa_sky import SantaSky
from demos.WinterDemo27.sleigh_dust import SleighDust
from demos.WinterDemo27.sky_present import SkyPresent
from demos.WinterDemo27.present_gathering import PresentGathering
from demos.WinterDemo27.present_finale import PresentFinale
from lib.winter_demo.santa_ride import SantaRide


class WinterDemo27(PygameDemo):
    def __init__(self, windowed=False, triggered=False):
        super().__init__(1100, 700, "Winter Demo 27", fps=60, opengl=True,
                         windowed=windowed, triggered=triggered)

    def setup(self):
        self.sky_color = (0.66, 0.76, 0.86)
        self.sun_diffuse = (1.0, 0.98, 0.92)
        self.sun_ambient = (0.35, 0.40, 0.48)
        self.field_of_view = 55.0
        self.view_distance = 220.0
        self.fog_start = 30.0
        self.fog_end = 80.0
        self.clearing_spot = (1.7, 0.0)
        self.meadow_center = (1.8, 0.7)
        self.snowman_count = 10
        self.snowman_arc_radius = 5.2
        self.snowman_scale = 0.5
        self.snowman_sink = 0.6
        self.snowman_height_spread = 0.2
        self.two_ball_snowmen = (2, 7)
        self.hatless_snowmen = (0, 4, 8)
        self.noseless_tallest_count = 2
        self.hat_band_colors = {6: (0.78, 0.12, 0.14)}
        self.snowman_seed = 10
        self.hut_spot = (28.0, -8.0)
        self.hut_size = 1.2
        self.hut_facing = -44.0
        self.hut_lift = 0.35
        self.opening_duration = 7.0
        self.path_end = (1.0, 17.8)
        self.front_meadow_center = (1.7, 6.0)
        self.hill_spot = (-31.0, -35.0)
        self.hill_heading = 45.0
        self.first_sled_ride = 13.0
        self.sledder_scale = 1.3
        self.caption_center = (1.7, 8.5)
        self.reveal_approach = 2.5
        self.reveal_along_snowmen = 5.0
        self.reveal_rise = 4.0
        self.reveal_duration = self.reveal_approach + self.reveal_along_snowmen + self.reveal_rise
        self.reveal_height = 11.0
        self.reveal_distance = 2.5
        self.fly_by_radius = 2.2
        self.second_meadow_angle = 180.0
        self.second_meadow_distance = 2.2
        self.second_meadow_radius = 1.5
        self.return_fight_angles = (300.0, 60.0, 180.0)
        self.fly_by_height = 1.7
        self.fly_by_look_height = 1.0
        self.fly_by_look_lead = 15.0
        self.fly_by_stops = 5
        self.blink_delay = 0.3
        self.blink_count = 5
        self.blink_period = 0.7
        self.logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common", "k&a+.png")
        self.logo_width = 3.5
        self.logo_opacity_range = (0.3, 0.7)
        self.logo_gap = 0.5
        self.logo_fade = 0.5
        self.ice_caption_delay = 0.0
        self.caption_pulse_fade = 0.4
        self.lean_hold = 0.5
        self.lean_duration = 4.0
        self.lean_eye_height = 5.5
        self.lean_eye_distance = 9.5
        self.lean_target_z = 3.5
        self.lean_target_height = 0.6
        self.penguin_lane_behind_caption = 1.3
        self.penguin_start_x = -11.0
        self.penguin_exit_x = 15.0
        self.sleigh_delay = 5.0
        self.sleigh_size = 1.6
        self.sleigh_speed = 24.0
        self.sleigh_body_color = (0.55, 0.20, 0.10)
        self.reindeer_brightness = 0.6
        self.sway_before_flights = (2.0, 0.5)
        self.caption_wave_leg = 0
        self.present_drop_leg = 1
        self.dust_leg = 2
        self.present_drop_lift = 1.0
        self.present_flight_time = 2.5
        self.finale_pause = 0.7
        self.greeting_font = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "resources",
                                          "moduley.otf")
        self.sleigh_flights = ((0.0, (42.0, 10.5, -25.0), (-42.0, 10.5, -25.0)),
                               (4.0, (-42.0, 10.5, -25.0), (62.0, 12.5, -60.0)),
                               (5.0, (58.0, 11.5, -42.0), (-58.0, 11.5, -42.0)))
        self.reveal_target_shift = 0.8
        self.sway_radius = 16.0
        self.sway_height = 5.0
        self.sway_angle = 35.0
        self.sway_speed = 0.25
        self.look_at = (1.7, 1.0, 0.0)
        self.ending_fade = 2.0
        self.music_start_grace = 1.0
        self.resources = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources")
        self.music_file = "dzisiaj.mp3"
        self.music_volume = 1.0
        self._reset_timeline()
        self._init_gl()
        self.render_paused()
        pygame.display.flip()
        self._load_music()
        self._build_scenery()
        self.synchronized_start = True
        self.jump_requested = False
        self.red_hat_lead = 2.0
        self.fast_forward_step = 1.0 / 30.0

    def _reset_timeline(self):
        self.elapsed = 0.0
        self.music_end = None
        self.thanks_printed = False
        self.last_penguin_reported = False
        self.reveal_path = None
        self.eye = (0.0, self.sway_height, self.sway_radius)
        self.target = self.look_at

    def _build_scenery(self):
        self.land = Land(extent=200.0, resolution=100, seed=7, stretch=7.0)
        self.forest = Forest(self.land, self.clearing_spot)
        self.gingerbread_hut = GingerbreadHut(*self.hut_spot, self.land.surface_height(*self.hut_spot) + self.hut_lift,
                                              size=self.hut_size, facing=self.hut_facing)
        self.forest_path = ForestPath(self.path_end, self.hut_spot, self.land, seed=27)
        self.opening_ride = OpeningRide(self.forest_path, self.land.surface_height, self.opening_duration)
        self.fox_outings = FoxOutings(self.forest_path, self.land, self.gingerbread_hut)
        self.front_forest = FrontForest(self.land, self.forest_path, self.front_meadow_center, self.forest.models, seed=27)
        self.snow_hill = SnowHill(self.hill_spot, self.hill_heading, self.land, seed=27)
        self.sled_party = SledParty(self.snow_hill, self._create_sledders(), self.first_sled_ride)
        self.snowmen = self._create_snowman_arc()
        self.snowball_fight = SnowballFight(self._create_children(), self.land.surface_height,
                                            self.meadow_center, seed=27)
        self.lens_snowball = LensSnowball(self.snowball_fight, LensSnow(self.width / self.height, seed=27))
        self.kids_close_up = KidsCloseUp(self.meadow_center, self.land.surface_height, self.opening_duration)
        self.footprints = Footprints()
        for thrower in self.snowball_fight.throwers:
            thrower.footprints = self.footprints
        caption = StompedCaption(*self.caption_center)
        self.caption_stomp = CaptionStomp(self.snowball_fight, caption, self.land.surface_height,
                                          self._return_fight_spots(),
                                          self.reveal_approach + self.reveal_along_snowmen,
                                          self._second_meadow_center(),
                                          [SnowmanTarget(snowman) for snowman in self.snowmen])
        self.logo = SnowLogo(self.logo_path, caption.row_right(len(caption.rows) - 1),
                             caption.bottom_z + self.logo_gap, self.logo_width, self.land.surface_height)
        self.ice_caption = IceCaption(caption, self.land.surface_height, seed=27)
        camera_position, _ = self._lean_view()
        self.penguin_parade = PenguinParade(caption.top_z - self.penguin_lane_behind_caption, self.penguin_start_x,
                                            camera_position[0], self.penguin_exit_x, self.land.surface_height,
                                            camera_position)
        santa_ride = SantaRide(camera_position[0], 0.0, 0.0, size=self.sleigh_size, seed=27)
        santa_ride.sleigh.repaint(self.sleigh_body_color)
        santa_ride.reindeer.darken(self.reindeer_brightness)
        self.sky_sleigh = SkySleighGlide(santa_ride, self._sleigh_flight_points(camera_position[0]), self.sleigh_speed)
        self.caption_light_wave = CaptionLightWave(self.ice_caption, self.sky_sleigh, self.caption_wave_leg)
        self.santa_sky = SantaSky(self.sky_sleigh, self.sky_color, self.field_of_view,
                                  self.width / self.height)
        self.sleigh_dust = SleighDust(self.sky_sleigh, self.dust_leg, self.field_of_view, seed=27)
        self.camera_tour = self._plan_camera_tour()
        self.comet = Comet(self.width / self.height)
        self.sky_present = SkyPresent(self._second_meadow_center(), self.land.surface_height,
                                      self.present_flight_time, seed=27)
        self.present_gathering = PresentGathering(self.snowball_fight, self._second_meadow_center())
        self.finale = PresentFinale(self.sleigh_delay + self.sky_sleigh.duration() + self.finale_pause, self.sky_present,
                                    self.present_gathering, self.camera_tour, self.snowmen, self.land.surface_height,
                                    self.greeting_font, self.field_of_view, self.width / self.height)
        self.snow = Snow(220, (-22.0, 22.0, -20.0, 20.0, -1.5, 18.0))

    def _second_meadow_center(self):
        x, _, z = self._point_around_clearing(self.second_meadow_angle, self.second_meadow_distance, 0.0)
        return x, z

    def _sleigh_flight_points(self, center_x):
        def shifted(point):
            return center_x + point[0], point[1], point[2]
        return [(pause_before, shifted(start), shifted(end)) for pause_before, start, end in self.sleigh_flights]

    def _plan_camera_tour(self):
        *pair, last_penguin = self.penguin_parade.walkers
        tour = CameraTour(pair, self._second_meadow_center(), (last_penguin.end_x, last_penguin.start[1]),
                          self.land.surface_height, self.sleigh_delay + self.sky_sleigh.leg_end(0),
                          last_penguin.wave_start())
        for leg_index, camera_back, sway_time in zip((1, 2), (tour.kids_end, tour.wave_end), self.sway_before_flights):
            self.sky_sleigh.hold_leg_until(leg_index, camera_back + sway_time - self.sleigh_delay)
        return tour

    def _return_fight_spots(self):
        center_x, center_z = self._second_meadow_center()
        spots = []
        for angle in self.return_fight_angles:
            spots.append((center_x + math.sin(math.radians(angle)) * self.second_meadow_radius,
                          center_z + math.cos(math.radians(angle)) * self.second_meadow_radius))
        return spots

    def _create_snowman_arc(self):
        center_x, center_z = self.clearing_spot
        models = Snowman2Models()
        random_generator = random.Random(self.snowman_seed)
        snowmen = []
        for index in range(self.snowman_count):
            angle = math.radians(90.0 + 180.0 * index / (self.snowman_count - 1))
            x = center_x + math.sin(angle) * self.snowman_arc_radius
            z = center_z + math.cos(angle) * self.snowman_arc_radius
            scale = self.snowman_scale * random_generator.uniform(1.0 - self.snowman_height_spread,
                                                                  1.0 + self.snowman_height_spread)
            ground = self.land.surface_height(x, z) - self.snowman_sink * scale
            ball_count = 2 if index in self.two_ball_snowmen else 3
            snowmen.append(Snowman2(x, z, ground, models, scale=scale, facing=math.degrees(angle) + 180.0,
                                   ball_count=ball_count, with_hat=index not in self.hatless_snowmen,
                                    seed=index, band_color=self.hat_band_colors.get(index)))
        for snowman in sorted(snowmen, key=Snowman2.height, reverse=True)[:self.noseless_tallest_count]:
            snowman.with_nose = False
        return snowmen

    def _child_looks(self):
        return (dict(coat_color=(0.80, 0.16, 0.14), trouser_color=(0.16, 0.22, 0.45),
                     cap_color=(0.95, 0.80, 0.20), mitten_color=(0.20, 0.55, 0.25), build=0.8, seed=1,
                     cloth=NordicCloth((0.96, 0.95, 0.91)), egg_head=1.0),
                dict(coat_color=(0.46, 0.37, 0.28), trouser_color=(0.25, 0.25, 0.28),
                     cap_color=(0.85, 0.20, 0.45), mitten_color=(0.90, 0.85, 0.30), build=1.0, seed=2,
                     coat_style="duffle", cloth=HerringboneCloth()),
                dict(coat_color=(0.82, 0.16, 0.62), trouser_color=(0.45, 0.20, 0.18),
                     cap_color=(0.20, 0.30, 0.70), mitten_color=(0.85, 0.30, 0.15), build=1.35,
                     size=1.1, seed=3, hair_color=(0.74, 0.22, 0.07), freckles=True))

    def _create_children(self):
        placements = (((-0.6, 1.2), (3.4, -1.4), "right"),
                      ((3.4, -1.4), (-0.6, 1.2), "left"),
                      ((2.6, 2.4), (-0.6, 1.2), "right"))
        children = []
        for ((x, z), (look_x, look_z), throwing_side), look in zip(placements, self._child_looks()):
            facing = math.degrees(math.atan2(look_x - x, look_z - z))
            child = Child(x, self.land.surface_height(x, z), z, facing=facing, **look)
            children.append((child, throwing_side))
        return children

    def _create_sledders(self):
        sledders = [Child(0.0, 0.0, 0.0, model_name="child_light", **look) for look in self._child_looks()]
        for sledder in sledders:
            sledder.size *= self.sledder_scale
        return sledders

    def _load_music(self):
        try:
            pygame.mixer.init()
            pygame.mixer.music.load(os.path.join(self.resources, self.music_file))
            pygame.mixer.music.set_volume(self.music_volume)
        except pygame.error:
            pass

    def start_music(self, from_second=0.0):
        try:
            pygame.mixer.music.play(start=from_second)
        except pygame.error:
            pass

    def _music_playing(self):
        try:
            return pygame.mixer.music.get_busy()
        except pygame.error:
            return False

    def _init_gl(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glShadeModel(GL_SMOOTH)
        glEnable(GL_NORMALIZE)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (*self.sun_diffuse, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (*self.sun_ambient, 1.0))
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (*self.sun_ambient, 1.0))
        glClearColor(*self.sky_color, 1.0)
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, (*self.sky_color, 1.0))
        glFogf(GL_FOG_START, self.fog_start)
        glFogf(GL_FOG_END, self.fog_end)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.field_of_view, self.width / self.height, 0.1, self.view_distance)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

    def _sway_eye(self, moment):
        orbit = math.radians(self.sway_angle * math.sin(moment * self.sway_speed))
        return (math.sin(orbit) * self.sway_radius, self.sway_height, math.cos(orbit) * self.sway_radius)

    def _story_time(self):
        return self.elapsed - self.opening_duration

    def _forest_scene(self):
        if self.elapsed >= self.kids_close_up.circling_start and self.kids_close_up.step_back_start is None:
            circling_duration = self.snowball_fight.run_circles(self.kids_close_up.circle_count)
            self.kids_close_up.step_back_after(self.elapsed + circling_duration)
        landing_view = (self._sway_eye(self._story_time()), self.look_at)
        self.eye, self.target = self.kids_close_up.view(self.elapsed, landing_view)
        if not self.opening_ride.finished(self.elapsed):
            self.eye, self.target = self.opening_ride.view(self.elapsed, (self.eye, self.target))

    def _point_around_clearing(self, angle_degrees, radius, height):
        center_x, center_z = self.clearing_spot
        x = center_x + math.sin(math.radians(angle_degrees)) * radius
        z = center_z + math.cos(math.radians(angle_degrees)) * radius
        return x, self.land.surface_height(x, z) + height, z

    def _fly_by_keyframes(self, start_time):
        keyframes = []
        for stop in range(self.fly_by_stops):
            angle = 90.0 + 180.0 * stop / (self.fly_by_stops - 1)
            time = start_time + self.reveal_along_snowmen * stop / (self.fly_by_stops - 1)
            eye = self._point_around_clearing(angle, self.fly_by_radius, self.fly_by_height)
            target = self._point_around_clearing(angle + self.fly_by_look_lead, self.snowman_arc_radius,
                                                 self.fly_by_look_height)
            keyframes.append((time, eye, target))
        return keyframes

    def _build_reveal_path(self):
        caption_x, caption_y, caption_z = self.caption_stomp.caption_center()
        caption_view = (caption_x, caption_y, caption_z + self.reveal_target_shift)
        overhead_eye = (caption_view[0], caption_view[1] + self.reveal_height, caption_view[2] + self.reveal_distance)
        keyframes = [(0.0, self.eye, self.target)]
        keyframes += self._fly_by_keyframes(self.reveal_approach)
        keyframes.append((self.reveal_duration, overhead_eye, caption_view))
        return CameraPath(keyframes)

    def _reveal_scene(self):
        if self.reveal_path is None:
            self.reveal_path = self._build_reveal_path()
            self.fox_outings.run_behind_snowmen(self.clearing_spot, self.snowman_arc_radius,
                                                self.elapsed + self.reveal_approach)
        self.eye, self.target = self.reveal_path.view(self._story_time() - self.caption_stomp.leave_time)
        leaning_for = self._leaning_for()
        if leaning_for > 0.0:
            lean = ease(leaning_for / self.lean_duration)
            lean_eye, lean_target = self._lean_view()
            self.eye = tuple(start + (end - start) * lean for start, end in zip(self.eye, lean_eye))
            self.target = tuple(start + (end - start) * lean for start, end in zip(self.target, lean_target))
            self.eye, self.target = self.camera_tour.view(leaning_for, (self.eye, self.target))

    def _drop_present_from_sleigh(self):
        if self.sky_present.launched() or self.sky_sleigh.leg_index != self.present_drop_leg:
            return
        leg = self.sky_sleigh.legs[self.present_drop_leg]
        over_kids = (self.sky_present.target[0] - leg.start[0]) / (leg.end[0] - leg.start[0])
        if self.sky_sleigh.progress >= over_kids:
            ride = self.sky_sleigh.ride
            self.sky_present.launch((ride.x, ride.y + self.present_drop_lift * ride.size, ride.z))

    def _report_last_penguin_midway(self):
        last_walker = self.penguin_parade.walkers[-1]
        if not self.last_penguin_reported and last_walker.arrived:
            self.last_penguin_reported = True
            print("last penguin stopped at screen center, duration " + str(Globals.get_duration()))

    def _leaning_for(self):
        return self._ice_caption_for() - self.ice_caption.duration() - self.lean_hold

    def _lean_view(self):
        caption_x, caption_y, caption_z = self.caption_stomp.caption_center()
        eye = (caption_x, caption_y + self.lean_eye_height, caption_z + self.lean_eye_distance)
        target_x = self.clearing_spot[0]
        target = (target_x, self.land.surface_height(target_x, self.lean_target_z) + self.lean_target_height,
                  self.lean_target_z)
        return eye, target

    def _blinking_for(self):
        if self.caption_stomp.leave_time is None:
            return 0.0
        return self._story_time() - self.caption_stomp.leave_time - self.reveal_duration - self.blink_delay

    def _logo_opacity(self):
        shown_for = self._blinking_for() - self.blink_count * self.blink_period * 0.5
        if shown_for <= 0.0:
            return 0.0
        faintest, strongest = self.logo_opacity_range
        return ease(shown_for / self.logo_fade) * (faintest + (strongest - faintest) * self._pulse())

    def _ice_caption_for(self):
        if self.caption_stomp.leave_time is None:
            return -1.0
        return self._blinking_for() - self.blink_count * self.blink_period - self.ice_caption_delay

    def _caption_highlight(self):
        return self._pulse() * (1.0 - ease(self._ice_caption_for() / self.caption_pulse_fade))

    def _pulse(self):
        blinking_for = self._blinking_for()
        if blinking_for <= 0.0:
            return 0.0
        return 0.5 - 0.5 * math.cos(math.tau * blinking_for / self.blink_period)

    def _play_scene(self):
        self.caption_stomp.update(self._story_time())
        if self.caption_stomp.leave_time is None:
            self._forest_scene()
        else:
            self._reveal_scene()

    def _note_music_end(self):
        if self.music_end is None and self.elapsed > self.music_start_grace and not self._music_playing():
            self.music_end = self.elapsed

    def _ending_darkness(self):
        if self.music_end is None:
            return 0.0
        return clamp01((self.elapsed - self.music_end) / self.ending_fade)

    def _finish_when_dark(self):
        if self.music_end is None:
            return
        if not self.thanks_printed:
            print("thanks for watching, duration " + str(Globals.get_duration()))
            self.thanks_printed = True
        if self._ending_darkness() >= 1.0:
            self.running = False

    def _draw_fade_to_black(self, opacity):
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0.0, 1.0, 0.0, 1.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glPushAttrib(GL_ENABLE_BIT)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.0, 0.0, 0.0, opacity)
        glBegin(GL_QUADS)
        glVertex2f(0.0, 0.0)
        glVertex2f(1.0, 0.0)
        glVertex2f(1.0, 1.0)
        glVertex2f(0.0, 1.0)
        glEnd()
        glPopAttrib()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

    def _draw(self):
        self.santa_sky.apply()
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.santa_sky.draw(self.eye, self.target)
        self.comet.draw(self.elapsed)
        glLoadIdentity()
        gluLookAt(self.eye[0], self.eye[1], self.eye[2],
                  self.target[0], self.target[1], self.target[2], 0.0, 1.0, 0.0)
        glLightfv(GL_LIGHT0, GL_POSITION, (0.5, 1.0, 0.6, 0.0))
        if not self.finale.covers_screen():
            self._draw_scenery()
        self.finale.draw()
        self.snow.draw()
        self.lens_snowball.lens_snow.draw()
        ending_darkness = self._ending_darkness()
        if ending_darkness > 0.0:
            self._draw_fade_to_black(ending_darkness)

    def _draw_scenery(self):
        view_cone = ViewCone(self.eye, self.target, self.field_of_view, self.width / self.height)
        self.land.draw()
        self.forest_path.draw()
        self.footprints.draw()
        self.caption_stomp.caption_footprints.draw(self._caption_highlight())
        self.logo.draw(self._logo_opacity())
        self.forest.draw(view_cone)
        self.front_forest.draw(view_cone)
        self.sleigh_dust.draw(self.eye, self.target)
        self.fox_outings.draw(view_cone)
        self.gingerbread_hut.draw()
        self.snow_hill.draw()
        if self.sled_party.in_view(view_cone):
            self.sled_party.draw()
        for snowman in self.snowmen:
            snowman.draw()
        self.snowball_fight.draw()
        self.lens_snowball.draw()
        self.penguin_parade.draw()
        self.sky_sleigh.draw()
        self.sky_present.draw()
        self.ice_caption.draw()
        self.caption_light_wave.draw(self.eye, self.target)

    def warm_up(self):
        self._draw()
        self.logo.draw(1.0)
        for placed_letter in self.ice_caption.placed_letters:
            placed_letter.draw(0.0)
        for walker in self.penguin_parade.walkers:
            walker.penguin.draw()
        self.sky_sleigh.ride.draw()
        self.sled_party.draw()
        self.fox_outings.fox.draw()
        self.sky_present.prepare()
        self.finale.prepare()
        self.lens_snowball.lens_snow.prepare()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_2, pygame.K_KP2):
            self.trigger()
            self.jump_requested = True

    def _jump_to_red_hat_penguin(self):
        self.jump_requested = False
        arrival = self.camera_tour.kids_end - self.red_hat_lead
        if self._leaning_for() >= arrival:
            self._reset_timeline()
            self._build_scenery()
            self.warm_up()
        while self._leaning_for() < arrival:
            self._advance(self.fast_forward_step)
        self.start_music(self.elapsed)
        self.skip_to(self.elapsed, round(self.elapsed * self.fps))
        self.clock.tick()
        self.clock.tick()

    def step(self):
        if self.jump_requested:
            self._jump_to_red_hat_penguin()
        self._advance(self.clock.get_time() / 1000.0)
        self._note_music_end()
        self._finish_when_dark()
        self._draw()

    def _advance(self, delta_seconds):
        self.elapsed += delta_seconds
        self.snow.update(delta_seconds)
        self.snowball_fight.update(delta_seconds)
        self._play_scene()
        self.lens_snowball.update(self.elapsed, self.eye, self.target, delta_seconds)
        self.sled_party.update(self.elapsed)
        self.fox_outings.update(self.elapsed, self.eye, delta_seconds)
        self.ice_caption.update(self._ice_caption_for(), delta_seconds)
        self.penguin_parade.update(self._leaning_for(), self.eye)
        self.sky_sleigh.update(self._leaning_for() - self.sleigh_delay, delta_seconds)
        self.santa_sky.update(self._leaning_for() - self.sleigh_delay)
        self.sleigh_dust.update(self.eye, self.target, delta_seconds)
        self._drop_present_from_sleigh()
        self.sky_present.update(delta_seconds)
        if self.sky_present.landed and not self.present_gathering.started:
            self.present_gathering.start()
        self.finale.update(self._leaning_for())
        self.present_gathering.update(delta_seconds)
        self._report_last_penguin_midway()


def main():
    args = [arg.lower() for arg in sys.argv[1:]]
    windowed = any(arg in ("w", "window", "windowed") for arg in args)
    triggered = any(arg in ("t", "trigger", "triggered") for arg in args)
    WinterDemo27(windowed=windowed, triggered=triggered).run()


if __name__ == "__main__":
    main()
