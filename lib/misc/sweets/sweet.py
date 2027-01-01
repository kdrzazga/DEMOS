import os

import numpy
from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh, merge_pieces


class Sweet:
    def __init__(self, size, dominating_color, support_color1, support_color2=None):
        self.size = size
        self.dominating_color = dominating_color
        self.support_color1 = support_color1
        self.support_color2 = support_color1 if support_color2 is None else support_color2
        self.stick_color = (0.96, 0.95, 0.92)
        self.chocolate_color = (0.27, 0.14, 0.07)
        self.foil_color = (0.80, 0.82, 0.86)
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "sweets.npz")
        self.light_suffix = "_light"
        self.has_light_model = True
        self.lightweight = False
        self.display_list = None
        self.light_list = None

    def part_name(self):
        raise NotImplementedError

    def resting_pitch(self):
        return 0.0

    def resting_lift(self):
        return 0.17 * self.size

    def _slot_color(self, slot):
        colors = {"dominating": self.dominating_color, "support1": self.support_color1,
                  "support2": self.support_color2, "stick": self.stick_color,
                  "chocolate": self.chocolate_color, "foil": self.foil_color}
        return numpy.array(colors[str(slot)], dtype=numpy.float32)

    def _colored_piece(self, model, index):
        positions, normals, shades, weights, second_weights = numpy.split(model["vertices_%d" % index], (3, 6, 7, 8), axis=1)
        colors = self._slot_color(model["slots"][index])
        for slots, amount in (("mix_slots", weights), ("second_mix_slots", second_weights)):
            colors = colors + (self._slot_color(model[slots][index]) - colors) * amount
        return positions, normals, numpy.clip(colors * shades, 0.0, 1.0), model["indices_%d" % index]

    def _compile_part(self, model, part_name):
        return compile_mesh(*merge_pieces([self._colored_piece(model, index) for index, part in enumerate(model["parts"])
                                           if part == part_name]))

    def prepare(self):
        if self.display_list is not None:
            return
        with numpy.load(self.model_path) as model:
            self.display_list = self._compile_part(model, self.part_name())
            if self.has_light_model:
                self.light_list = self._compile_part(model, self.part_name() + self.light_suffix)

    def _draw_details(self):
        pass

    def draw(self):
        self.prepare()
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(self.yaw, 0.0, 1.0, 0.0)
        glRotatef(self.pitch, 1.0, 0.0, 0.0)
        glRotatef(self.roll, 0.0, 0.0, 1.0)
        glScalef(self.size, self.size, self.size)
        draw_mesh(self.light_list if self.lightweight and self.has_light_model else self.display_list)
        self._draw_details()
        glPopMatrix()
