import os
import sys

from pygame.locals import K_SPACE
from OpenGL.GL import glClearColor

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, _ROOT)

from demos.petscii.files.yamo_animation import YamoAnimation
from lib.petscii_viewer import PetsciiViewer


class YamoTest(PetsciiViewer):
    """Preview the spinning 3D Yamo model on its own: it flies up from the bottom
    into the bottom centre and turns slowly. Press SPACE to replay the fly-in,
    ESC (or close the window) to quit."""

    def setup(self):
        super().setup()
        glClearColor(0.5, 0.1, 0.1, 1.0)
        self.frames = 0

    def create_animation(self):
        yamo = YamoAnimation()
        yamo.start()
        return yamo

    def on_key(self, key):
        if key == K_SPACE:
            self.animation.phase = YamoAnimation.WAIT   # rewind, then fly in again
            self.animation.start()

    def step(self):
        super().step()
        if self.frames % 200 == 99:
            self.animation.image.fall()
            self.animation.refresh_pose()
        if self.frames % 200 == 199:
            self.animation.image.stand()
            self.animation.refresh_pose()
        self.frames += 1
        print(self.frames)


if __name__ == "__main__":
    YamoTest("Yamo PETSCII 3D").run()
