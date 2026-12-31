import os
import sys
from pathlib import Path

import pygame

demos_directory = Path(__file__).resolve().parents[3]
if str(demos_directory) not in sys.path:
    sys.path.append(str(demos_directory))
os.environ["PATH"] += os.pathsep
