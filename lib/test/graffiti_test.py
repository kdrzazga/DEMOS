import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.graffitti.graffiti_viewer import GraffitiViewer
from lib.graffitti.kna.komoda_amiga_graffiti import KomodaAmigaGraffiti


if __name__ == "__main__":
	GraffitiViewer("KOMODA & AMIGA", KomodaAmigaGraffiti, surface_height=5.6, wave_stagger_seconds=0.08).run()
