import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Explanation:
    scope: str
    fragment: str
    title: str
    text: str

    @property
    def covers_whole_scope(self):
        return not self.fragment


@dataclass(frozen=True)
class ExplainedLines:
    first_line: int
    last_line: int
    explanation: Explanation

    @property
    def line_count(self):
        return self.last_line - self.first_line + 1

    @property
    def last_marked_line(self):
        return self.first_line if self.explanation.covers_whole_scope else self.last_line

    def contains(self, line_number):
        return self.first_line <= line_number <= self.last_line


class ExplainedCode:
    def __init__(self, source_text, explanations, skip_missing=False):
        self.source_lines = source_text.splitlines()
        self.module = ast.parse(source_text)
        self.text_lines = self.find_text_lines()
        self.missing = []
        self.regions = []
        for explanation in explanations:
            try:
                self.regions.append(self.locate(explanation))
            except LookupError as error:
                if not skip_missing:
                    raise
                self.missing.append(str(error))
        self.regions.sort(key=lambda region: region.line_count)

    def find_text_lines(self):
        text_lines = set()
        for node in ast.walk(self.module):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.end_lineno > node.lineno:
                text_lines.update(range(node.lineno, node.end_lineno + 1))
        return text_lines

    def region_at(self, line_number):
        return next((region for region in self.regions if region.contains(line_number)), None)

    def locate(self, explanation):
        scope_node = self.find_scope(explanation.scope)
        if explanation.covers_whole_scope:
            return ExplainedLines(scope_node.lineno, scope_node.end_lineno, explanation)
        matches = [lines for lines in self.statement_lines(scope_node)
                   if explanation.fragment in self.joined_source(*lines)]
        if len(matches) != 1:
            raise LookupError(f"'{explanation.fragment}' in '{explanation.scope}' "
                              f"matches {len(matches)} statements instead of one")
        return ExplainedLines(*matches[0], explanation)

    def find_scope(self, scope):
        node = self.module
        for name in filter(None, scope.split(".")):
            node = next((child for child in node.body if getattr(child, "name", None) == name), None)
            if node is None:
                raise LookupError(f"'{scope}' does not exist in the snippet")
        return node

    def statement_lines(self, scope_node):
        for node in ast.walk(scope_node):
            if node is scope_node or not isinstance(node, ast.stmt):
                continue
            body = getattr(node, "body", None)
            last_line = max(node.lineno, body[0].lineno - 1) if body else node.end_lineno
            yield node.lineno, last_line

    def joined_source(self, first_line, last_line):
        return " ".join(line.strip() for line in self.source_lines[first_line - 1:last_line])
