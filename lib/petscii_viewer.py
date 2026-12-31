from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_TEXTURE_2D, glClear, glClearColor, glEnable,
)

from lib.demo_viewer import DemoViewer
from lib.globals import Constants


class PetsciiViewer(DemoViewer):

    def __init__(self, title, fps=Constants.FPS):
        super().__init__(Constants.WIDTH, Constants.HEIGHT, title, fps)

    def setup(self):
        glClearColor(0.0, 0.0, 0.0, 1.0)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)
        self.animation = self.create_animation()

    def create_animation(self):
        raise NotImplementedError

    def step(self):
        self.animation.update()
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.animation.draw()
