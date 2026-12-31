import os
import sys

from pygame.locals import K_SPACE

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, _ROOT)

from demos.petscii.files.bruce_lee_kick_animation import BruceLeeKickAnimation
from lib.petscii_viewer import PetsciiViewer


class BruceLeeKickTest(PetsciiViewer):
    """Preview the spinning 3D Bruce Lee kick model on its own: he flies up from
    the bottom into the bottom centre and turns slowly. Press SPACE to replay the
    fly-in, ESC (or close the window) to quit."""

    def create_animation(self):
        bruce = BruceLeeKickAnimation()
        bruce.start()
        return bruce

    def on_key(self, key):
        if key == K_SPACE:
            self.animation.phase = BruceLeeKickAnimation.WAIT   # rewind, then fly in again
            self.animation.start()


if __name__ == "__main__":
    BruceLeeKickTest("Bruce Lee Kick PETSCII 3D").run()
