import os
import sys

import pygame

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from demos.retro_neons.scene1_kick import Scene1Kick
from lib.pygame_demo import PygameDemo


class Scene1KickTest(PygameDemo):

    def __init__(self):
        self.scene = None
        self.tune_start_frame = 250
        self.fast_forward_updates = 8
        super().__init__(1700, 990, "Scene1Kick - RIGHT fast forward, R restart, ESC quit",
                         fps=60, opengl=False, windowed=True)

    def setup(self):
        self.restart()

    def restart(self):
        pygame.mixer.stop()
        pygame.mixer.music.stop()
        surface = pygame.display.get_surface()
        self.scene = Scene1Kick(*surface.get_size())
        pygame.mixer.music.load(os.path.join(self.scene.resources_directory, "audio", "PieceSzit2.mp3"))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.restart()

    def step(self):
        updates = self.fast_forward_updates if pygame.key.get_pressed()[pygame.K_RIGHT] else 1
        for _ in range(updates):
            self.update_scene()
        self.scene.draw(pygame.display.get_surface())
        if self.scene.finished:
            self.running = False

    def update_scene(self):
        self.scene.update()
        if self.scene.frame == self.tune_start_frame:
            pygame.mixer.music.play(loops=-1)


if __name__ == "__main__":
    Scene1KickTest().run()
