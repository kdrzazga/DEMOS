import os
import sys
import time

BLENDER_FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [BLENDER_FOLDER, os.path.abspath(os.path.join(BLENDER_FOLDER, "..", "..", ".."))]

from ares_vallis import AresVallis
from chryse_planitia import ChrysePlanitia
from mars_scene import MODELS_FOLDER, MarsScene
from terra_sirenum import TerraSirenum

BUILDERS = {"terra_sirenum": TerraSirenum, "chryse_planitia": ChrysePlanitia, "ares_vallis": AresVallis}


def build_models(arguments):
	replacing = "--replace" in arguments
	names = [argument for argument in arguments if argument != "--replace"] or list(BUILDERS)
	for name in names:
		if os.path.exists(os.path.join(MODELS_FOLDER, name + ".blend")) and not replacing:
			print("kept", name, "- add --replace to overwrite it")
			continue
		started = time.time()
		scene = MarsScene()
		BUILDERS[name]().build(scene)
		scene.save(name)
		print("seconds", round(time.time() - started, 1), flush=True)


build_models(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
