import numpy
from OpenGL.GL import *

from lib.animals.dragon import normalized
from lib.mesh_drawing import draw_colored_mesh


def moon_axes(direction, distance):
    toward_viewer = -direction
    across = normalized(numpy.cross((0.0, 1.0, 0.0), toward_viewer))
    upward = numpy.cross(toward_viewer, across)
    return direction * distance, across, upward


class LavaSurface:

    def render(self):
        glDisable(GL_LIGHTING)
        draw_colored_mesh(self.positions, self.colors, self.indices)
        glEnable(GL_LIGHTING)


class FlickeringLava:

    def lava_light_strengths(self):
        flicker = numpy.sin(self.seconds * self.flicker_rates + self.flicker_phases)
        return self.lava_light_strength * (1.0 + 0.12 * flicker + 0.05 * numpy.sin(self.seconds * 23.0
                                                                                  + self.flicker_phases))


class LavaScene(FlickeringLava):

    def focus(self):
        return 0.0, 0.0

    def place_lava_lights(self):
        constant, linear, quadratic = self.lava_light_attenuation
        for number, (depth, strength) in enumerate(zip(self.lava_light_depths, self.lava_light_strengths())):
            light = GL_LIGHT1 + number
            glEnable(light)
            position = (float(self.river_center(depth)), float(self.lava_level(depth)) + self.lava_light_height, depth,
                        1.0)
            color = (*(self.lava_light_color * strength), 1.0)
            glLightfv(light, GL_POSITION, position)
            glLightfv(light, GL_DIFFUSE, color)
            glLightfv(light, GL_SPECULAR, color)
            glLightfv(light, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
            glLightf(light, GL_CONSTANT_ATTENUATION, constant)
            glLightf(light, GL_LINEAR_ATTENUATION, linear)
            glLightf(light, GL_QUADRATIC_ATTENUATION, quadratic)

    def grow_branch(self, base, direction, length, radius, depth):
        generator = self.generator
        bend = normalized(direction + generator.normal(0.0, 0.25, 3) * numpy.array((1.0, 0.3, 1.0)))
        middle = base + direction * length * 0.5 + bend * length * 0.08
        tip = base + bend * length
        self.sculptor.tube((base, middle, tip), ((0.0, radius, radius), (1.0, radius * 0.3, radius * 0.3)),
                           self.tree_color, rings=8, segments=6, cap_start=False, mottle=0.1)
        if depth == 0:
            return
        for _ in range(int(generator.integers(2, 4))):
            fork = base + (tip - base) * generator.uniform(0.45, 0.9)
            spread = normalized(bend + generator.normal(0.0, 0.8, 3) * numpy.array((1.0, 0.4, 1.0)))
            self.grow_branch(fork, spread, length * generator.uniform(0.35, 0.6), radius * 0.5, depth - 1)
