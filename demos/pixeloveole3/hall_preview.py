"""Walk around the empty entrance hall model.

Run from the DEMOS folder:  python -m demos.pixeloveole3.hall_preview

    mouse drag   look around
    W/S, A/D     walk forward/back, strafe      Q/E  down/up
    SPACE        back to the photo viewpoint
    ESC          quit
"""
import math
import os
import sys

import pygame
from pygame.locals import K_SPACE, K_a, K_d, K_e, K_q, K_s, K_w, MOUSEBUTTONUP, MOUSEMOTION

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from demos.pixeloveole3.hall_scene import HallScene
from lib.demo_viewer import DemoViewer


class HallPreview(DemoViewer):

    def __init__(self):
        super().__init__(1280, 720, "Pixelove Ole 3 - hall")

    def setup(self):
        self.walk_speed = 2.5
        self.elapsed = 0.0
        self.scene = HallScene(self.width, self.height)
        self.dragging = False
        self.reset_view()

    def reset_view(self):
        eye, target = self.scene.photo_eye, self.scene.photo_target
        self.eye = list(eye)
        dx, dy, dz = (target[axis] - eye[axis] for axis in range(3))
        self.heading = math.atan2(dx, -dz)
        self.tilt = math.atan2(dy, math.hypot(dx, dz))

    def look_direction(self):
        return (math.sin(self.heading) * math.cos(self.tilt), math.sin(self.tilt),
                -math.cos(self.heading) * math.cos(self.tilt))

    def on_key(self, key):
        if key == K_SPACE:
            self.reset_view()

    def on_mouse_down(self, event):
        if event.button == 1:
            self.dragging = True

    def handle_event(self, event):
        super().handle_event(event)
        if event.type == MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == MOUSEMOTION and self.dragging:
            self.heading += event.rel[0] * 0.005
            self.tilt = max(-1.4, min(1.4, self.tilt - event.rel[1] * 0.005))

    def walk(self, seconds):
        keys = pygame.key.get_pressed()
        step = self.walk_speed * seconds
        forward = (math.sin(self.heading), -math.cos(self.heading))
        sideways = (math.cos(self.heading), math.sin(self.heading))
        ahead = keys[K_w] - keys[K_s]
        aside = keys[K_d] - keys[K_a]
        self.eye[0] += (forward[0] * ahead + sideways[0] * aside) * step
        self.eye[2] += (forward[1] * ahead + sideways[1] * aside) * step
        self.eye[1] += (keys[K_e] - keys[K_q]) * step

    def step(self):
        self.elapsed += self.delta_seconds
        self.walk(self.delta_seconds)
        look = self.look_direction()
        target = tuple(self.eye[axis] + look[axis] for axis in range(3))
        self.scene.render(self.elapsed, (tuple(self.eye), target))


if __name__ == "__main__":
    HallPreview().run()
