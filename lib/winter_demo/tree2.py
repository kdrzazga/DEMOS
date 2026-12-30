import os
import random

import numpy
from OpenGL.GL import *


class Tree2Models:
    def __init__(self):
        self.folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
        self.position_offset = 0
        self.normal_offset = 3
        self.color_offset = 6
        self.display_lists = []
        self.light_display_lists = []
        self.crown_radii = []
        self.heights = []
        self._load()

    def _load(self):
        with numpy.load(os.path.join(self.folder, "tree2_light.npz")) as arrays:
            for index in range(len(arrays.files) // 2):
                self.light_display_lists.append(self._compile(arrays["vertices_%d" % index], arrays["indices_%d" % index]))
        with numpy.load(os.path.join(self.folder, "tree2.npz")) as arrays:
            for index in range(len(arrays.files) // 2):
                vertices = arrays["vertices_%d" % index]
                self.display_lists.append(self._compile(vertices, arrays["indices_%d" % index]))
                self.crown_radii.append(float(numpy.hypot(vertices[:, 0], vertices[:, 2]).max()))
                self.heights.append(float(vertices[:, 1].max()))

    def _compile(self, vertices, indices):
        positions = numpy.ascontiguousarray(vertices[:, self.position_offset:self.normal_offset])
        normals = numpy.ascontiguousarray(vertices[:, self.normal_offset:self.color_offset])
        colors = numpy.ascontiguousarray(vertices[:, self.color_offset:])
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, positions)
        glNormalPointer(GL_FLOAT, 0, normals)
        glColorPointer(3, GL_FLOAT, 0, colors)
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
        glEndList()
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        return display_list


class Tree2:
    def __init__(self, x, z, ground_height, models, seed=0):
        self.x = x
        self.z = z
        self.ground_height = ground_height
        self.random_generator = random.Random(seed)
        self.crown_radius = 1.15 * self.random_generator.uniform(0.85, 1.25)
        self.height = 3.95 * self.random_generator.uniform(0.85, 1.25)
        self.facing = self.random_generator.uniform(0.0, 360.0)
        variant = self.random_generator.randrange(len(models.display_lists))
        self.display_list = models.display_lists[variant]
        self.light_display_list = models.light_display_lists[variant]
        self.width_scale = self.crown_radius / models.crown_radii[variant]
        self.height_scale = self.height / models.heights[variant]

    def draw(self, light=False):
        glPushMatrix()
        glTranslatef(self.x, self.ground_height, self.z)
        glRotatef(self.facing, 0.0, 1.0, 0.0)
        glScalef(self.width_scale, self.height_scale, self.width_scale)
        glCallList(self.light_display_list if light else self.display_list)
        glPopMatrix()
