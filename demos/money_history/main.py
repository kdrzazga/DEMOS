import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

import OpenGL

OpenGL.ERROR_CHECKING = False

from OpenGL.GL import *

from lib.pygame_demo import PygameDemo


class MoneyDemo(PygameDemo):

	def __init__(self, windowed=False, triggered=False):
		super().__init__(1280, 720, "History of Money", fps=60, opengl=True, windowed=windowed, triggered=triggered)

	def setup(self):
		glClearColor(0.0, 0.0, 0.0, 1.0)

	def step(self):
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)


if __name__ == "__main__":
	arguments = [argument.lower() for argument in sys.argv[1:]]
	MoneyDemo(windowed=any(argument in ("w", "window", "windowed") for argument in arguments),
	          triggered=any(argument in ("t", "trigger", "triggered") for argument in arguments)).run()
