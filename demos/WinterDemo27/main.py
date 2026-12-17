import math
import os
import sys
import pygame
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib import Globals
from lib.pygame_demo import PygameDemo
from demos.WinterDemo26.land import Land
from demos.WinterDemo26.snow import Snow
from demos.WinterDemo26.vector_math import clamp01, ease, lerp
from demos.WinterDemo27.forest import Forest
from lib.people.child import Child
from lib.people.snowball_fight import SnowballFight
from lib.people.footprints import Footprints
from demos.WinterDemo27.stomped_caption import CaptionStomp, StompedCaption
from demos.WinterDemo27.snow_logo import SnowLogo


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
        self.caption_center = (1.7, 8.5)
        self.reveal_duration = 7.0
        self.reveal_height = 11.0
        self.reveal_distance = 2.5
        self.reveal_turns = 1.0
        self.reveal_start_eye = None
        self.blink_delay = 0.3
        self.blink_count = 5
        self.blink_period = 0.7
        self.logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common", "k&a+.png")
        self.logo_width = 3.5
        self.logo_opacity_range = (0.3, 0.7)
        self.logo_gap = 0.5
        self.logo_fade = 0.5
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
        self.elapsed = 0.0
        self.music_end = None
        self.thanks_printed = False
        self.eye = (0.0, self.sway_height, self.sway_radius)
        self.target = self.look_at
        self._load_music()
        self._init_gl()
        self._build_scenery()
        self._start_music()
        self.clock.tick()

    def _build_scenery(self):
        self.land = Land(extent=200.0, resolution=100, seed=7, stretch=7.0)
        self.forest = Forest(self.land, self.clearing_spot)
        self.snowball_fight = SnowballFight(self._create_children(), self.land.surface_height,
                                            self.meadow_center, seed=27)
        self.footprints = Footprints()
        for thrower in self.snowball_fight.throwers:
            thrower.footprints = self.footprints
        caption = StompedCaption(*self.caption_center)
        self.caption_stomp = CaptionStomp(self.snowball_fight, caption, self.land.surface_height)
        self.logo = SnowLogo(self.logo_path, caption.row_right(len(caption.rows) - 1),
                             caption.bottom_z + self.logo_gap, self.logo_width, self.land.surface_height)
        self.snow = Snow(220, (-22.0, 22.0, -20.0, 20.0, -1.5, 18.0))

    def _create_children(self):
        placements = (((-0.6, 1.2), (3.4, -1.4), "right",
                       dict(coat_color=(0.80, 0.16, 0.14), trouser_color=(0.16, 0.22, 0.45),
                            cap_color=(0.95, 0.80, 0.20), mitten_color=(0.20, 0.55, 0.25), build=0.8, seed=1)),
                      ((3.4, -1.4), (-0.6, 1.2), "left",
                       dict(coat_color=(0.18, 0.42, 0.78), trouser_color=(0.25, 0.25, 0.28),
                            cap_color=(0.85, 0.20, 0.45), mitten_color=(0.90, 0.85, 0.30), build=1.0, seed=2)),
                      ((2.6, 2.4), (-0.6, 1.2), "right",
                       dict(coat_color=(0.25, 0.60, 0.30), trouser_color=(0.45, 0.20, 0.18),
                            cap_color=(0.20, 0.30, 0.70), mitten_color=(0.85, 0.30, 0.15), build=1.35,
                            size=1.1, seed=3)))
        children = []
        for (x, z), (look_x, look_z), throwing_side, look in placements:
            facing = math.degrees(math.atan2(look_x - x, look_z - z))
            child = Child(x, self.land.surface_height(x, z), z, facing=facing, **look)
            children.append((child, throwing_side))
        return children

    def _load_music(self):
        try:
            pygame.mixer.init()
            pygame.mixer.music.load(os.path.join(self.resources, self.music_file))
            pygame.mixer.music.set_volume(self.music_volume)
        except pygame.error:
            pass

    def _start_music(self):
        try:
            pygame.mixer.music.play()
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

    def _forest_scene(self):
        self.eye = self._sway_eye(self.elapsed)
        self.target = self.look_at

    def _reveal_scene(self):
        if self.reveal_start_eye is None:
            self.reveal_start_eye = self.eye
        progress = ease((self.elapsed - self.caption_stomp.leave_time) / self.reveal_duration)
        caption_x, caption_y, caption_z = self.caption_stomp.caption_center()
        center = (caption_x, caption_y, caption_z + self.reveal_target_shift)
        start_offset = tuple(eye - middle for eye, middle in zip(self.reveal_start_eye, center))
        start_distance = math.hypot(start_offset[0], start_offset[2])
        start_angle = math.atan2(start_offset[0], start_offset[2])
        sweep = (-start_angle + math.pi) % math.tau - math.pi + math.tau * self.reveal_turns
        angle = start_angle + sweep * progress
        distance = start_distance + (self.reveal_distance - start_distance) * progress
        height = start_offset[1] + (self.reveal_height - start_offset[1]) * progress
        self.eye = (center[0] + math.sin(angle) * distance, center[1] + height, center[2] + math.cos(angle) * distance)
        self.target = lerp(self.look_at, center, progress)

    def _blinking_for(self):
        if self.caption_stomp.leave_time is None:
            return 0.0
        return self.elapsed - self.caption_stomp.leave_time - self.reveal_duration - self.blink_delay

    def _logo_opacity(self):
        shown_for = self._blinking_for() - self.blink_count * self.blink_period * 0.5
        if shown_for <= 0.0:
            return 0.0
        faintest, strongest = self.logo_opacity_range
        return ease(shown_for / self.logo_fade) * (faintest + (strongest - faintest) * self._caption_highlight())

    def _caption_highlight(self):
        blinking_for = self._blinking_for()
        if blinking_for <= 0.0:
            return 0.0
        return 0.5 - 0.5 * math.cos(math.tau * blinking_for / self.blink_period)

    def _play_scene(self):
        self.caption_stomp.update(self.elapsed)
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
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        gluLookAt(self.eye[0], self.eye[1], self.eye[2],
                  self.target[0], self.target[1], self.target[2], 0.0, 1.0, 0.0)
        glLightfv(GL_LIGHT0, GL_POSITION, (0.5, 1.0, 0.6, 0.0))
        self.land.draw()
        self.footprints.draw()
        self.caption_stomp.caption_footprints.draw(self._caption_highlight())
        self.logo.draw(self._logo_opacity())
        self.forest.draw()
        self.snowball_fight.draw()
        self.snow.draw()
        ending_darkness = self._ending_darkness()
        if ending_darkness > 0.0:
            self._draw_fade_to_black(ending_darkness)

    def on_pause(self):
        try:
            pygame.mixer.music.pause()
        except pygame.error:
            pass

    def on_start(self):
        try:
            pygame.mixer.music.unpause()
        except pygame.error:
            pass

    def step(self):
        delta_seconds = self.clock.get_time() / 1000.0
        self.elapsed += delta_seconds
        self.snow.update(delta_seconds)
        self.snowball_fight.update(delta_seconds)
        self._play_scene()
        self._note_music_end()
        self._finish_when_dark()
        self._draw()


def main():
    args = [arg.lower() for arg in sys.argv[1:]]
    windowed = any(arg in ("w", "window", "windowed") for arg in args)
    triggered = any(arg in ("t", "trigger", "triggered") for arg in args)
    WinterDemo27(windowed=windowed, triggered=triggered).run()


if __name__ == "__main__":
    main()
