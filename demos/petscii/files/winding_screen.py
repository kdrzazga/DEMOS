from OpenGL.GL import GL_TEXTURE_2D, glColor3f, glEnable

from demos.petscii.files.c64_base_screen import C64BaseScreen
from lib.globals import Constants
from demos.petscii.files.screen_winding_anim import ScreenWindingAnim
from lib.drawing import draw_textured_rectangle


class WindingScreen(C64BaseScreen):

    def __init__(self):
        super().__init__()
        self.winding = ScreenWindingAnim(self.screen_surface,
                                         char_size=Constants.WIDTH // Constants.COLUMNS,
                                         border=0)

    def update(self, frame):
        super().update(frame)
        if self.arrived():
            self.winding.update(1.0 / Constants.FPS)

    def draw_header(self, frame):
        self.screen_surface.fill((0, 0, 0))
        self.winding.draw()
        self.draw_bruce_stage()
        self._upload(self.screen_surface)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1.0, 1.0, 1.0)
        draw_textured_rectangle(-self.inset_w, self.inset_h, self.inset_w, -self.inset_h)
