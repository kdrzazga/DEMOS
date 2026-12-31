import os
import sys
import math
from pygame.locals import K_1, K_2, K_r

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from demos.WinterDemo26.settings import TectLogoEntrance
from demos.WinterDemo26.tect_logo import TectLogo
from lib.model_viewer import ModelViewer


class TectLogoTest(ModelViewer):
    def __init__(self):
        super().__init__("TECT Logo Test")
        self.lit = False
        self.sky_color = (0.07, 0.03, 0.10)
        self.orbiting = False
        self.entrance = TectLogoEntrance()

    def build(self):
        self.logo = TectLogo(0.0, 0.0, 0.0)

    def camera(self):
        return (0.0, 0.0, 2.8), self.look_at

    def _draw_entrance(self):
        remaining = 1.0 - min(1.0, self.elapsed / self.entrance.spin)
        self.logo.draw(spin=-360.0 * self.entrance.turns * remaining ** 3,
                       growth=min(1.0, self.elapsed / self.entrance.growth))

    def _draw_orbit(self):
        self.logo.draw(spin=math.degrees(self.elapsed * 0.6))

    def on_key(self, key):
        if key in (K_1, K_2, K_r):
            self.orbiting = key == K_2 or (key == K_r and self.orbiting)
            self.elapsed = 0.0

    def draw(self):
        if self.orbiting:
            self._draw_orbit()
        else:
            self._draw_entrance()


if __name__ == "__main__":
    print("Press 1 for the entrance spin, 2 for a slow endless turn, R to replay")
    TectLogoTest().run()
