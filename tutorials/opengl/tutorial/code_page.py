from dataclasses import dataclass
from pathlib import Path

from tutorial.explained_code import ExplainedCode


@dataclass
class CodePage:
    label: str
    source_text: str
    explained_code: ExplainedCode
    is_library: bool

    @property
    def opening_line(self):
        if not self.is_library or not self.explained_code.regions:
            return 1
        return min(region.first_line for region in self.explained_code.regions)


class CodePageLoader:
    def __init__(self, tutorial_directory, demos_directory, explanations):
        self.tutorial_directory = Path(tutorial_directory)
        self.demos_directory = Path(demos_directory)
        self.explanations = explanations

    def snippet_text(self, lesson):
        return (self.tutorial_directory / "snippets" / lesson.snippet_name).read_text(encoding="utf-8")

    def pages_of(self, lesson):
        snippet = self.load(self.tutorial_directory, f"snippets/{lesson.snippet_name}",
                            self.explanations[lesson.snippet_name], False)
        library_pages = [self.load(self.demos_directory, label, self.explanations[label], True)
                         for label in lesson.library_files]
        return [snippet] + library_pages

    def load(self, directory, label, explanations, is_library):
        source_text = (directory / label).read_text(encoding="utf-8")
        explained_code = ExplainedCode(source_text, explanations, skip_missing=is_library)
        for problem in explained_code.missing:
            print(f"Tooltip skipped in {label}: {problem}")
        return CodePage(label, source_text, explained_code, is_library)
