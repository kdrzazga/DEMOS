import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.space.solar_system3 import SolarSystem3


class SolarSystem3Test(ModelViewer):
    def __init__(self):
        super().__init__("Solar System 3 Test", 1000, 750)
        self.field_of_view = 45.0
        self.near_plane = 0.5
        self.far_plane = 4000.0
        self.sky_color = (0.005, 0.005, 0.02)
        self.key_light = False
        self.scene_ambient = (0.06, 0.06, 0.09, 1.0)
        self.orbit_speed = 0.22
        self.dwell = 10.0

    def build(self):
        self.system = SolarSystem3(0.0, 0.0, 0.0, planet_scale=1.0, orbit_scale=95.0, year_seconds=20.0)
        self.system.update(0.0)

    def _ease(self, value):
        return value * value * (3.0 - 2.0 * value)

    def _framing(self, planet):
        return max(planet.radius * 5.5, 8.0)

    def _focus(self):
        planets = self.system.planets()
        stride = self.elapsed / self.dwell
        index = int(stride) % len(planets)
        follow = (index + 1) % len(planets)
        blend = self._ease(min(1.0, max(0.0, (stride - int(stride)) * 2.0 - 1.0)))
        near = planets[index]
        far = planets[follow]
        target = (near.x + (far.x - near.x) * blend,
                  near.y + (far.y - near.y) * blend,
                  near.z + (far.z - near.z) * blend)
        reach = self._framing(near) + (self._framing(far) - self._framing(near)) * blend
        return target, reach

    def camera(self):
        target, reach = self._focus()
        offset = self.orbit_eye(reach, reach * 0.30)
        return tuple(center + shift for center, shift in zip(target, offset)), target

    def update(self, delta_seconds):
        self.system.update(delta_seconds)

    def draw(self):
        self.system.draw()


if __name__ == "__main__":
    SolarSystem3Test().run()
