import math

import numpy
from OpenGL.GL import *

from lib.fantasy.rig import LabeledMesh
from lib.mesh_drawing import draw_lit_mesh


class FigureModel:

    def built(self, builder, group=("pelvis",)):
        self.mesh = LabeledMesh()
        self.mesh.bone_group = group
        self.sculptor.mesh = self.mesh
        builder()
        arrays = self.mesh.arrays()
        return arrays, self.mesh.bone_labels(self.skeleton, arrays[0])

    def join_hair(self):
        self.hair_along = numpy.concatenate(self.hair_along).astype(numpy.float32)
        self.hair_phases = numpy.concatenate(self.hair_phases).astype(numpy.float32)

    def measure(self, *parts):
        heights = numpy.concatenate([part[0][:, 1] for part in parts])
        self.bottom = float(heights.min())
        self.total_height = float(heights.max()) - self.bottom


class Figure:

    def scale(self):
        return self.height / self.model.total_height

    def focus(self):
        forward = self.advance * self.scale()
        return self.position[0] + forward * math.sin(self.yaw), self.position[2] + forward * math.cos(self.yaw)

    def advance_clock(self, seconds):
        self.seconds += seconds
        if self.acting:
            self.act_seconds += seconds

    def pose_hair(self):
        model = self.model
        along = model.hair_along
        wave = (self.seconds * self.breeze_per_second * 2.0 * math.pi + model.hair_phases
                - 2.0 * math.pi * self.hair_waves_along * along)
        amount = self.hair_sway * along ** 1.5
        rest = model.hair[0]
        self.hair_positions[:, 0] = rest[:, 0] + amount * numpy.sin(wave)
        self.hair_positions[:, 2] = rest[:, 2] + 0.6 * amount * numpy.cos(wave)

    def draw(self, positions, normals, colors, indices):
        draw_lit_mesh(positions, normals, colors, indices)

    def draw_glowing(self, skin, color, strength):
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (*(numpy.asarray(color) * strength), 1.0))
        self.draw(*skin.arrays())
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))

    def standing_point(self):
        return self.position

    def stretched_scale(self):
        scale = self.scale()
        return scale, scale, scale

    def place_lights(self):
        pass

    def begin(self):
        glPushMatrix()
        glTranslatef(*self.standing_point())
        glRotatef(math.degrees(self.yaw), 0.0, 1.0, 0.0)
        glScalef(*self.stretched_scale())
        glTranslatef(0.0, -self.ground, 0.0)
        glPushAttrib(GL_LIGHTING_BIT | GL_ENABLE_BIT)
        glEnable(GL_NORMALIZE)
        glDisable(GL_CULL_FACE)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, self.skin_specular)
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, self.skin_shininess)
        self.place_lights()
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)

    @staticmethod
    def end():
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
        glPopMatrix()
