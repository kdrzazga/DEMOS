import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from demos.retro_glasses.graffiti.thanks_for_watching_graffiti import ThanksForWatchingGraffiti
from lib.graffitti.graffiti_viewer import GraffitiViewer


if __name__ == "__main__":
    GraffitiViewer("THANKS FOR WATCHING", ThanksForWatchingGraffiti, surface_height=2.9,
                   wave_stagger_seconds=0.15).run()
