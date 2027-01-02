import contextlib
import ctypes
import io
import os
import sys


def _verbose_requested():
    return any(arg.lower() in ("v", "verbose") for arg in sys.argv[1:])


def _import_arcade(verbose):
    """Import arcade. Unless verbose, swallow only its 'Running without PyMunk'
    notice -- arcade prints that with a bare print() to stdout (not logging or
    warnings) when this interpreter can't load the optional pymunk hitbox backend,
    so it can only be filtered at the stream level. Anything else arcade prints
    during import is passed through untouched.

    arcade's __init__ appends its lib folder to PATH without a ';' separator,
    which glues it onto the last PATH entry -- pygame's DLL folder -- so SDL_image
    can no longer find libpng16-16.dll when the first PNG is loaded. Ending PATH
    with a separator first makes arcade's entry a separate one."""
    os.environ["PATH"] += os.pathsep
    if verbose:
        import arcade
        return arcade
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        import arcade
    kept = "".join(line for line in buffer.getvalue().splitlines(keepends=True)
                   if "Running without PyMunk" not in line)
    if kept:
        sys.stdout.write(kept)
    return arcade


def use_full_screen_resolution():
    if sys.platform == "win32":
        per_monitor_aware_v2 = ctypes.c_void_p(-4)
        ctypes.windll.user32.SetProcessDpiAwarenessContext(per_monitor_aware_v2)


def close_boot_splash():
    """Dismiss the PyInstaller 'DECRUNCHING' boot splash. The module only exists
    inside a frozen build that was bundled with a splash, so it's a no-op when
    running from source."""
    try:
        import pyi_splash  # injected by PyInstaller when the exe has a splash
    except ImportError:
        return
    try:
        pyi_splash.close()
    except Exception:
        pass


def kna_demo(windowed, triggered, house_style):
    arcade = _import_arcade(_verbose_requested())
    from demos.demo1.main import Demo1
    close_boot_splash()
    Demo1(windowed=windowed, triggered=triggered)
    arcade.run()


def pc45_demo(windowed, triggered, house_style):
    from demos.pc45.main import GlDemo
    close_boot_splash()
    GlDemo(windowed=windowed, triggered=triggered).run()


def petscii_demo(windowed, triggered, house_style):
    _import_arcade(_verbose_requested())
    from demos.petscii.files.petsciidemo import PetsciiDemo
    close_boot_splash()
    PetsciiDemo(windowed=windowed, triggered=triggered).run()


def c64(windowed, triggered, house_style):
    from demos.forty_five.demo import c64_demo
    close_boot_splash()
    c64_demo(windowed=windowed, triggered=triggered)


def pixelove_ole(windowed, triggered, house_style):
    _import_arcade(_verbose_requested())
    from demos.pixeloveole.main import PixeloveOle
    close_boot_splash()
    PixeloveOle(windowed=windowed, triggered=triggered).run()


def pixelove_ole3(windowed, triggered, house_style):
    from demos.pixeloveole3.main import PixeloveOle3
    close_boot_splash()
    PixeloveOle3(1280, 720, "Pixelove Ole 3", windowed=windowed, triggered=triggered).run()


def winter_demo(windowed, triggered, house_style):
    from demos.WinterDemo26.main import WinterDemo
    classic = any(arg.lower() in ("classic", "dzisiaj") for arg in sys.argv[1:])
    close_boot_splash()
    WinterDemo(windowed=windowed, triggered=triggered, house_style=house_style, classic=classic).run()


def winter27_demo(windowed, triggered, house_style):
    from demos.WinterDemo27.main import WinterDemo27
    close_boot_splash()
    WinterDemo27(windowed=windowed, triggered=triggered).run()


def winter28_demo(windowed, triggered, house_style):
    from demos.WinterDemo28.main import WinterDemo28
    close_boot_splash()
    WinterDemo28(windowed=windowed, triggered=triggered).run()


def retrosfera10_demo(windowed, triggered, house_style):
    from demos.retrosfera10.main import Retrosfera10Demo
    shorts = any(arg.lower() in ("s", "shorts", "shorts-view") for arg in sys.argv[1:])
    close_boot_splash()
    Retrosfera10Demo(windowed=windowed, triggered=triggered, house_style=house_style, shorts=shorts).run()


def jack_demo(windowed, triggered, house_style):
    from demos.jack.main import JackDemo
    close_boot_splash()
    JackDemo(windowed=windowed, triggered=triggered).run()


def retro_glasses(windowed, triggered, house_style):
    _import_arcade(_verbose_requested())
    from demos.retro_glasses.main import RetroGlasses
    close_boot_splash()
    RetroGlasses(windowed=windowed, triggered=triggered).run()


def retro_neons(windowed, triggered, house_style):
    from demos.retro_neons.main import RetroNeons
    close_boot_splash()
    RetroNeons(windowed=windowed, triggered=triggered).run()


def castle_town(windowed, triggered, house_style):
    from demos.homm.main import CastleTownDemo
    close_boot_splash()
    CastleTownDemo(windowed=windowed, triggered=triggered).run()


def world_divided(windowed, triggered, house_style):
    from demos.divided.main import DividedDemo
    close_boot_splash()
    DividedDemo(1280, 720, "World divided", windowed=windowed, triggered=triggered).run()


def wars_demo(windowed, triggered, house_style):
    from demos.wars.main import WarsDemo
    close_boot_splash()
    WarsDemo(windowed=windowed, triggered=triggered).run()


def mars_demo(windowed, triggered, house_style):
    from demos.mars_trip.main import MarsDemo
    close_boot_splash()
    MarsDemo(windowed=windowed, triggered=triggered).run()


def money_demo(windowed, triggered, house_style):
    from demos.money_history.main import MoneyDemo
    close_boot_splash()
    MoneyDemo(windowed=windowed, triggered=triggered).run()


# demo name -> launcher; every launcher takes the same (windowed, triggered, house_style)
DEMOS = {
    "kna": kna_demo,
    "pc45": pc45_demo,
    "p3dscii": petscii_demo,
    "45": c64,
    "po": pixelove_ole, #cannot be built to exe, due to execution loop
    "pixeloveole3": pixelove_ole3,
    "winter": winter_demo,
    "winter27": winter27_demo,
    "winter28": winter28_demo,
    "retrosfera10": retrosfera10_demo,
    "jack": jack_demo,
    "glasses": retro_glasses,
    "neons": retro_neons,
    "homm": castle_town,
    "divided": world_divided,
    "wars": wars_demo,
    "mars": mars_demo,
    "money": money_demo,
}

DEFAULT_DEMO = "winter28"


if __name__ == "__main__":
    args = [arg.lower() for arg in sys.argv[1:]]
    triggered = any(arg in ("t", "trigger", "triggered") for arg in args)
    windowed = any(arg in ("w", "window", "windowed") for arg in args)
    house_style = "detailed" if any(arg in ("d", "detailed") for arg in args) else "simple"
    name = next((arg for arg in args if arg in DEMOS), DEFAULT_DEMO)
    use_full_screen_resolution()
    DEMOS[name](windowed, triggered, house_style)
