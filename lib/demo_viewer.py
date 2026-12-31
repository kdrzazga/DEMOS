import pygame
from pygame.locals import KEYDOWN

from lib.pygame_demo import PygameDemo


class DemoViewer(PygameDemo):

    def __init__(self, width, height, title, fps=60):
        super().__init__(width, height, title, fps, windowed=True)
        pygame.mouse.set_visible(True)

    def on_key(self, key):
        pass

    def handle_event(self, event):
        if event.type == KEYDOWN:
            self.on_key(event.key)
