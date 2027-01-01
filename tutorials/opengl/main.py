import ctypes
import sys
from pathlib import Path

project_directory = Path(__file__).resolve().parent
snippets_directory = project_directory / "snippets"
demos_directory = project_directory.parents[1]
sys.path.insert(0, str(snippets_directory))
sys.path.insert(0, str(project_directory))
sys.path.append(str(demos_directory))

from tutorial.application import TutorialApplication


def use_full_screen_resolution():
    if sys.platform == "win32":
        per_monitor_aware_v2 = ctypes.c_void_p(-4)
        ctypes.windll.user32.SetProcessDpiAwarenessContext(per_monitor_aware_v2)


def main():
    windowed = "w" in sys.argv[1:]
    if not windowed:
        use_full_screen_resolution()
    TutorialApplication(project_directory, demos_directory, windowed).run()


if __name__ == "__main__":
    main()
