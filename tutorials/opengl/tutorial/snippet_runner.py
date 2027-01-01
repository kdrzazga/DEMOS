import sys
from dataclasses import dataclass
from types import ModuleType

from tutorial.drawing_guard import DrawingGuard
from tutorial.time_limit import TimeLimit


@dataclass
class SnippetVersion:
    lesson: object
    names: dict
    source_text: str


class SnippetRunner:
    def __init__(self, snippets_directory):
        self.snippets_directory = snippets_directory
        self.replay_step = 1 / 30
        self.longest_replay = 20.0
        self.time_limit = TimeLimit(8.0)
        self.drawing_guard = DrawingGuard()

    def path_of(self, lesson):
        return self.snippets_directory / lesson.snippet_name

    def animation_names(self, lesson):
        return vars(sys.modules[type(lesson).__module__])

    def original_version(self, lesson, source_text):
        snippet_module_name = self.path_of(lesson).stem
        names = {name: value for name, value in self.animation_names(lesson).items()
                 if getattr(value, "__module__", None) == snippet_module_name}
        return SnippetVersion(lesson, names, source_text)

    def activate(self, version):
        self.animation_names(version.lesson).update(version.names)

    def guarded(self, action, *arguments):
        with self.time_limit, self.drawing_guard:
            return action(*arguments)

    def build(self, original, running_lesson, source_text):
        return self.guarded(self.build_unguarded, original, running_lesson, source_text)

    def build_unguarded(self, original, running_lesson, source_text):
        names = self.run_source(original, source_text)
        self.animation_names(original.lesson).update(names)
        lesson = type(original.lesson)()
        lesson.restart()
        self.replay(lesson, running_lesson)
        return SnippetVersion(lesson, names, source_text)

    def run_source(self, original, source_text):
        snippet_path = self.path_of(original.lesson)
        module = ModuleType(snippet_path.stem)
        module.__file__ = str(snippet_path)
        exec(compile(source_text, str(snippet_path), "exec", dont_inherit=True), vars(module))
        for name in original.names:
            if not hasattr(module, name):
                raise LookupError(f"this lesson needs '{name}', but it is not in your code")
        return {name: getattr(module, name) for name in original.names}

    def replay(self, lesson, running_lesson):
        replayed_seconds = min(running_lesson.elapsed, self.longest_replay)
        for _step in range(int(replayed_seconds / self.replay_step)):
            lesson.update(self.replay_step)
        if lesson.camera is not None and running_lesson.camera is not None:
            camera = running_lesson.camera
            lesson.camera.set_view(camera.yaw_degrees, camera.pitch_degrees, camera.distance)
