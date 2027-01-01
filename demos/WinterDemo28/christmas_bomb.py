import math
import random

from OpenGL.GL import *

from demos.WinterDemo28.bomb_decoration import BombDecoration
from demos.WinterDemo28.bomb_shapes import FittingsShape, GlassShape
from demos.WinterDemo28.glass_shader import GlassShader
from demos.WinterDemo28.surroundings_mirror import SurroundingsMirror
from lib.modelling.mesh_buffer import MeshBuffer, draw_mesh, mesh_storage
from lib.modelling.mesh_list import create_repeating_texture
from lib.display_list import compile_display_list


class ChristmasBombModels:
    def __init__(self):
        glass_shape = GlassShape()
        fittings_shape = FittingsShape()
        self.hang_height = fittings_shape.hang_height
        self.loop_top = fittings_shape.loop_top
        self.shader = GlassShader()
        self.decoration_texture = create_repeating_texture(BombDecoration(glass_shape).pixels())
        self.glass_list = self._compile(*glass_shape.mesh(150, 252))
        self.reflected_glass_list = self._compile(*glass_shape.mesh(60, 108))
        self.cap_list = self._compile(*fittings_shape.cap_mesh())
        self.hook_list = self._compile(*fittings_shape.hook_mesh())

    def _compile(self, positions, normals, map_points, indices):
        if mesh_storage.in_buffers:
            return MeshBuffer(positions, normals, texture_coordinates=map_points, indices=indices)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, positions)
        glNormalPointer(GL_FLOAT, 0, normals)
        glTexCoordPointer(2, GL_FLOAT, 0, map_points)
        display_list = compile_display_list(glDrawElements, GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        return display_list


class ChristmasBomb:
    def __init__(self, models, hang_point, radius=1.0, glass_color=(0.92, 0.05, 0.08), facing=0.0, seed=0,
                 mirror=None):
        self.models = models
        self.hang_point = hang_point
        self.radius = radius
        self.glass_color = glass_color
        self.facing = facing
        self.color_evenness = 0.0
        self.reflector_color = (0.94, 0.95, 1.0)
        self.metal_color = (1.0, 0.76, 0.34)
        self.glitter_color = (0.95, 0.97, 1.0)
        random_generator = random.Random(seed)
        self.swing_phase = random_generator.uniform(0.0, math.tau)
        self.swing_angle = 3.0
        self.swing_speed = 1.7 / math.sqrt(radius)
        self.lean_angle = 1.8
        self.lean_speed = self.swing_speed * 1.37
        self.twist_angle = 12.0
        self.twist_speed = 0.45
        self.elapsed = 0.0
        self.mirror = mirror or SurroundingsMirror(self.center(), radius * 0.5)

    def center(self):
        x, y, z = self.hang_point
        return x, y - self.models.hang_height * self.radius, z

    def update(self, delta_seconds):
        self.elapsed += delta_seconds

    def refresh_mirror(self, draw_surroundings):
        self.mirror.refresh(draw_surroundings)

    def _wave(self, angle, speed):
        return angle * math.sin(speed * self.elapsed + self.swing_phase)

    def _bind_textures(self, decoration_texture, mirror_texture):
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_CUBE_MAP, mirror_texture)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, decoration_texture)

    def _draw_hanging_parts(self, in_mirror):
        glTranslatef(0.0, self.models.loop_top, 0.0)
        glRotatef(self._wave(self.lean_angle, self.lean_speed), 0.0, 0.0, 1.0)
        glRotatef(self._wave(self.twist_angle, self.twist_speed), 0.0, 1.0, 0.0)
        glTranslatef(0.0, -self.models.loop_top, 0.0)
        draw_mesh(self.models.cap_list)
        self.models.shader.set_bare_metal(False)
        draw_mesh(self.models.reflected_glass_list if in_mirror else self.models.glass_list)

    def draw(self, in_mirror=False):
        shader = self.models.shader
        shader.use(glGetFloatv(GL_MODELVIEW_MATRIX))
        shader.set_color("glass_color", self.glass_color)
        shader.set_color("reflector_color", self.reflector_color)
        shader.set_color("metal_color", self.metal_color)
        shader.set_color("glitter_color", self.glitter_color)
        shader.set_color_evenness(self.color_evenness)
        shader.set_bare_metal(True)
        self._bind_textures(self.models.decoration_texture, self.mirror.texture)
        glPushMatrix()
        glTranslatef(*self.hang_point)
        glRotatef(self.facing, 0.0, 1.0, 0.0)
        glScalef(self.radius, self.radius, self.radius)
        glRotatef(self._wave(self.swing_angle, self.swing_speed), 1.0, 0.0, 0.0)
        glTranslatef(0.0, -self.models.hang_height, 0.0)
        draw_mesh(self.models.hook_list)
        self._draw_hanging_parts(in_mirror)
        glPopMatrix()
        self._bind_textures(0, 0)
        shader.release()
