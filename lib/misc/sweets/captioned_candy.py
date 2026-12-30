import pygame
from OpenGL.GL import *
from OpenGL.GLU import *

from lib.misc.sweets.candy import Candy


class CaptionedCandy(Candy):
    def __init__(self, size, dominating_color, support_color1, support_color2=None, caption_lines=("Merry", "Christmas"),
                 font_path=None):
        super().__init__(size, dominating_color, support_color1, support_color2)
        self.has_light_model = False
        self.caption_lines = caption_lines
        self.font_path = font_path
        self.core_radii = (0.350, 0.240, 0.150)
        self.core_power = 5.0
        self.caption_width = 0.47
        self.caption_lift = 0.005
        self.font_size = 420
        self.line_overlap = 0.80
        self.outline = 7
        self.margin = 24
        self.caption_columns = 32
        self.caption_rows = 24
        self.light_gold = (255, 236, 140)
        self.deep_gold = (226, 158, 30)
        self.outline_color = (92, 8, 10)
        self.caption_height = None
        self.caption_texture = None
        self.caption_list = None

    def part_name(self):
        return "plain_candy"

    def _inked_line(self, font, line, color):
        rendered = font.render(line, True, color)
        padded = pygame.Surface((rendered.get_width() + 2 * font.get_height() // 4, rendered.get_height()), pygame.SRCALPHA)
        padded.blit(rendered, (font.get_height() // 4, 0))
        return padded

    def _gilded(self, mask_surface):
        width, height = mask_surface.get_size()
        gradient = pygame.Surface((1, 5), pygame.SRCALPHA)
        for row, color in enumerate((self.light_gold, self.deep_gold, self.light_gold, self.deep_gold, self.light_gold)):
            gradient.set_at((0, row), (*color, 255))
        gilded = pygame.transform.smoothscale(gradient, (width, height))
        gilded.blit(mask_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return gilded

    def caption_surface(self):
        pygame.font.init()
        font = pygame.font.Font(self.font_path, self.font_size)
        lines = [self._inked_line(font, line, (255, 255, 255)) for line in self.caption_lines]
        crops = [line.get_bounding_rect() for line in lines]
        step = int(font.get_height() * self.line_overlap)
        border = self.outline + self.margin
        width = max(crop.width for crop in crops) + 2 * border
        height = step * (len(lines) - 1) + font.get_height() + 2 * border
        ink = pygame.Surface((width, height), pygame.SRCALPHA)
        for index, (line, crop) in enumerate(zip(lines, crops)):
            ink.blit(line, ((width - crop.width) // 2 - crop.x, border + index * step))
        shadow = ink.copy()
        shadow.fill((*self.outline_color, 255), special_flags=pygame.BLEND_RGBA_MULT)
        caption = pygame.Surface((width, height), pygame.SRCALPHA)
        for shift_x in range(-self.outline, self.outline + 1, 2):
            for shift_y in range(-self.outline, self.outline + 1, 2):
                if shift_x * shift_x + shift_y * shift_y <= self.outline * self.outline:
                    caption.blit(shadow, (shift_x, shift_y))
        caption.blit(self._gilded(ink), (0, 0))
        crop = caption.get_bounding_rect().inflate(2 * self.margin, 2 * self.margin).clip(caption.get_rect())
        return caption.subsurface(crop).copy()

    def _upload(self, surface):
        pixels = pygame.image.tobytes(surface, "RGBA", True)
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

    def front_depth(self, x, y):
        half_width, half_height, half_depth = self.core_radii
        rest = 1.0 - abs(x / half_width) ** self.core_power - abs(y / half_height) ** self.core_power
        return half_depth * max(0.0, rest) ** (1.0 / self.core_power)

    def _compile_caption(self):
        display_list = glGenLists(1)
        glNewList(display_list, GL_COMPILE)
        for row in range(self.caption_rows):
            glBegin(GL_QUAD_STRIP)
            for column in range(self.caption_columns + 1):
                across = column / self.caption_columns
                for up in (row / self.caption_rows, (row + 1) / self.caption_rows):
                    x = (across - 0.5) * self.caption_width
                    y = (up - 0.5) * self.caption_height
                    glTexCoord2f(across, up)
                    glVertex3f(x, y, self.front_depth(x, y) + self.caption_lift)
            glEnd()
        glEndList()
        return display_list

    def prepare(self):
        super().prepare()
        if self.caption_list is None:
            surface = self.caption_surface()
            self.caption_height = self.caption_width * surface.get_height() / surface.get_width()
            self.caption_texture = self._upload(surface)
            self.caption_list = self._compile_caption()

    def _draw_details(self):
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, self.caption_texture)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glCallList(self.caption_list)
        glBindTexture(GL_TEXTURE_2D, 0)
        glPopAttrib()
