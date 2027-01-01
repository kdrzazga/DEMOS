from tutorial.edit_history import EditHistory


class EditableSource:
    def __init__(self, source_text):
        self.original_text = source_text.expandtabs(4)
        self.indent_width = 4
        self.lines = self.original_text.split("\n")
        self.cursor_line = 1
        self.cursor_column = 0
        self.anchor = None
        self.history = EditHistory()

    @property
    def text(self):
        return "\n".join(self.lines)

    @property
    def is_original(self):
        return self.text == self.original_text

    @property
    def current_line(self):
        return self.lines[self.cursor_line - 1]

    @property
    def cursor(self):
        return self.cursor_line, self.cursor_column

    @property
    def has_selection(self):
        return self.anchor is not None and self.anchor != self.cursor

    @property
    def selection(self):
        return min(self.anchor, self.cursor), max(self.anchor, self.cursor)

    @property
    def selected_text(self):
        if not self.has_selection:
            return ""
        (first_line, first_column), (last_line, last_column) = self.selection
        selected_lines = self.lines[first_line - 1:last_line]
        selected_lines[-1] = selected_lines[-1][:last_column]
        selected_lines[0] = selected_lines[0][first_column:]
        return "\n".join(selected_lines)

    def place_cursor(self, line_number, column):
        self.cursor_line = min(max(line_number, 1), len(self.lines))
        self.cursor_column = min(max(column, 0), len(self.current_line))

    def start_selection(self, line_number, column):
        self.history.close_group()
        self.place_cursor(line_number, column)
        self.anchor = self.cursor

    def select_all(self):
        self.start_selection(1, 0)
        self.place_cursor(len(self.lines), len(self.lines[-1]))

    def state(self):
        return tuple(self.lines), self.cursor, self.anchor

    def restore(self, state):
        lines, cursor, self.anchor = state
        self.lines = list(lines)
        self.cursor_line, self.cursor_column = cursor

    def undo(self):
        self.restore(self.history.undo(self.state()))

    def redo(self):
        self.restore(self.history.redo(self.state()))

    def change(self, action, *arguments, group=None):
        previous_state = self.state()
        if self.has_selection:
            self.history.close_group()
        action(*arguments)
        self.anchor = None
        if tuple(self.lines) != previous_state[0]:
            self.history.remember(previous_state, group)

    def reset(self):
        self.change(self.replace_everything, self.original_text)

    def type_text(self, text):
        self.change(self.replace_selection, text, group="typing")
        if text.isspace():
            self.history.close_group()

    def paste(self, text):
        clean_text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\0", "")
        self.change(self.replace_selection, clean_text.expandtabs(self.indent_width))

    def delete_selection(self):
        self.change(self.replace_selection, "")

    def insert_indent(self):
        column = self.selection[0][1] if self.has_selection else self.cursor_column
        self.change(self.replace_selection, " " * (self.indent_width - column % self.indent_width))

    def split_line(self):
        self.change(self.split_line_at_cursor)

    def delete_before(self):
        if self.has_selection:
            self.delete_selection()
        else:
            self.change(self.delete_before_cursor, group="deleting before")

    def delete_after(self):
        if self.has_selection:
            self.delete_selection()
        else:
            self.change(self.delete_after_cursor, group="deleting after")

    def replace_everything(self, text):
        self.lines = text.split("\n")
        self.place_cursor(*self.cursor)

    def replace_selection(self, text):
        first, last = self.selection if self.has_selection else (self.cursor, self.cursor)
        before = self.lines[first[0] - 1][:first[1]]
        after = self.lines[last[0] - 1][last[1]:]
        new_lines = (before + text).split("\n")
        self.cursor_line = first[0] + len(new_lines) - 1
        self.cursor_column = len(new_lines[-1])
        new_lines[-1] += after
        self.lines[first[0] - 1:last[0]] = new_lines

    def split_line_at_cursor(self):
        self.replace_selection("")
        before = self.current_line[:self.cursor_column]
        after = self.current_line[self.cursor_column:]
        indent = len(before) - len(before.lstrip())
        if before.rstrip().endswith(":"):
            indent += self.indent_width
        if before.strip():
            after = after.lstrip()
        self.lines[self.cursor_line - 1:self.cursor_line] = [before, " " * indent + after]
        self.cursor_line += 1
        self.cursor_column = indent

    def delete_before_cursor(self):
        line = self.current_line
        before = line[:self.cursor_column]
        if before:
            is_indent = not before.strip()
            deleted = (len(before) - 1) % self.indent_width + 1 if is_indent else 1
            self.lines[self.cursor_line - 1] = before[:-deleted] + line[self.cursor_column:]
            self.cursor_column -= deleted
        elif self.cursor_line > 1:
            self.move_left()
            self.join_next_line()

    def delete_after_cursor(self):
        line = self.current_line
        if self.cursor_column < len(line):
            self.lines[self.cursor_line - 1] = line[:self.cursor_column] + line[self.cursor_column + 1:]
        elif self.cursor_line < len(self.lines):
            self.join_next_line()

    def join_next_line(self):
        self.lines[self.cursor_line - 1] += self.lines.pop(self.cursor_line)

    def move(self, movement, *arguments, is_selecting=False):
        self.history.close_group()
        if is_selecting:
            self.anchor = self.anchor or self.cursor
            movement(*arguments)
            return
        if self.has_selection and movement in (self.move_left, self.move_right):
            self.place_cursor(*self.selection[0 if movement == self.move_left else 1])
        else:
            movement(*arguments)
        self.anchor = None

    def move_left(self):
        if self.cursor_column > 0:
            self.cursor_column -= 1
        elif self.cursor_line > 1:
            self.place_cursor(self.cursor_line - 1, len(self.lines[self.cursor_line - 2]))

    def move_right(self):
        if self.cursor_column < len(self.current_line):
            self.cursor_column += 1
        elif self.cursor_line < len(self.lines):
            self.place_cursor(self.cursor_line + 1, 0)

    def move_lines(self, line_count):
        self.place_cursor(self.cursor_line + line_count, self.cursor_column)

    def move_to_line_start(self):
        text_start = len(self.current_line) - len(self.current_line.lstrip())
        self.cursor_column = 0 if self.cursor_column == text_start else text_start

    def move_to_line_end(self):
        self.cursor_column = len(self.current_line)
