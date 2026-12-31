import colorsys
import os
import sys
import math
from OpenGL.GL import glPopMatrix, glPushMatrix, glTranslatef

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from demos.WinterDemo26.silhouette import Silhouette, FIGURES_IN_ROW
from lib.model_viewer import ModelViewer


class SilhouetteTest(ModelViewer):
    def __init__(self):
        super().__init__("Silhouette Test", 1100, 700)
        self.sky_color = (0.10, 0.10, 0.14)
        self.light_position = (0.4, 0.8, 1.0, 0.0)
        self.light_ambient = (0.25, 0.28, 0.34, 1.0)
        self.scene_ambient = (0.2, 0.2, 0.2, 1.0)
        self.look_at = (0.0, 0.2, 0.0)
        self.spacing = 0.8

    def build(self):
        self.silhouettes = [Silhouette(number, self._color(number)) for number in range(FIGURES_IN_ROW)]

    def _color(self, number):
        hue = number / FIGURES_IN_ROW
        return colorsys.hsv_to_rgb(hue, 0.6, 1.0)

    def camera(self):
        swing = math.sin(self.elapsed * 0.4) * 0.9
        return (math.sin(swing) * 9.0, 1.2, math.cos(swing) * 9.0), self.look_at

    def update(self, delta_seconds):
        for silhouette in self.silhouettes:
            silhouette.update(delta_seconds)

    def draw(self):
        row_start = -(FIGURES_IN_ROW - 1) * self.spacing / 2.0
        for number, silhouette in enumerate(self.silhouettes):
            glPushMatrix()
            glTranslatef(row_start + number * self.spacing, -0.3, 0.0)
            silhouette.draw()
            glPopMatrix()


if __name__ == "__main__":
    SilhouetteTest().run()
