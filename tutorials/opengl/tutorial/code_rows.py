from dataclasses import dataclass


@dataclass(frozen=True)
class CodeRow:
    line_number: int
    text: str
    is_continuation: bool
    first_column: int
    indent: int


class CodeRows:
    def __init__(self, source_text, longest_row):
        self.longest_row = longest_row
        self.continuation_indent = 4
        self.rows = []
        self.first_rows = {}
        self.last_rows = {}
        for line_number, line in enumerate(source_text.expandtabs(4).split("\n"), start=1):
            self.first_rows[line_number] = len(self.rows)
            self.rows.extend(self.wrap(line_number, line))
            self.last_rows[line_number] = len(self.rows) - 1

    def wrap(self, line_number, line):
        continuation_indent = min(len(line) - len(line.lstrip()) + self.continuation_indent,
                                  self.longest_row // 2)
        first_column = 0
        indent = 0
        while len(line) - first_column > self.longest_row - indent:
            row_end = first_column + self.longest_row - indent
            earliest_split = first_column + (continuation_indent if first_column == 0 else 0) + 1
            split_at = line.rfind(" ", earliest_split, row_end + 1)
            if split_at == -1:
                split_at = row_end
            yield CodeRow(line_number, " " * indent + line[first_column:split_at],
                          first_column > 0, first_column, indent)
            rest = line[split_at:]
            first_column = split_at + len(rest) - len(rest.lstrip())
            indent = continuation_indent
        yield CodeRow(line_number, " " * indent + line[first_column:], first_column > 0,
                      first_column, indent)

    def line_number_at(self, row_index):
        return self.rows[row_index].line_number if 0 <= row_index < len(self.rows) else None

    def row_span(self, first_line, last_line):
        first_row = self.first_rows[first_line]
        return first_row, self.last_rows[last_line] - first_row + 1

    def cell_of(self, line_number, column):
        row_index = next(index for index in range(self.last_rows[line_number],
                                                  self.first_rows[line_number] - 1, -1)
                         if self.rows[index].first_column <= column)
        row = self.rows[row_index]
        return row_index, row.indent + column - row.first_column

    def source_position_at(self, row_index, cell_column):
        row = self.rows[min(max(row_index, 0), len(self.rows) - 1)]
        cell_column = min(max(cell_column, row.indent), len(row.text))
        return row.line_number, row.first_column + cell_column - row.indent
