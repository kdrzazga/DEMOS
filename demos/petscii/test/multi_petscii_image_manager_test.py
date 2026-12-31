import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, _ROOT)

from demos.petscii.files.petscii.images.multi_petscii_image_manager import MultiPetsciiImageManager
from lib.petscii_viewer import PetsciiViewer


class MultiPetsciiImageManagerTest(PetsciiViewer):

    def create_animation(self):
        return MultiPetsciiImageManager()


if __name__ == "__main__":
    MultiPetsciiImageManagerTest("Captions on a curved surface", 60).run()
