import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pygame
from OpenGL.GL import GL_TEXTURE_2D, glEnable

from lib.flat_viewer import FlatViewer
from lib.floor import JumpingLettersToCaption


class JumpingLettersTest(FlatViewer):

    def __init__(self):
        super().__init__(800, 600, "JumpingLettersToCaption test - space replays, esc quits", 4.0, (0.0, 0.0, 0.0))

    def build(self):
        glEnable(GL_TEXTURE_2D)
        self.duration = 150
        self.replay()

    def replay(self):
        self.captions = [
            JumpingLettersToCaption('LOAD "*",8,1', 0, self.duration, -1.5, 0.5, 0.0),
            JumpingLettersToCaption("LOADING", self.duration // 2, self.duration, -1.5, -0.6, 0.0),
        ]
        self.caption_frame = 0

    def on_key(self, key):
        if key == pygame.K_SPACE:
            self.replay()

    def update(self, delta_seconds):
        for caption in self.captions:
            caption.update(self.caption_frame)
        self.caption_frame += 1

    def draw(self):
        for caption in self.captions:
            caption.draw()


if __name__ == "__main__":
    JumpingLettersTest().run()
