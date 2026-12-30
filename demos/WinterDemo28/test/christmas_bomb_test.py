import os
import sys

import pygame
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from demos.WinterDemo28.christmas_bomb import ChristmasBomb, ChristmasBombModels
from demos.WinterDemo28.test.free_camera import FreeCamera
from demos.WinterDemo28.test.winter_yard import WinterYard
from lib.pygame_demo import PygameDemo


class ChristmasBombTest(PygameDemo):
    def __init__(self):
        pygame.init()
        pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 4)
        super().__init__(1280, 800, "Christmas Bomb Test", windowed=True)

    def setup(self):
        pygame.mouse.set_visible(True)
        self.controls = (("Left / Right", "orbit around the bomb"), ("Up / Down", "raise / lower the view angle"),
                         ("W / S", "move forward / back"), ("A / D", "move left / right"),
                         ("E / Q", "move up / down"), ("Shift", "move faster (with W A S D Q E)"),
                         ("Page Up / Down", "zoom in / out"), ("1 / 2 / 3", "close-up of green / red / blue bomb"),
                         ("Space", "stop / start swinging"), ("R", "reset the camera"),
                         ("F", "print time and frame number"), ("Esc", "quit"),
                         ("Left drag", "orbit"), ("Right/middle drag", "pan"), ("Mouse wheel", "zoom"))
        self._print_controls()
        print("Graphics card: %s" % glGetString(GL_RENDERER).decode(), flush=True)
        self.field_of_view = 45.0
        self.close_up_factor = 3.6
        self.swinging = True
        self.next_mirror = 0
        self.seconds_since_report = 0.0
        self.yard = WinterYard()
        self.yard.prepare_light()
        self.bombs = self._create_bombs()
        self.camera = FreeCamera(self.bombs[1].center(), 5.0)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.field_of_view, self.width / self.height, 0.05, 200.0)
        glMatrixMode(GL_MODELVIEW)

    def _print_controls(self):
        print("Christmas Bomb Test - controls")
        for control, action in self.controls:
            print("  %-18s %s" % (control, action))
        sys.stdout.flush()

    def _create_bombs(self):
        models = ChristmasBombModels()
        choices = ((-1.75, 0.50, (0.04, 0.62, 0.24)), (0.0, 0.70, (0.92, 0.05, 0.08)), (1.75, 0.50, (0.08, 0.26, 0.92)))
        return [ChristmasBomb(models, (x, self.yard.beam_top, 0.0), radius, glass_color, seed=index)
                for index, (x, radius, glass_color) in enumerate(choices)]

    def handle_event(self, event):
        self.camera.handle_event(event)
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_SPACE:
            self.swinging = not self.swinging
        elif event.key == pygame.K_r:
            self.camera.reset()
        elif pygame.K_1 <= event.key < pygame.K_1 + len(self.bombs):
            bomb = self.bombs[event.key - pygame.K_1]
            self.camera.look_at(bomb.center(), bomb.radius * self.close_up_factor)

    def _draw_scene(self, left_out=None):
        self.yard.draw()
        for bomb in self.bombs:
            if bomb is not left_out:
                bomb.draw(in_mirror=left_out is not None)

    def _refresh_next_mirror(self):
        bomb = self.bombs[self.next_mirror]
        bomb.refresh_mirror(lambda: self._draw_scene(left_out=bomb))
        self.next_mirror = (self.next_mirror + 1) % len(self.bombs)

    def _report_speed(self, delta_seconds):
        self.seconds_since_report += delta_seconds
        if self.seconds_since_report >= 1.0:
            self.seconds_since_report = 0.0
            pygame.display.set_caption("%s - %.0f FPS" % (self.title, self.clock.get_fps()))

    def step(self):
        delta_seconds = min(0.1, self.clock.get_time() / 1000.0)
        self.camera.update(delta_seconds)
        for bomb in self.bombs:
            if self.swinging:
                bomb.update(delta_seconds)
        self._refresh_next_mirror()
        self._report_speed(delta_seconds)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        self.camera.apply()
        self._draw_scene()


def main():
    ChristmasBombTest().run()


if __name__ == "__main__":
    main()
