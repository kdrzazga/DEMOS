from dataclasses import dataclass


@dataclass(frozen=True)
class CodeRow:
    line_number: int
    text: str
    is_continuation: bool


class CodeRows:
    def __init__(self, source_text, longest_row):
        self.longest_row = longest_row
        self.continuation_indent = 4
        self.rows = []
        self.first_rows = {}
        self.last_rows = {}
        for line_number, line in enumerate(source_text.expandtabs(4).splitlines(), start=1):
            self.first_rows[line_number] = len(self.rows)
            for part_index, part in enumerate(self.wrap(line.rstrip())):
                self.rows.append(CodeRow(line_number, part, part_index > 0))
            self.last_rows[line_number] = len(self.rows) - 1

    def wrap(self, line):
        indent = len(line) - len(line.lstrip()) + self.continuation_indent
        parts = []
        while len(line) > self.longest_row:
            split_at = line.rfind(" ", indent + 1, self.longest_row + 1)
            if split_at == -1:
                split_at = self.longest_row
            parts.append(line[:split_at])
            line = " " * indent + line[split_at:].lstrip()
        parts.append(line)
        return parts

    def line_number_at(self, row_index):
        return self.rows[row_index].line_number if 0 <= row_index < len(self.rows) else None

    def row_span(self, first_line, last_line):
        first_row = self.first_rows[first_line]
        return first_row, self.last_rows[last_line] - first_row + 1
