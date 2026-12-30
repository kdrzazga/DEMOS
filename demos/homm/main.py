import sys

import pygame

from demos.homm.camera import TownCamera
from demos.homm.renderer import TownRenderer
from demos.homm.town import Town
from lib.pygame_demo import PygameDemo


class CastleTownDemo(PygameDemo):
    def __init__(self, windowed=False, triggered=False):
        self.longest_frame = 0.1
        self.drag_sensitivity = 0.006
        self.pan_speed = 18.0
        self.zoom_step = 0.9
        super().__init__(1280, 720, "Copperhollow", windowed=windowed, triggered=triggered)

    def setup(self):
        self.town = Town()
        self.camera = TownCamera(self.town.terrain)
        self.renderer = TownRenderer(self.town, *pygame.display.get_surface().get_size())

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self.camera.zoom(self.zoom_step ** event.y)
        elif event.type == pygame.MOUSEMOTION and event.buttons[0]:
            self.camera.automatic = False
            self.camera.orbit(-event.rel[0] * self.drag_sensitivity, event.rel[1] * self.drag_sensitivity)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.camera.automatic = not self.camera.automatic

    def step(self):
        dt = min(self.longest_frame, self.clock.get_time() / 1000.0)
        self._pan_with_keys(dt)
        self.town.update(dt)
        self.camera.update(dt)
        self.renderer.draw(self.camera)

    def _pan_with_keys(self, dt):
        if not self.shortcuts_enabled():
            return
        keys = pygame.key.get_pressed()
        rightward = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        forward = (keys[pygame.K_UP] or keys[pygame.K_w]) - (keys[pygame.K_DOWN] or keys[pygame.K_s])
        if rightward or forward:
            self.camera.pan(rightward * self.pan_speed * dt, forward * self.pan_speed * dt)


if __name__ == "__main__":
    arguments = [argument.lower() for argument in sys.argv[1:]]
    CastleTownDemo(windowed=any(argument in ("w", "window", "windowed") for argument in arguments),
                   triggered=any(argument in ("t", "trigger", "triggered") for argument in arguments)).run()
