import os
import sys

BLENDER_FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BLENDER_FOLDER)

from chiang_kai_shek import ChiangKaiShek
from ho_chi_minh import HoChiMinh
from mao_zedong import MaoZedong
from statue_scene import MODELS_FOLDER, StatueScene

BUILDERS = {"mao_zedong": MaoZedong, "chiang_kai_shek": ChiangKaiShek, "ho_chi_minh": HoChiMinh}


def build_statues(arguments):
	replacing = "--replace" in arguments
	for name in [argument for argument in arguments if argument != "--replace"] or list(BUILDERS):
		if os.path.exists(os.path.join(MODELS_FOLDER, name + ".blend")) and not replacing:
			print("kept", name, "- add --replace to overwrite it")
			continue
		scene = StatueScene()
		BUILDERS[name]().build(scene)
		scene.save(name)
		print("built", name, flush=True)


build_statues(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
