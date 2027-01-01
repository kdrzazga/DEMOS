import demos_path
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective
from pygame.locals import MOUSEMOTION, MOUSEWHEEL

from lesson11_helpers import Crate
from lib.demo_viewer import DemoViewer
from lib.orbit_camera import OrbitCamera
from tutorial_window import Scene


class CrateTownScene(Scene):
    def __init__(self):
        self.camera = OrbitCamera(30.0, 25.0, 7.0)
        self.camera.nearest = 3.0
        self.camera.farthest = 15.0
        self.camera.idle_spin_degrees = 0.3
        self.camera.idle_frames_before_spin = 180
        self.crates = (
            self.tower(-1.2, -1.0, 1.8, (0.9, 0.4, 0.35)),
            self.tower(1.1, -1.2, 1.1, (0.4, 0.75, 0.45)),
            self.tower(-1.0, 1.1, 0.6, (0.35, 0.55, 0.95)),
            self.tower(1.2, 1.0, 1.4, (0.95, 0.8, 0.35)))

    def tower(self, x, z, height, color):
        return Crate((x - 0.35, -1.2, z - 0.35),
                     (x + 0.35, height - 1.2, z + 0.35), color)

    def update(self, seconds):
        self.camera.spin_when_idle()

    def draw(self):
        for crate in self.crates:
            crate.draw()


class OrbitDemo(DemoViewer):
    def __init__(self):
        super().__init__(800, 600, "Lesson 12 - look around")

    def setup(self):
        glClearColor(0.04, 0.05, 0.09, 1.0)
        glEnable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        gluPerspective(45.0, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        self.scene = CrateTownScene()

    def handle_event(self, event):
        super().handle_event(event)
        if event.type == MOUSEMOTION and event.buttons[0]:
            self.scene.camera.drag(*event.rel)
        elif event.type == MOUSEWHEEL:
            self.scene.camera.zoom(event.y)

    def step(self):
        self.scene.update(self.delta_seconds)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.scene.camera.apply()
        self.scene.draw()


if __name__ == "__main__":
    OrbitDemo().run()
