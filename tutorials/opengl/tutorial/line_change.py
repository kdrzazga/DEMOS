from dataclasses import dataclass


@dataclass(frozen=True)
class LineChange:
    last_old_line: int
    last_new_line: int

    @classmethod
    def between(cls, old_lines, new_lines):
        shortest = min(len(old_lines), len(new_lines))
        same_at_start = 0
        while same_at_start < shortest and old_lines[same_at_start] == new_lines[same_at_start]:
            same_at_start += 1
        same_at_end = 0
        while (same_at_end < shortest - same_at_start
               and old_lines[-1 - same_at_end] == new_lines[-1 - same_at_end]):
            same_at_end += 1
        return cls(len(old_lines) - same_at_end, len(new_lines) - same_at_end)

    def shifted(self, line_number):
        if line_number > self.last_old_line:
            return line_number + self.last_new_line - self.last_old_line
        return max(min(line_number, self.last_new_line), 1)
