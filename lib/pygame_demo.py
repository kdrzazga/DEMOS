import pygame
from pygame.locals import DOUBLEBUF, FULLSCREEN, KEYDOWN, KEYUP, K_ESCAPE, K_f, MOUSEBUTTONDOWN, OPENGL, QUIT
from OpenGL.GL import GL_COLOR_BUFFER_BIT, glClear, glFinish, glViewport

from lib.base_demo import BaseDemo


class PygameDemo(BaseDemo):
    """Base for pygame + OpenGL demos.

    Owns the window and the main loop, and handles the events that every demo
    shares: quit on ESC / window close, and un-pause a triggered start on the
    first mouse click. Subclasses fill in the per-demo pieces:

    * :meth:`setup` - one-time GL state / resource loading, run after the window
      exists but before the loop (and before the initial pause is applied).
    * :meth:`step`  - advance and render a single frame; only called while the
      demo is running (i.e. not paused).

    and may override :meth:`handle_event` (extra keys), :meth:`render_paused`
    (the blank holding frame), :meth:`on_pause` (entering the triggered pause)
    and :meth:`on_start` (leaving it).
    """

    def __init__(self, width, height, title, fps=60, opengl=True,
                 windowed=False, triggered=False):
        super().__init__(windowed=windowed, triggered=triggered)
        self.width = width
        self.height = height
        self.title = title
        self.fps = fps

        pygame.init()
        pygame.mouse.set_visible(False)
        self.configure_window()
        flags = 0
        if opengl:
            flags |= DOUBLEBUF | OPENGL
        if self.windowed:
            pygame.display.set_mode((self.width, self.height), flags)
        else:
            # Fullscreen at the monitor's own resolution: passing (0, 0) makes SDL
            # use the current desktop mode, so the GL drawable, the reported size and
            # the viewport all agree. Requesting a fixed non-native size instead let
            # the packaged exe's SDL render into a smaller drawable than the source
            # did, which shifted everything sideways. The content is authored at
            # width:height and simply fills the screen -- no letterboxing, no
            # adapting to other aspect ratios.
            flags |= FULLSCREEN
            pygame.display.set_mode((0, 0), flags)
        pygame.display.set_caption(self.title)
        if opengl:
            glViewport(0, 0, *pygame.display.get_surface().get_size())

        self.clock = pygame.time.Clock()
        self.running = False
        self.synchronized_start = False
        self.warm_up_frames = 10
        self.music_wait_limit = 20000
        self.music_requested_at = None

        self.setup()
        if self.paused:
            self.on_pause()

    @property
    def delta_seconds(self):
        return self.clock.get_time() / 1000.0

    # ---- template hooks -------------------------------------------------
    def configure_window(self):
        pass

    def on_mouse_down(self, event):
        pass

    def finish(self):
        pass

    def setup(self):
        """One-time GL state and resource loading. Override."""

    def step(self):
        """Advance and render one frame. Override."""

    def handle_event(self, event):
        """Handle a demo-specific event (extra keys, etc.). Override."""

    def render_paused(self):
        """Draw the blank holding frame while a triggered demo waits."""
        glClear(GL_COLOR_BUFFER_BIT)

    def on_pause(self):
        """Called once at construction when the demo starts paused. Override to
        e.g. pause music that autostarted."""

    def warm_up(self):
        glClear(GL_COLOR_BUFFER_BIT)

    def start_music(self):
        pass

    # ---- synchronized start ---------------------------------------------
    def _waiting_to_start(self):
        if not self.synchronized_start:
            return False
        if self.warm_up_frames > 0:
            self.warm_up()
            glFinish()
            self.warm_up_frames -= 1
            return True
        if self.paused:
            return True
        if self.music_requested_at is None:
            self.start_music()
            self.music_requested_at = pygame.time.get_ticks()
            return True
        if self._music_flowing() or self._music_unavailable():
            self.synchronized_start = False
            self.clock.tick()
        return self.synchronized_start

    def _music_flowing(self):
        try:
            pygame.mixer.music.pause()
            mixed_milliseconds = pygame.mixer.music.get_pos()
            pygame.mixer.music.unpause()
            return mixed_milliseconds > 0
        except pygame.error:
            return False

    def _music_unavailable(self):
        if pygame.time.get_ticks() - self.music_requested_at >= self.music_wait_limit:
            return True
        try:
            return not pygame.mixer.music.get_busy()
        except pygame.error:
            return True

    # ---- main loop ------------------------------------------------------
    def run(self):
        self.running = True
        while self.running:
            self._process_events()
            if self._waiting_to_start() or self.paused:
                self.render_paused()
            else:
                self.count_frame()
                self.step()
            pygame.display.flip()
            self.clock.tick(self.fps)
        self.finish()
        pygame.quit()

    def _process_events(self):
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                self.running = False
            elif event.type == MOUSEBUTTONDOWN:
                self.trigger()
                self.on_mouse_down(event)
            elif event.type in (KEYDOWN, KEYUP) and not self.shortcuts_enabled():
                continue
            else:
                if event.type == KEYDOWN and event.key == K_f:
                    self.log_frame()
                self.handle_event(event)
