import os
import sys

LIB_DIRECTORY = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(LIB_DIRECTORY))
sys.path.insert(0, os.path.join(LIB_DIRECTORY, "root_effect"))

import pygame
from OpenGL.GL import *

from lib.demo_viewer import DemoViewer
from pulse_show import PulseShow
from sine_roots3d_connected import ConnectedSineRoots3D


class SineRoots3DTest(DemoViewer):
    def __init__(self):
        super().__init__(1280, 720, "Sine roots 3D")

    def setup(self):
        self.roots = ConnectedSineRoots3D()
        self.roots.aspect_ratio = self.width / self.height
        self.pulse_show = PulseShow(self.roots)
        self.surface_colors = {
            pygame.K_3: (236, 226, 204),
            pygame.K_4: (38, 44, 54),
            pygame.K_5: (214, 232, 222),
        }
        self.root_colors = {
            pygame.K_6: (122, 52, 24),
            pygame.K_7: (24, 46, 110),
            pygame.K_8: (46, 82, 34),
            pygame.K_9: (240, 240, 236),
        }
        self.elapsed_seconds = 0.0
        self.tilt_degrees_per_second = 30.0
        self.tilt_up_keys = (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS)
        self.tilt_down_keys = (pygame.K_MINUS, pygame.K_KP_MINUS)

    def tilt_direction(self):
        pressed = pygame.key.get_pressed()
        tilting_up = any(pressed[key] for key in self.tilt_up_keys)
        tilting_down = any(pressed[key] for key in self.tilt_down_keys)
        return int(tilting_up) - int(tilting_down)

    def clock_text(self):
        minutes, seconds = divmod(self.elapsed_seconds, 60.0)
        return f"{int(minutes):02d}:{seconds:04.1f}"

    def on_key(self, key):
        if key == pygame.K_SPACE:
            self.roots.restart()
        elif key == pygame.K_2:
            self.roots.toggle_connections()
        elif key in self.surface_colors:
            self.roots.set_surface_color(self.surface_colors[key])
        elif key in self.root_colors:
            self.roots.set_root_color(self.root_colors[key])
        elif key == pygame.K_0:
            self.pulse_show.start()

    def step(self):
        self.elapsed_seconds += self.delta_seconds
        self.roots.tilt_surface(self.tilt_direction() * self.tilt_degrees_per_second * self.delta_seconds)
        self.roots.update(self.delta_seconds)
        glClearColor(*self.roots.background_color, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.roots.draw()
        pygame.display.set_caption(f"Sine roots 3D - {self.clock_text()} - {self.clock.get_fps():.0f} fps - 2 lines, 3-5 surface, 6-9 roots, 0 pulse, +/- tilt {self.roots.surface_tilt_degrees:.0f}, SPACE restart, ESC quit")


if __name__ == "__main__":
    SineRoots3DTest().run()
