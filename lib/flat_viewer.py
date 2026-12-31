from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

from lib.demo_viewer import DemoViewer


class FlatViewer(DemoViewer):

    def __init__(self, width, height, title, camera_distance, background):
        self.camera_distance = camera_distance
        self.background = background
        self.field_of_view = 45.0
        super().__init__(width, height, title)

    def setup(self):
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.field_of_view, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        glClearColor(*self.background, 1.0)
        self.build()

    def build(self):
        pass

    def update(self, delta_seconds):
        pass

    def draw(self):
        pass

    def step(self):
        self.update(self.delta_seconds)
        glClear(GL_COLOR_BUFFER_BIT)
        glLoadIdentity()
        glTranslatef(0.0, 0.0, -self.camera_distance)
        self.draw()
