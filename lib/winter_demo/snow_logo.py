import pygame
from OpenGL.GL import *
from OpenGL.GLU import *


class SnowLogo:
    def __init__(self, image_path, right, top, width, ground_height):
        surface = pygame.image.load(image_path)
        self.width = width
        self.depth = width * surface.get_height() / surface.get_width()
        self.left = right - width
        self.top = top
        self.ground_height = ground_height
        self.lift = 0.035
        self.columns = 12
        self.rows = 4
        self.texture = self._upload(surface)
        self.display_list = self._compile()

    def _upload(self, surface):
        pixels = pygame.image.tobytes(surface.convert_alpha(), "RGBA", True)
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGBA, surface.get_width(), surface.get_height(),
                          GL_RGBA, GL_UNSIGNED_BYTE, pixels)
        glBindTexture(GL_TEXTURE_2D, 0)
        return texture

    def _surface_point(self, across, down):
        x = self.left + across * self.width
        z = self.top + down * self.depth
        return x, self.ground_height(x, z) + self.lift, z

    def _compile(self):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        for row in range(self.rows):
            glBegin(GL_QUAD_STRIP)
            for column in range(self.columns + 1):
                across = column / self.columns
                for down in ((row + 1) / self.rows, row / self.rows):
                    glTexCoord2f(across, 1.0 - down)
                    glVertex3f(*self._surface_point(across, down))
            glEnd()
        glEndList()
        return display_list

    def _draw_picture(self):
        glCallList(self.display_list)

    def draw(self, opacity):
        if opacity <= 0.0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_POLYGON_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_CULL_FACE)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-1.0, -2.0)
        glDepthFunc(GL_LEQUAL)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glColor4f(1.0, 1.0, 1.0, opacity)
        self._draw_picture()
        glBindTexture(GL_TEXTURE_2D, 0)
        glPopAttrib()
