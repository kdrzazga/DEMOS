import os
import sys
import math
from pygame.locals import K_1, K_2, K_d, K_f, K_t
from OpenGL.GL import GL_AMBIENT, GL_DIFFUSE, GL_LIGHT0, glClearColor, glLightfv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from lib.big_screen import BigScreen
from lib.model_viewer import ModelViewer


class BigScreenTest(ModelViewer):
    def __init__(self):
        super().__init__("Big Screen Test", 1100, 700)
        resources = os.path.join(os.path.dirname(__file__), "..", "..", "resources")
        self.english_file = os.path.join(resources, "wishes1.txt")
        self.german_file = os.path.join(resources, "wuenschen1.txt")
        self.text_size = 79
        self.field_of_view = 55.0
        self.near_plane = 0.05
        self.sky_color = (0.07, 0.03, 0.10)
        self.ground_color = (0.12, 0.08, 0.14)
        self.ground_size = 20.0
        self.light_position = (2.0, 8.0, 6.0, 1.0)
        self.light_diffuse = (0.75, 0.45, 0.95, 1.0)
        self.light_ambient = (0.22, 0.12, 0.26, 1.0)
        self.scene_ambient = (0.2, 0.2, 0.2, 1.0)
        self.orbit_speed = 0.35
        self.orbit_radius = 14.0
        self.fade_started = 0.0
        self.fade_duration = 1.5
        self.dark_level = 0.1
        self.hall_dark = False
        self.front_view = True

    def build(self):
        self.big_screen = BigScreen(0.0, 0.0, 0.0)
        self._show_text()

    def _dimmed(self, color):
        level = self.dark_level if self.hall_dark else 1.0
        return tuple(channel * level for channel in color[:3]) + (1.0,)

    def _apply_hall_light(self):
        glLightfv(GL_LIGHT0, GL_DIFFUSE, self._dimmed(self.light_diffuse))
        glLightfv(GL_LIGHT0, GL_AMBIENT, self._dimmed(self.light_ambient))
        glClearColor(*self._dimmed(self.sky_color))

    def _screen_brightness(self):
        fade_progress = (self.elapsed - self.fade_started) / self.fade_duration
        return min(max(fade_progress, 0.0), 1.0)

    def camera(self):
        screen_middle = self.big_screen.lift + self.big_screen.height / 2.0
        if self.front_view:
            sway = math.sin(self.elapsed * 0.3) * 1.5
            return (sway, screen_middle - 0.5, 11.0), (sway * 0.3, screen_middle, 0.0)
        return self.orbit_eye(self.orbit_radius, screen_middle + 1.5), (0.0, screen_middle - 1.0, 0.0)

    def _show_text(self):
        self.big_screen.display_2_languages_text(self.english_file, self.german_file, size=self.text_size)

    def _toggle_text(self):
        if self.big_screen.text_texture is None:
            self._show_text()
        else:
            self.big_screen.clear_text()

    def on_key(self, key):
        if key in (K_1, K_2):
            self.front_view = key == K_1
        elif key == K_f:
            self.fade_started = self.elapsed
        elif key == K_d:
            self.hall_dark = not self.hall_dark
        elif key == K_t:
            self._toggle_text()

    def update(self, delta_seconds):
        self.big_screen.update(delta_seconds)
        self._apply_hall_light()

    def draw(self):
        self.big_screen.draw(self._screen_brightness())


if __name__ == "__main__":
    print("Press 1 for the front view, 2 to orbit the screen, F to replay the fade-in, D to darken the hall, "
          "T to show/hide the text")
    BigScreenTest().run()
