from dataclasses import dataclass
from traceback import walk_tb

from OpenGL.error import GLError


@dataclass
class SnippetProblem:
    message: str
    line_number: int | None

    @property
    def text(self):
        if self.line_number is None:
            return self.message
        return f"Line {self.line_number}: {self.message}"


def describe_problem(error, snippet_path):
    if isinstance(error, SyntaxError):
        return SnippetProblem(f"{type(error).__name__}: {error.msg}", error.lineno)
    snippet_lines = [line_number for frame, line_number in walk_tb(error.__traceback__)
                     if frame.f_code.co_filename == str(snippet_path)]
    return SnippetProblem(message_of(error), snippet_lines[-1] if snippet_lines else None)


def message_of(error):
    if isinstance(error, GLError):
        description = error.description
        if isinstance(description, bytes):
            description = description.decode(errors="replace")
        command = getattr(error.baseOperation, "__name__", "OpenGL")
        return f"{command}: {description or error.err}"
    return f"{type(error).__name__}: {error}"
