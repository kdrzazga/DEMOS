import math
import os
import pygame
from OpenGL.GL import *
from OpenGL.GLU import gluBuild2DMipmaps


class TectLogo:
    def __init__(self, x, y, z, size=1.0):
        self.x = x
        self.y = y
        self.z = z
        self.size = size
        self.yaw = 0.0
        self.elevation = 0.0

        self.picture_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "tect-logo.png")
        self.picture_size = (3859.0, 3839.0)
        self.picture_center = (1919.5, 1919.0)
        self.picture_radius = 1914.25
        self.texture_size = 1024
        self.texture_reach = 0.985

        self.face_center_x = -0.0048
        self.face_radius = 0.94
        self.disc_height = 0.07
        self.disc_radius = 0.774
        self.groove_count = 22
        self.first_groove_radius = 0.3235
        self.groove_spacing = 0.02101
        self.groove_half_width = 0.004
        self.groove_depth = 0.002
        self.band_height = 0.055
        self.rim_profile = ((0.950, 0.055), (0.962, 0.105), (0.985, 0.105), (1.0, 0.09), (1.0, 0.0))
        self.circle_steps = 128

        self.gem_count = 24
        self.gem_first_angle = 8.0
        self.gem_orbit = 0.870
        self.gem_half_size = (0.0763, 0.0572)
        self.gem_height = 0.035
        self.stud_rows = ((0.824, -0.9), (0.868, 0.6), (0.912, 2.0))
        self.stud_radius = 0.0105
        self.stud_height = 0.0105

        self.letter_height = 0.13
        self.letter_half_stroke = 21.8
        self.corner_steps = 6
        self.letter_paths = self._letter_paths()

        self.light_direction = (-0.5, 0.6, 0.8)
        self.ambient_light = 0.45
        self.diffuse_light = 0.80
        self.specular_light = 0.55
        self.shininess = 40.0

        self.texture = self._load_texture()
        self.display_list = self._compile()

    def _letter_paths(self):
        first_t = ((580.5, 1580.0, 55.0), (1098.5, 1580.0, 55.0), (1098.5, 1696.0, 55.0), (899.5, 1696.0, 0.0),
                   (899.5, 2275.0, 55.0), (780.0, 2275.0, 55.0), (780.0, 1810.0, 0.0), (580.5, 1810.0, 55.0))
        second_t = tuple((pixel_x + 2134.0, pixel_y, radius) for pixel_x, pixel_y, radius in first_t)
        letter_e = ((1261.0, 1645.0, 0.0), (1277.0, 1620.0, 0.0), (1305.0, 1599.0, 0.0), (1343.0, 1585.0, 0.0),
                    (1385.0, 1580.5, 0.0), (1778.0, 1580.0, 55.0), (1778.0, 1696.0, 55.0), (1549.5, 1696.0, 0.0),
                    (1549.5, 1868.0, 0.0), (1778.0, 1868.0, 55.0), (1778.0, 1985.0, 55.0), (1376.0, 1985.0, 0.0),
                    (1376.0, 2161.0, 0.0), (1777.0, 2161.0, 55.0), (1777.0, 2274.0, 55.0), (1261.5, 2274.0, 55.0))
        letter_c = ((1994.5, 1582.5, 55.0), (2511.5, 1582.5, 55.0), (2511.5, 1811.0, 55.0), (2397.0, 1811.0, 55.0),
                    (2397.0, 1700.0, 0.0), (2118.5, 1698.0, 0.0), (2119.5, 2020.5, 0.0), (2272.5, 2020.5, 0.0),
                    (2272.5, 2153.0, 0.0), (2398.5, 2153.0, 0.0), (2398.5, 2021.0, 55.0), (2509.5, 2021.0, 55.0),
                    (2510.0, 2278.0, 40.0), (1993.5, 2278.0, 55.0))
        return first_t, letter_e, letter_c, second_t

    def _direction(self, start, end):
        length = math.hypot(end[0] - start[0], end[1] - start[1])
        return (end[0] - start[0]) / length, (end[1] - start[1]) / length

    def _rounded_path(self, corners):
        points = []
        for index, (corner_x, corner_y, radius) in enumerate(corners):
            if radius == 0.0:
                points.append((corner_x, corner_y))
                continue
            back_x, back_y = self._direction((corner_x, corner_y), corners[index - 1])
            ahead_x, ahead_y = self._direction((corner_x, corner_y), corners[(index + 1) % len(corners)])
            for step in range(self.corner_steps + 1):
                swing = math.pi / 2.0 * step / self.corner_steps
                toward_back = radius * (1.0 - math.sin(swing))
                toward_ahead = radius * (1.0 - math.cos(swing))
                points.append((corner_x + back_x * toward_back + ahead_x * toward_ahead,
                               corner_y + back_y * toward_back + ahead_y * toward_ahead))
        return points

    def _stroke_borders(self, points):
        left_border = []
        right_border = []
        for index, point in enumerate(points):
            arriving = self._direction(points[index - 1], point)
            leaving = self._direction(point, points[(index + 1) % len(points)])
            alignment = 1.0 + arriving[0] * leaving[0] + arriving[1] * leaving[1]
            shift_x = -(arriving[1] + leaving[1]) / alignment * self.letter_half_stroke
            shift_y = (arriving[0] + leaving[0]) / alignment * self.letter_half_stroke
            left_border.append((point[0] + shift_x, point[1] + shift_y))
            right_border.append((point[0] - shift_x, point[1] - shift_y))
        return left_border, right_border

    def _from_pixel(self, pixel):
        return ((pixel[0] - self.picture_center[0]) / self.picture_radius,
                (self.picture_center[1] - pixel[1]) / self.picture_radius)

    def _load_texture(self):
        picture = pygame.image.load(self.picture_file)
        with_alpha = pygame.Surface(picture.get_size(), pygame.SRCALPHA)
        with_alpha.blit(picture, (0, 0))
        scaled = pygame.transform.smoothscale(with_alpha, (self.texture_size, self.texture_size))
        pixels = pygame.image.tobytes(scaled, "RGBA", True)
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGBA, self.texture_size, self.texture_size,
                          GL_RGBA, GL_UNSIGNED_BYTE, pixels)
        glBindTexture(GL_TEXTURE_2D, 0)
        return texture

    def _picture_point(self, x, y):
        reach = math.hypot(x, y)
        shrink = min(1.0, self.texture_reach / reach) if reach > 0.0 else 1.0
        pixel_x = self.picture_center[0] + x * shrink * self.picture_radius
        pixel_y = self.picture_center[1] - y * shrink * self.picture_radius
        glTexCoord2f(pixel_x / self.picture_size[0], 1.0 - pixel_y / self.picture_size[1])

    def _vertex(self, x, y, z):
        self._picture_point(x, y)
        glVertex3f(x, y, z)

    def _coin_profile(self):
        profile = [(0.0, self.disc_height), (0.16, self.disc_height)]
        for index in range(self.groove_count):
            radius = self.first_groove_radius + index * self.groove_spacing
            profile.append((radius - self.groove_half_width, self.disc_height))
            profile.append((radius, self.disc_height - self.groove_depth))
            profile.append((radius + self.groove_half_width, self.disc_height))
        profile.append((self.disc_radius, self.disc_height))
        profile.append((self.disc_radius + 0.006, self.band_height))
        profile.extend(self.rim_profile)
        return profile

    def _ring_center_x(self, radius):
        return self.face_center_x if radius < self.face_radius else 0.0

    def _draw_coin(self):
        circle = [(math.sin(math.tau * step / self.circle_steps), math.cos(math.tau * step / self.circle_steps))
                  for step in range(self.circle_steps + 1)]
        profile = self._coin_profile()
        for (inner_radius, inner_height), (outer_radius, outer_height) in zip(profile, profile[1:]):
            outward = inner_height - outer_height
            upward = outer_radius - inner_radius
            length = math.hypot(outward, upward)
            inner_x = self._ring_center_x(inner_radius)
            outer_x = self._ring_center_x(outer_radius)
            glBegin(GL_QUAD_STRIP)
            for across, along in circle:
                glNormal3f(across * outward / length, along * outward / length, upward / length)
                self._vertex(inner_x + across * inner_radius, along * inner_radius, inner_height)
                self._vertex(outer_x + across * outer_radius, along * outer_radius, outer_height)
            glEnd()

    def _draw_dome(self, orbit, angle, half_size, height, rings, steps):
        bearing = math.radians(angle)
        outward = (math.sin(bearing), math.cos(bearing))
        aside = (math.cos(bearing), -math.sin(bearing))
        center_x = self.face_center_x + outward[0] * orbit
        center_y = outward[1] * orbit

        def dome_vertex(lean, swing):
            sideways = math.cos(swing) * math.sin(lean)
            radial = math.sin(swing) * math.sin(lean)
            normal_aside = sideways / half_size[0]
            normal_outward = radial / half_size[1]
            glNormal3f(aside[0] * normal_aside + outward[0] * normal_outward,
                       aside[1] * normal_aside + outward[1] * normal_outward,
                       math.cos(lean) / height)
            self._vertex(center_x + aside[0] * sideways * half_size[0] + outward[0] * radial * half_size[1],
                         center_y + aside[1] * sideways * half_size[0] + outward[1] * radial * half_size[1],
                         self.band_height + math.cos(lean) * height)

        for ring in range(rings):
            glBegin(GL_QUAD_STRIP)
            for step in range(steps + 1):
                swing = math.tau * step / steps
                dome_vertex(math.pi / 2.0 * ring / rings, swing)
                dome_vertex(math.pi / 2.0 * (ring + 1) / rings, swing)
            glEnd()

    def _draw_ornaments(self):
        spacing = 360.0 / self.gem_count
        for index in range(self.gem_count):
            self._draw_dome(self.gem_orbit, self.gem_first_angle + index * spacing,
                            self.gem_half_size, self.gem_height, 6, 24)
            for orbit, angle in self.stud_rows:
                self._draw_dome(orbit, angle + index * spacing, (self.stud_radius, self.stud_radius),
                                self.stud_height, 3, 10)

    def _draw_letter(self, corners):
        points = self._rounded_path(corners)
        left_border, right_border = self._stroke_borders(points)
        middle = [self._from_pixel(point) for point in points]
        left_border = [self._from_pixel(point) for point in left_border]
        right_border = [self._from_pixel(point) for point in right_border]
        closed_indices = list(range(len(points))) + [0]
        glNormal3f(0.0, 0.0, 1.0)
        glBegin(GL_QUAD_STRIP)
        for index in closed_indices:
            self._picture_point(*middle[index])
            glVertex3f(*left_border[index], self.letter_height)
            glVertex3f(*right_border[index], self.letter_height)
        glEnd()
        for border, side in ((left_border, 1.0), (right_border, -1.0)):
            glBegin(GL_QUADS)
            for index, following in zip(closed_indices, closed_indices[1:]):
                along_x, along_y = self._direction(middle[index], middle[following])
                glNormal3f(along_y * side, -along_x * side, 0.0)
                for corner, height in ((index, self.disc_height), (following, self.disc_height),
                                       (following, self.letter_height), (index, self.letter_height)):
                    self._picture_point(*middle[corner])
                    glVertex3f(*border[corner], height)
            glEnd()

    def _compile(self):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        self._draw_coin()
        self._draw_ornaments()
        for corners in self.letter_paths:
            self._draw_letter(corners)
        glEndList()
        return display_list

    def face(self, eye):
        across = eye[0] - self.x
        toward = eye[2] - self.z
        self.yaw = math.degrees(math.atan2(across, toward))
        self.elevation = math.degrees(math.atan2(eye[1] - self.y, math.hypot(across, toward)))

    def _switch_on_light(self):
        for index in range(8):
            glDisable(GL_LIGHT0 + index)
        glPushMatrix()
        glLoadIdentity()
        glLightfv(GL_LIGHT0, GL_POSITION, self.light_direction + (0.0,))
        glPopMatrix()
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (self.diffuse_light,) * 3 + (1.0,))
        glLightfv(GL_LIGHT0, GL_SPECULAR, (self.specular_light,) * 3 + (1.0,))
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (self.ambient_light,) * 3 + (1.0,))
        glLightModeli(GL_LIGHT_MODEL_LOCAL_VIEWER, GL_TRUE)
        glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (1.0, 1.0, 1.0, 1.0))
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, self.shininess)
        glEnable(GL_LIGHT0)

    def draw(self, spin=0.0, growth=1.0):
        if growth <= 0.0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_LIGHTING_BIT | GL_TEXTURE_BIT | GL_CURRENT_BIT)
        glEnable(GL_LIGHTING)
        glEnable(GL_NORMALIZE)
        glDisable(GL_BLEND)
        glDisable(GL_CULL_FACE)
        self._switch_on_light()
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        glColor3f(1.0, 1.0, 1.0)
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(self.yaw, 0.0, 1.0, 0.0)
        glRotatef(-self.elevation, 1.0, 0.0, 0.0)
        glRotatef(spin, 0.0, 1.0, 0.0)
        glScalef(self.size * growth, self.size * growth, self.size * growth)
        glCallList(self.display_list)
        glRotatef(180.0, 0.0, 1.0, 0.0)
        glCallList(self.display_list)
        glPopMatrix()
        glPopAttrib()
