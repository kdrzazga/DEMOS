import math
from contextlib import contextmanager

import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective


class TownRenderer:
    def __init__(self, town, width, height):
        self.town = town
        self.aspect = width / height
        self.field_of_view = 48.0
        self.horizon = (0.95, 0.74, 0.55)
        self.zenith = (0.33, 0.45, 0.66)
        self.flag_colors = ((0.86, 0.60, 0.20), (0.18, 0.50, 0.48))
        self.puffs_per_chimney = 7
        self.puff_lifetime = 6.0
        self.display_lists = {}
        self._init_gl()
        self.water_vertices = np.ascontiguousarray(
            town.terrain.water_triangles().reshape(-1, 3), dtype=np.float32)

    def _init_gl(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHT0)
        glEnable(GL_NORMALIZE)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.42, 0.42, 0.50, 1.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.82, 0.72, 0.56, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
        glShadeModel(GL_SMOOTH)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, (*self.horizon, 1.0))
        glFogf(GL_FOG_START, 70.0)
        glFogf(GL_FOG_END, 210.0)

    def _draw_mesh(self, mesh):
        if mesh not in self.display_lists:
            self.display_lists[mesh] = self._compile(mesh)
        glCallList(self.display_lists[mesh])

    def _compile(self, mesh):
        vertices, normals, colors = mesh.vertex_arrays()
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, vertices)
        glNormalPointer(GL_FLOAT, 0, normals)
        glColorPointer(3, GL_FLOAT, 0, colors)
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        glDrawArrays(GL_TRIANGLES, 0, len(vertices))
        glEndList()
        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)
        return display_list

    @contextmanager
    def _placed(self, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(math.degrees(yaw), 0, 1, 0)
        glRotatef(math.degrees(pitch), 1, 0, 0)
        glRotatef(math.degrees(roll), 0, 0, 1)
        glScalef(scale, scale, scale)
        try:
            yield
        finally:
            glPopMatrix()

    def draw(self, camera):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self._draw_sky()
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.field_of_view, self.aspect, 0.5, 400.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        camera.apply()
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)
        glLightfv(GL_LIGHT0, GL_POSITION, (*map(float, self.town.sun_direction), 0.0))
        self._draw_mesh(self.town.ground)
        self._draw_mesh(self.town.buildings)
        for mesh in self.town.moving_parts(self._placed):
            self._draw_mesh(mesh)
        glDisable(GL_LIGHTING)
        self._draw_water()
        self._draw_flags()
        self._draw_smoke(camera)
        glDisable(GL_FOG)

    def _draw_sky(self):
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glDisable(GL_DEPTH_TEST)
        glBegin(GL_QUADS)
        glColor3f(*self.horizon)
        glVertex2f(-1, 0.1)
        glVertex2f(1, 0.1)
        glColor3f(*self.zenith)
        glVertex2f(1, 1)
        glVertex2f(-1, 1)
        glColor3f(*self.horizon)
        for x, y in ((-1, -1), (1, -1), (1, 0.1), (-1, 0.1)):
            glVertex2f(x, y)
        glEnd()
        glEnable(GL_DEPTH_TEST)

    def _draw_water(self):
        x, z = self.water_vertices[:, 0], self.water_vertices[:, 2]
        time = self.town.time
        ripple = np.sin(x * 1.1 - time * 1.8 + z * 0.7) * np.sin(z * 1.9 + x * 0.35 + time * 0.9)
        colors = np.array(self.town.water_color, dtype=np.float32) + 0.10 * ripple[:, None]
        colors = np.ascontiguousarray(np.clip(colors, 0.0, 1.0), dtype=np.float32)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.water_vertices)
        glColorPointer(3, GL_FLOAT, 0, colors)
        glDrawArrays(GL_TRIANGLES, 0, len(self.water_vertices))
        glDisableClientState(GL_VERTEX_ARRAY)
        glDisableClientState(GL_COLOR_ARRAY)

    def _draw_flags(self):
        segments, length, height = 8, 1.7, 0.75
        for index, (x, y, z) in enumerate(self.town.castle.flag_points):
            glColor3f(*self.flag_colors[index % len(self.flag_colors)])
            glBegin(GL_TRIANGLE_STRIP)
            for segment in range(segments + 1):
                along = segment / segments
                half = height / 2 * (1.0 - along)
                wave = self.town.flag_wave(along * length, index)
                glVertex3f(x + along * length, y - height / 2 + half, z + wave)
                glVertex3f(x + along * length, y - height / 2 - half, z + wave)
            glEnd()

    def _draw_smoke(self, camera):
        right, up = camera.billboard_axes()
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        glBegin(GL_TRIANGLES)
        for index, chimney in enumerate(self.town.village.chimneys):
            for puff in range(self.puffs_per_chimney):
                age = (self.town.time / self.puff_lifetime + puff / self.puffs_per_chimney + index * 0.37) % 1.0
                center = chimney + np.array((age * 2.6 + 0.3 * math.sin(age * 7 + index), age * 4.2, 0.0))
                self._draw_puff(center, right, up, 0.25 + age * 0.85, 0.36 * (1.0 - age) * min(1.0, age * 8))
        glEnd()
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)

    def _draw_puff(self, center, right, up, radius, alpha):
        sides = 10
        rim = [center + radius * (math.cos(math.tau * i / sides) * right + math.sin(math.tau * i / sides) * up)
               for i in range(sides + 1)]
        for start, end in zip(rim, rim[1:]):
            glColor4f(0.90, 0.87, 0.86, alpha)
            glVertex3f(*center)
            glColor4f(0.90, 0.87, 0.86, 0.0)
            glVertex3f(*start)
            glVertex3f(*end)
