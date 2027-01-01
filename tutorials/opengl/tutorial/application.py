import pygame
from OpenGL.GL import *

from tutorial.clipboard import Clipboard
from tutorial.code_page import CodePageLoader
from tutorial.code_panel import CodePanel
from tutorial.effect_explanations import EFFECT_EXPLANATIONS
from tutorial.effect_lessons import PlasmaLesson, SaturnLesson, TunnelLesson
from tutorial.explanations import EXPLANATIONS
from tutorial.framework_explanations import FRAMEWORK_EXPLANATIONS
from tutorial.framework_lessons import (FirstDemoLesson, HelpersLesson, OrbitCameraLesson,
                                        SmoothMovementLesson)
from tutorial.lessons import (BallLesson, LineLesson, MeshLesson, PictureBallLesson, PictureLesson,
                              PixelLesson, SeaLesson, TriangleLesson, TrihedronLesson)
from tutorial.live_lesson import LiveLesson
from tutorial.overlay import Overlay
from tutorial.scene_view import SceneView
from tutorial.snippet_runner import SnippetRunner
from tutorial.text_bar import TextBar
from tutorial.tooltip import Tooltip
from tutorial.ui_scale import UiScale
from tutorial.version_saver import VersionSaver
from tutorial.winter_explanations import WINTER_EXPLANATIONS
from tutorial.winter_lessons import FallingSnowLesson, SnowmanLesson


class TutorialApplication:
    def __init__(self, tutorial_directory, demos_directory, windowed=False):
        self.designed_size = (1366, 768)
        self.page_loader = CodePageLoader(tutorial_directory, demos_directory,
                                          EXPLANATIONS | FRAMEWORK_EXPLANATIONS
                                          | WINTER_EXPLANATIONS | EFFECT_EXPLANATIONS)
        self.background_color = (0.04, 0.05, 0.09, 1.0)
        self.divider_color = (0.25, 0.28, 0.40, 1.0)
        self.longest_frame = 0.1
        self.wheel_lines = 3
        self.next_lesson_keys = {pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_RIGHT}
        self.previous_lesson_keys = {pygame.K_LEFT}
        self.scroll_up_keys = (pygame.K_UP, pygame.K_w)
        self.scroll_down_keys = (pygame.K_DOWN, pygame.K_s)
        self.pause_keys = {pygame.K_o, pygame.K_k, pygame.K_h, pygame.K_p}
        self.original_code_key = pygame.K_F8
        self.key_repeat_delay = 400
        self.key_repeat_interval = 35
        self.is_paused = False
        self.is_tooltip_hidden = False
        self.is_selecting = False
        self.clipboard = Clipboard()
        pygame.init()
        pygame.display.set_caption("OpenGL in Python - animated tutorial")
        self.open_window(windowed)
        self.window_width, self.window_height = pygame.display.get_surface().get_size()
        self.clock = pygame.time.Clock()
        half_width = self.window_width // 2
        scale = UiScale.fitting((self.window_width, self.window_height), self.designed_size)
        title_height = scale.pixels(48)
        caption_height = scale.pixels(56)
        self.overlay = Overlay(self.window_width, self.window_height)
        self.scene_view = SceneView(0, 0, half_width, self.window_height)
        self.title_bar = TextBar(0, 0, half_width, title_height, 20, scale)
        self.caption_bar = TextBar(0, self.window_height - caption_height, half_width,
                                   caption_height, 18, scale)
        self.code_panel = CodePanel(half_width, 0, self.window_width - half_width, self.window_height,
                                    scale)
        self.tooltip = Tooltip(self.window_width, self.window_height, scale)
        lessons = [PixelLesson(), LineLesson(), TriangleLesson(), TrihedronLesson(),
                   BallLesson(), PictureLesson(), PictureBallLesson(),
                   MeshLesson(), SeaLesson(), FirstDemoLesson(), HelpersLesson(),
                   OrbitCameraLesson(), SmoothMovementLesson(), SnowmanLesson(), FallingSnowLesson(),
                   TunnelLesson(), SaturnLesson(), PlasmaLesson()]
        self.snippet_runner = SnippetRunner(tutorial_directory / "snippets")
        version_saver = VersionSaver(tutorial_directory / "snippets")
        self.live_lessons = [LiveLesson(lesson, self.page_loader, self.snippet_runner, version_saver)
                             for lesson in lessons]
        self.lesson_index = 0
        self.page_index = 0
        self.running = True
        self.open_lesson(0)

    def open_window(self, windowed):
        flags = pygame.DOUBLEBUF | pygame.OPENGL
        if windowed:
            pygame.display.set_mode(self.designed_size, flags)
        else:
            pygame.display.set_mode((0, 0), flags | pygame.FULLSCREEN)

    @property
    def current_lesson(self):
        return self.live_lesson.lesson

    @property
    def live_lesson(self):
        return self.live_lessons[self.lesson_index]

    def open_lesson(self, index):
        self.live_lesson.close()
        self.lesson_index = index % len(self.live_lessons)
        self.live_lesson.open()
        self.show_page(0)
        self.show_title()

    def show_page(self, index):
        pages = self.live_lesson.pages
        self.page_index = index % len(pages)
        self.stop_typing()
        self.code_panel.show(self.current_lesson, len(self.live_lessons), pages, self.page_index,
                             self.live_lesson.source)

    def show_title(self):
        lesson = self.current_lesson
        title = f"Lesson {lesson.number}: {lesson.title}"
        if self.is_paused:
            title += "  [PAUSED]"
        self.title_bar.show(title)

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        self.show_title()

    def start_typing(self, mouse_position):
        self.code_panel.start_typing(mouse_position)
        pygame.key.set_repeat(self.key_repeat_delay, self.key_repeat_interval)

    def stop_typing(self):
        self.code_panel.stop_typing()
        self.is_selecting = False
        pygame.key.set_repeat()

    def handle_click(self, mouse_position):
        if self.code_panel.is_editable and self.code_panel.contains_code(*mouse_position):
            self.start_typing(mouse_position)
            self.is_selecting = True
        else:
            self.stop_typing()

    def edit(self, change, *arguments):
        if self.live_lesson.edit(change, *arguments):
            self.code_panel.show_code()
        self.code_panel.follow_cursor()
        self.is_tooltip_hidden = True

    def show_original_code(self):
        self.live_lesson.reset()
        if self.page_index > 0:
            self.show_page(0)
            return
        self.code_panel.show_code()
        self.code_panel.follow_cursor()

    def copy_selection(self):
        if self.live_lesson.source.has_selection:
            self.clipboard.copy(self.live_lesson.source.selected_text)

    def cut_selection(self):
        self.copy_selection()
        self.edit(self.live_lesson.source.delete_selection)

    def paste(self):
        text = self.clipboard.text()
        if text:
            self.edit(self.live_lesson.source.paste, text)

    def handle_command_key(self, key, modifiers):
        source = self.live_lesson.source
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.live_lesson.run_source()
        elif key == pygame.K_s:
            self.live_lesson.save_version()
        elif key == pygame.K_c:
            self.copy_selection()
        elif key == pygame.K_x:
            self.cut_selection()
        elif key == pygame.K_v:
            self.paste()
        elif key == pygame.K_a:
            source.select_all()
        elif key == pygame.K_y or (key == pygame.K_z and modifiers & pygame.KMOD_SHIFT):
            self.edit(source.redo)
        elif key == pygame.K_z:
            self.edit(source.undo)

    def is_command(self, modifiers):
        return modifiers & pygame.KMOD_CTRL and not modifiers & (pygame.KMOD_ALT | pygame.KMOD_MODE)

    def handle_typing_key(self, key, modifiers):
        source = self.live_lesson.source
        page_rows = self.code_panel.visible_row_count
        edits = {pygame.K_BACKSPACE: source.delete_before, pygame.K_DELETE: source.delete_after,
                 pygame.K_RETURN: source.split_line, pygame.K_KP_ENTER: source.split_line,
                 pygame.K_TAB: source.insert_indent}
        movements = {pygame.K_LEFT: (source.move_left,), pygame.K_RIGHT: (source.move_right,),
                     pygame.K_HOME: (source.move_to_line_start,), pygame.K_END: (source.move_to_line_end,),
                     pygame.K_UP: (source.move_lines, -1), pygame.K_DOWN: (source.move_lines, 1),
                     pygame.K_PAGEUP: (source.move_lines, -page_rows),
                     pygame.K_PAGEDOWN: (source.move_lines, page_rows)}
        if key == pygame.K_ESCAPE:
            self.stop_typing()
        elif key == self.original_code_key:
            self.show_original_code()
        elif key in movements:
            source.move(*movements[key], is_selecting=bool(modifiers & pygame.KMOD_SHIFT))
            self.code_panel.follow_cursor()
        elif self.is_command(modifiers):
            self.handle_command_key(key, modifiers)
        elif key in edits:
            self.edit(edits[key])

    def handle_key(self, key):
        if key in self.pause_keys:
            self.toggle_pause()
        elif key in self.next_lesson_keys:
            self.open_lesson(self.lesson_index + 1)
        elif key in self.previous_lesson_keys:
            self.open_lesson(self.lesson_index - 1)
        elif key == pygame.K_TAB:
            self.show_page(self.page_index + 1)
        elif key == pygame.K_r:
            self.live_lesson.restart()
        elif key == self.original_code_key:
            self.show_original_code()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if self.code_panel.is_typing:
                    self.handle_typing_key(event.key, event.mod)
                else:
                    self.handle_key(event.key)
            elif event.type == pygame.TEXTINPUT and self.code_panel.is_typing:
                self.edit(self.live_lesson.source.type_text, event.text)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                self.handle_click(event.pos)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == pygame.BUTTON_LEFT:
                self.is_selecting = False
            elif event.type == pygame.MOUSEWHEEL:
                self.handle_wheel(event.y)
            elif event.type == pygame.MOUSEMOTION:
                self.is_tooltip_hidden = False
                if self.is_selecting:
                    self.code_panel.select_to(event.pos)
                elif event.buttons[0] and self.controls_camera(event.pos):
                    self.live_lesson.perform("drag", *event.rel)

    def controls_camera(self, mouse_position):
        return self.current_lesson.camera is not None and self.scene_view.contains(mouse_position)

    def handle_wheel(self, steps):
        if self.controls_camera(pygame.mouse.get_pos()):
            self.live_lesson.perform("zoom", steps)
        else:
            self.code_panel.scroll_lines(-steps * self.wheel_lines)

    def scroll_direction(self):
        if self.code_panel.is_typing:
            return 0
        pressed = pygame.key.get_pressed()
        scrolls_down = any(pressed[key] for key in self.scroll_down_keys)
        scrolls_up = any(pressed[key] for key in self.scroll_up_keys)
        return int(scrolls_down) - int(scrolls_up)

    def update_tooltip(self, seconds):
        is_visible = pygame.mouse.get_focused() and not self.is_tooltip_hidden
        mouse_position = pygame.mouse.get_pos() if is_visible else None
        self.code_panel.hover(mouse_position)
        self.tooltip.show(self.code_panel.hovered_explanation, mouse_position)
        self.tooltip.update(seconds)

    def update(self, seconds):
        self.live_lesson.count_down(seconds)
        if not self.is_paused:
            self.live_lesson.update(seconds)
            self.scene_view.update(seconds, self.current_lesson.camera_tilt)
        self.code_panel.show_messages(self.live_lesson.status, self.live_lesson.problem)
        self.code_panel.update(seconds, self.scroll_direction())
        self.update_tooltip(seconds)
        self.caption_bar.show(self.current_lesson.caption())
        self.title_bar.update(seconds)
        self.caption_bar.update(seconds)

    def draw(self):
        glClearColor(*self.background_color)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.live_lesson.draw(self.scene_view)
        self.overlay.begin()
        self.title_bar.draw(self.overlay)
        self.caption_bar.draw(self.overlay)
        self.code_panel.draw(self.overlay)
        self.overlay.fill_rect(self.divider_color, self.code_panel.left - 1, 0, 2, self.window_height)
        self.tooltip.draw(self.overlay)

    def run(self):
        while self.running:
            seconds = min(self.clock.tick(60) / 1000.0, self.longest_frame)
            self.handle_events()
            self.update(seconds)
            self.draw()
            pygame.display.flip()
        pygame.quit()
