import sys
from pathlib import Path

project_directory = Path(__file__).resolve().parent
snippets_directory = project_directory / "snippets"
demos_directory = project_directory.parents[1]
sys.path.insert(0, str(snippets_directory))
sys.path.insert(0, str(project_directory))
sys.path.append(str(demos_directory))

from tutorial.application import TutorialApplication


def main():
    TutorialApplication(project_directory, demos_directory).run()


if __name__ == "__main__":
    main()
