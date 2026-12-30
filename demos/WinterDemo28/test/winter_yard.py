import math

from OpenGL.GL import *
from OpenGL.GLU import *

from lib.winter_demo.gingerbread_hut import GingerbreadHut
from lib.winter_demo.land import FlattyLand
from lib.winter_demo.snowman2 import Snowman2, Snowman2Models
from lib.winter_demo.tree2 import Tree2, Tree2Models
from lib.winter_demo.vector_math import dot, ease, lerp, unit


class WinterYard:
    def __init__(self):
        self.zenith_color = (0.08, 0.15, 0.36)
        self.middle_color = (0.38, 0.50, 0.74)
        self.horizon_color = (0.98, 0.76, 0.62)
        self.sun_color = (1.0, 0.95, 0.80)
        self.sun_direction = unit((0.55, 0.60, 0.75))
        self.sun_diffuse = (1.0, 0.94, 0.84, 1.0)
        self.ambient = (0.34, 0.38, 0.48, 1.0)
        self.sky_radius = 80.0
        self.beam_top = 3.6
        self.beam_radius = 0.06
        self.beam_half_length = 3.2
        self.post_radius = 0.10
        self.wood_color = (0.36, 0.23, 0.13)
        self.lamp_colors = ((1.0, 0.25, 0.20), (1.0, 0.85, 0.35), (0.35, 1.0, 0.45), (0.40, 0.65, 1.0),
                            (1.0, 0.50, 0.95))
        self.lamp_pole_count = 6
        self.lamp_circle_radius = 6.0
        self.lamp_height = 3.4
        self.lamp_sag = 0.7
        self.lamps_per_span = 9
        self.lamp_radius = 0.075
        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)
        self.land = FlattyLand(extent=40.0, resolution=60)
        self.trees = self._create_trees()
        self.snowmen = self._create_snowmen()
        self.hut = GingerbreadHut(-6.5, -9.0, self.land.surface_height(-6.5, -9.0), size=1.2, facing=35.0)
        self.sky_list = self._compile(self._build_sky)
        self.frame_list = self._compile(self._build_frame)
        self.lamp_list = self._compile(self._build_lamps)
        self._draw_everything()
        self.yard_list = self._compile(self._draw_everything)

    def _create_trees(self):
        models = Tree2Models()
        trees = []
        for index in range(20):
            angle = math.tau * index / 20.0
            distance = 11.0 + 3.0 * (index % 3)
            x, z = distance * math.sin(angle), distance * math.cos(angle)
            if math.hypot(x + 6.5, z + 9.0) > 4.0:
                trees.append(Tree2(x, z, self.land.surface_height(x, z), models, seed=index))
        return trees

    def _create_snowmen(self):
        models = Snowman2Models()
        placements = ((-3.6, 3.8, 135.0), (4.2, 3.2, 230.0), (3.4, -4.6, -35.0))
        return [Snowman2(x, z, self.land.surface_height(x, z), models, scale=0.6, facing=facing, seed=index)
                for index, (x, z, facing) in enumerate(placements)]

    def _compile(self, build):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        build()
        glEndList()
        return display_list

    def _sky_color_at(self, direction):
        height = direction[1]
        if height < 0.25:
            color = lerp(self.horizon_color, self.middle_color, ease(height / 0.25))
        else:
            color = lerp(self.middle_color, self.zenith_color, ease((height - 0.25) / 0.75))
        toward_sun = max(0.0, dot(direction, self.sun_direction))
        return lerp(color, self.sun_color, min(1.0, 0.45 * toward_sun ** 12 + toward_sun ** 220))

    def _build_sky(self):
        rows, columns = 48, 96
        for row in range(rows):
            glBegin(GL_QUAD_STRIP)
            for column in range(columns + 1):
                azimuth = math.tau * column / columns
                for step in (row, row + 1):
                    height_angle = math.radians(-20.0 + 110.0 * step / rows)
                    direction = (math.cos(height_angle) * math.sin(azimuth), math.sin(height_angle),
                                 math.cos(height_angle) * math.cos(azimuth))
                    glColor3f(*self._sky_color_at(direction))
                    glVertex3f(*(axis * self.sky_radius for axis in direction))
            glEnd()

    def _build_post(self, x, z, radius, top):
        bottom = -1.0
        glPushMatrix()
        glTranslatef(x, bottom, z)
        glRotatef(-90.0, 1.0, 0.0, 0.0)
        gluCylinder(self.quadric, radius, radius, top - bottom, 20, 1)
        glTranslatef(0.0, 0.0, top - bottom)
        gluDisk(self.quadric, 0.0, radius, 20, 1)
        glPopMatrix()

    def _build_frame(self):
        glColor3f(*self.wood_color)
        for side in (-1.0, 1.0):
            self._build_post(side * self.beam_half_length, 0.0, self.post_radius, self.beam_top + 0.15)
        glPushMatrix()
        glTranslatef(-self.beam_half_length, self.beam_top - self.beam_radius, 0.0)
        glRotatef(90.0, 0.0, 1.0, 0.0)
        gluCylinder(self.quadric, self.beam_radius, self.beam_radius, 2.0 * self.beam_half_length, 24, 1)
        glPopMatrix()
        for x, z in self._lamp_poles():
            self._build_post(x, z, 0.05, self.lamp_height)

    def _lamp_poles(self):
        angles = [math.tau * (index + 0.5) / self.lamp_pole_count for index in range(self.lamp_pole_count)]
        return [(self.lamp_circle_radius * math.sin(angle), self.lamp_circle_radius * math.cos(angle))
                for angle in angles]

    def _build_lamps(self):
        poles = self._lamp_poles()
        for index, start in enumerate(poles):
            end = poles[(index + 1) % len(poles)]
            points = []
            for step in range(self.lamps_per_span + 1):
                along = step / self.lamps_per_span
                points.append((start[0] + (end[0] - start[0]) * along,
                               self.lamp_height - 4.0 * self.lamp_sag * along * (1.0 - along),
                               start[1] + (end[1] - start[1]) * along))
            glColor3f(0.05, 0.08, 0.06)
            glBegin(GL_LINE_STRIP)
            for point in points:
                glVertex3f(*point)
            glEnd()
            for step, (x, y, z) in enumerate(points[1:-1]):
                glColor3f(*self.lamp_colors[(step + index) % len(self.lamp_colors)])
                glPushMatrix()
                glTranslatef(x, y - self.lamp_radius, z)
                gluSphere(self.quadric, self.lamp_radius, 14, 10)
                glPopMatrix()

    def prepare_light(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glEnable(GL_NORMALIZE)
        glShadeModel(GL_SMOOTH)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, self.sun_diffuse)
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, self.ambient)

    def draw(self):
        glLightfv(GL_LIGHT0, GL_POSITION, (*self.sun_direction, 0.0))
        glCallList(self.yard_list)

    def _draw_everything(self):
        glDisable(GL_LIGHTING)
        glDepthMask(GL_FALSE)
        glCallList(self.sky_list)
        glDepthMask(GL_TRUE)
        glCallList(self.lamp_list)
        glEnable(GL_LIGHTING)
        self.land.draw()
        glCallList(self.frame_list)
        self.hut.draw()
        for tree in self.trees:
            tree.draw()
        for snowman in self.snowmen:
            snowman.draw()
