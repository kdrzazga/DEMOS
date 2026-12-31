import time


class BaseDemo:
    """Launch parameters shared by every demo, regardless of the graphics
    framework it is built on (arcade or pygame + OpenGL).

    Two knobs are unified across all demos:

    * ``windowed``  - run in a window instead of fullscreen. Fullscreen is the
      default; pass ``windowed=True`` while developing.
    * ``triggered`` - start paused on a blank screen and only begin on the
      first mouse click. Very handy for lining up a screen recording.

    Framework-specific subclasses wire their own event system to :meth:`trigger`
    and override :meth:`on_start` to kick off music / audio when the demo
    actually begins.
    """

    def __init__(self, windowed=False, triggered=False):
        self.windowed = windowed
        self.triggered = triggered
        self.paused = triggered
        self.frame_number = 0
        self.first_frame_time = None

    def count_frame(self):
        if self.first_frame_time is None:
            self.first_frame_time = time.perf_counter()
        self.frame_number += 1

    def shortcuts_enabled(self):
        return self.windowed

    def skip_to(self, seconds, frame_number):
        self.first_frame_time = time.perf_counter() - seconds
        self.frame_number = frame_number

    def time_text(self):
        seconds = 0.0 if self.first_frame_time is None else time.perf_counter() - self.first_frame_time
        minutes, milliseconds = divmod(int(seconds * 1000.0), 60000)
        return "%02d:%02d:%03d [%d]" % (minutes, milliseconds // 1000, milliseconds % 1000, self.frame_number)

    def log_frame(self, label=""):
        if self.shortcuts_enabled():
            print(label + self.time_text(), flush=True)

    def trigger(self):
        """Leave the triggered-start pause. Safe to call on every mouse click:
        it only does something the first time, while still paused."""
        if self.paused:
            self.paused = False
            self.on_start()

    def on_start(self):
        """Called once, when a triggered demo actually begins. Override to
        start music / audio. No-op by default."""
