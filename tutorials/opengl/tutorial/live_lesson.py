import math

from tutorial.editable_source import EditableSource
from tutorial.line_change import LineChange
from tutorial.snippet_problem import describe_problem


class LiveLesson:
    def __init__(self, lesson, page_loader, runner, version_saver):
        self.page_loader = page_loader
        self.runner = runner
        self.version_saver = version_saver
        self.run_delay = 3.0
        self.source = EditableSource(page_loader.snippet_text(lesson))
        self.original = runner.original_version(lesson, self.source.text)
        self.versions = [self.original]
        self.pages = []
        self.seconds_to_run = None
        self.problem = None
        self.notice_duration = 5.0
        self.notice = ""
        self.notice_seconds_left = 0.0
        self.saved_text = self.source.text

    @property
    def lesson(self):
        return self.versions[-1].lesson

    @property
    def is_edited_version(self):
        return self.versions[-1] is not self.original

    @property
    def status(self):
        if self.notice_seconds_left > 0.0:
            return self.notice
        if self.seconds_to_run is not None:
            return f"Your code runs in {math.ceil(self.seconds_to_run)} s"
        if self.problem is not None:
            return "Your code has a problem - the last working version is shown"
        if self.is_edited_version:
            return "Your version is running"
        return ""

    def open(self):
        if not self.pages:
            self.pages = self.page_loader.pages_of(self.lesson)
        self.runner.activate(self.versions[-1])
        self.restart()

    def close(self):
        self.runner.activate(self.original)

    def perform(self, action_name, *arguments):
        action = getattr(self.lesson, action_name)
        self.perform_guarded(action, *arguments)

    def perform_guarded(self, action, *arguments):
        if not self.is_edited_version:
            action(*arguments)
            return
        try:
            self.runner.guarded(action, *arguments)
        except (Exception, SystemExit) as error:
            self.leave_broken_version(error)

    def restart(self):
        self.perform("restart")

    def update(self, seconds):
        self.perform("update", seconds)

    def draw(self, scene_view):
        self.perform_guarded(scene_view.draw, self.lesson)

    def leave_broken_version(self, error):
        broken_version = self.versions.pop()
        self.runner.activate(self.versions[-1])
        if self.problem is None:
            self.problem = self.describe(error)
            if broken_version.source_text != self.source.text:
                self.problem.line_number = None

    def describe(self, error):
        return describe_problem(error, self.runner.path_of(self.original.lesson))

    def edit(self, change, *arguments):
        lines_before = list(self.source.lines)
        change(*arguments)
        if self.source.lines == lines_before:
            return False
        self.show_source(LineChange.between(lines_before, self.source.lines))
        self.seconds_to_run = self.run_delay
        return True

    def show_source(self, line_change):
        page = self.pages[0]
        page.source_text = self.source.text
        page.explained_code = page.explained_code.after_edit(self.source.text, line_change)
        if self.problem is not None and self.problem.line_number is not None:
            self.problem.line_number = line_change.shifted(self.problem.line_number)

    def show_notice(self, notice):
        self.notice = notice
        self.notice_seconds_left = self.notice_duration

    def save_version(self):
        if self.source.is_original:
            self.show_notice("Nothing to save: this is the original code")
            return
        if self.source.text == self.saved_text:
            self.show_notice("This version is already saved")
            return
        try:
            file_name = self.version_saver.save(self.original.lesson.snippet_name, self.source.text)
        except OSError as error:
            self.show_notice(f"Could not save: {error.strerror}")
            return
        self.saved_text = self.source.text
        self.show_notice(f"Saved as snippets/{file_name}")

    def count_down(self, seconds):
        self.notice_seconds_left -= seconds
        if self.seconds_to_run is None:
            return
        self.seconds_to_run -= seconds
        if self.seconds_to_run <= 0.0:
            self.run_source()

    def run_source(self):
        self.seconds_to_run = None
        self.problem = None
        if self.source.is_original:
            self.return_to_original()
            return
        try:
            version = self.runner.build(self.original, self.lesson, self.source.text)
        except (Exception, SystemExit) as error:
            self.problem = self.describe(error)
            self.runner.activate(self.versions[-1])
            return
        last_edited_version = self.versions[1:][-1:]
        self.versions = [self.original, *last_edited_version, version]

    def return_to_original(self):
        if self.is_edited_version:
            self.versions = [self.original]
            self.runner.activate(self.original)
            self.original.lesson.restart()

    def reset(self):
        self.edit(self.source.reset)
        self.run_source()
