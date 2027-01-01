import ast
import copy
from dataclasses import dataclass, replace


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
        self.explanations = explanations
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

    def after_edit(self, source_text, line_change):
        try:
            return ExplainedCode(source_text, self.explanations, skip_missing=True)
        except (SyntaxError, ValueError):
            return self.shifted(line_change)

    def shifted(self, line_change):
        shifted_code = copy.copy(self)
        shifted_code.text_lines = {line_change.shifted(line_number) for line_number in self.text_lines}
        shifted_code.regions = [
            replace(region, first_line=line_change.shifted(region.first_line),
                    last_line=line_change.shifted(region.last_line))
            for region in self.regions]
        return shifted_code

    def find_text_lines(self):
        text_lines = set()
        for node in ast.walk(self.module):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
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
            node = next((child for child in node.body if self.name_of(child) == name), None)
            if node is None:
                raise LookupError(f"'{scope}' does not exist in the snippet")
        return node

    def name_of(self, node):
        if isinstance(node, ast.Assign):
            return getattr(node.targets[0], "id", None)
        return getattr(node, "name", None)

    def shader_statement_lines(self, scope_node):
        first_line = None
        for line_number in range(scope_node.lineno, scope_node.end_lineno + 1):
            line = self.source_lines[line_number - 1].rstrip()
            if not line:
                continue
            first_line = first_line or line_number
            if "#version" in line or line.endswith((";", "{", "}", '"""')):
                yield first_line, line_number
                first_line = None

    def statement_lines(self, scope_node):
        if isinstance(scope_node, ast.Assign):
            yield from self.shader_statement_lines(scope_node)
            return
        for node in ast.walk(scope_node):
            if node is scope_node or not isinstance(node, ast.stmt):
                continue
            body = getattr(node, "body", None)
            last_line = max(node.lineno, body[0].lineno - 1) if body else node.end_lineno
            yield node.lineno, last_line

    def joined_source(self, first_line, last_line):
        return " ".join(line.strip() for line in self.source_lines[first_line - 1:last_line])
