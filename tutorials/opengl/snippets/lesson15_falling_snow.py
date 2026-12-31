import demos_path
from OpenGL.GL import *

from lesson11_helpers import Crate
from lesson14_snowman import SnowmanScene
from lib.winter_demo.snow import Snow
from tutorial_window import TutorialWindow


class FallingSnowScene(SnowmanScene):
    def __init__(self):
        super().__init__()
        self.ground = Crate((-3.0, -1.4, -3.0), (3.0, -1.19, 3.0),
                            (0.85, 0.9, 1.0))
        bounds = (-3.0, 3.0, -3.0, 3.0, -1.19, 3.2)
        self.snow = Snow(150, bounds)
        for flake in self.snow.flakes:
            flake.size *= 0.5
            flake.fall_speed *= 0.35

    def update(self, seconds):
        super().update(seconds)
        self.snow.update(seconds)

    def draw(self):
        self.ground.draw()
        super().draw()
        self.snow.draw()
        glDisable(GL_LIGHTING)


if __name__ == "__main__":
    window = TutorialWindow("Lesson 15 - falling snow")
    window.camera_distance = 7.5
    window.run(FallingSnowScene())
