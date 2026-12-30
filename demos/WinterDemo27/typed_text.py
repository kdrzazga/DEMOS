import pygame
from OpenGL.GL import *


class TypedText:
    def __init__(self, text, ink_left, ink_top):
        self.text = text
        self.ink_left = ink_left
        self.ink_top = ink_top
        self.font_name = "verdana"
        self.font_size = 48
        self.authored_screen_size = (1100, 700)
        self.color = (255, 245, 0)
        self.letter_time = 0.1
        self.letters_shown = 0
        self.letter_ends = ()
        self.screen_size = None
        self.size = (0, 0)
        self.left = 0
        self.top = 0
        self.texture = None

    def duration(self):
        return self.letter_time * len(self.text)

    def update(self, typing_for):
        self.letters_shown = max(0, min(len(self.text), int(typing_for / self.letter_time)))

    def render(self, screen_size):
        pygame.font.init()
        self.screen_size = screen_size
        scale_across, scale_down = (actual / authored for actual, authored in zip(screen_size, self.authored_screen_size))
        font = pygame.font.SysFont(self.font_name, round(self.font_size * scale_down))
        surface = font.render(self.text, True, self.color)
        self.letter_ends = [font.size(self.text[:count])[0] for count in range(len(self.text) + 1)]
        self.size = surface.get_size()
        ink = surface.get_bounding_rect()
        self.left = round(self.ink_left * scale_across) - ink.left
        self.top = round(self.ink_top * scale_down) - ink.top
        return surface

    def prepare(self):
        if self.texture is not None:
            return
        surface = self.render(pygame.display.get_surface().get_size())
        self.texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        for setting, value in ((GL_TEXTURE_MIN_FILTER, GL_NEAREST), (GL_TEXTURE_MAG_FILTER, GL_NEAREST),
                               (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE), (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)):
            glTexParameteri(GL_TEXTURE_2D, setting, value)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, *self.size, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                     pygame.image.tobytes(surface, "RGBA"))
        glBindTexture(GL_TEXTURE_2D, 0)

    def _draw_typed_part(self):
        width, height = self.size
        typed_width = min(self.letter_ends[self.letters_shown], width)
        glBegin(GL_QUADS)
        for across, down in ((0, 0), (0, 1), (1, 1), (1, 0)):
            glTexCoord2f(across * typed_width / width, down)
            glVertex2f(self.left + across * typed_width, self.top + down * height)
        glEnd()

    def draw(self):
        if self.letters_shown == 0:
            return
        self.prepare()
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0.0, self.screen_size[0], self.screen_size[1], 0.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT)
        for feature in (GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_CULL_FACE):
            glDisable(feature)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        self._draw_typed_part()
        glBindTexture(GL_TEXTURE_2D, 0)
        glPopAttrib()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
