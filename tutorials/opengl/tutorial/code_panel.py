import pygame

from tutorial.code_rows import CodeRows
from tutorial.message_bar import MessageBar
from tutorial.overlay import Texture, TiledTexture
from tutorial.syntax_highlighter import SyntaxHighlighter


class CodePanel:
    def __init__(self, left, top, width, height, scale):
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.header_height = scale.pixels(78)
        self.footer_height = scale.pixels(34)
        self.padding = scale.pixels(14)
        self.sheet_margin = scale.pixels(12)
        self.corner_radius = scale.pixels(10)
        self.title_drop = scale.pixels(24)
        self.page_hint_drop = scale.pixels(28)
        self.dot_drop = scale.pixels(8)
        self.dot_spacing = scale.pixels(13)
        self.dot_radius = scale.pixels(4)
        self.scroll_speed = 480.0 * scale.factor
        self.background_color = (0.07, 0.08, 0.11, 1.0)
        self.bar_color = (0.12, 0.13, 0.19, 1.0)
        self.scrollbar_track_color = (1.0, 1.0, 1.0, 0.06)
        self.scrollbar_thumb_color = (1.0, 1.0, 1.0, 0.32)
        self.scrollbar_width = scale.pixels(6)
        self.sheet_color = (23, 26, 36, 255)
        self.sheet_border_color = (52, 58, 80, 255)
        self.line_number_color = (85, 92, 115)
        self.subtitle_color = (140, 150, 175)
        self.title_color = (240, 240, 250)
        self.hint_color = (160, 168, 190)
        self.active_dot_color = (255, 210, 90)
        self.inactive_dot_color = (70, 76, 100)
        self.marker_color = (255, 210, 90, 255)
        self.marker_left = scale.pixels(5)
        self.marker_width = scale.pixels(3)
        self.hover_color = (1.0, 0.82, 0.35, 0.13)
        self.problem_line_color = (1.0, 0.30, 0.25, 0.22)
        self.cursor_color = (1.0, 0.95, 0.75, 1.0)
        self.cursor_width = scale.pixels(2)
        self.selection_color = (0.35, 0.55, 1.0, 0.32)
        self.cursor_blink_duration = 1.0
        self.cursor_age = 0.0
        self.code_font = scale.font("consolas", 15)
        self.title_font = scale.font("consolas", 21, bold=True)
        self.small_font = scale.font("consolas", 14)
        self.highlighter = SyntaxHighlighter(self.code_font)
        self.scroll_offset = 0.0
        self.page = None
        self.source = None
        self.is_typing = False
        self.problem_line = None
        self.message_bar = MessageBar(width, scale)
        self.code_rows = None
        self.hovered_region = None
        self.header_texture = None
        self.code_texture = None
        self.browsing_footer = Texture(self.render_footer(
            "Click code: edit  Space: next  Left: back  R: replay  P: pause  Alt+F4: close"))
        self.typing_footer = Texture(self.render_footer(
            "Esc: stop  Ctrl+Enter: run  Ctrl+S: save  Ctrl+Z/Y: undo/redo  F8: original"))

    @property
    def code_top(self):
        return self.top + self.header_height

    @property
    def code_height(self):
        return self.height - self.header_height - self.footer_height - self.message_bar.height

    @property
    def content_height(self):
        if self.code_texture is None:
            return 0
        return self.code_texture.height + 2 * self.sheet_margin

    @property
    def sheet_top(self):
        return self.code_top + self.sheet_margin - round(self.scroll_offset)

    @property
    def hovered_explanation(self):
        return None if self.hovered_region is None else self.hovered_region.explanation

    def max_scroll(self):
        return max(0, self.content_height - self.code_height)

    @property
    def explained_code(self):
        return self.page.explained_code

    @property
    def is_editable(self):
        return not self.page.is_library

    def show(self, lesson, lesson_count, pages, page_index, source):
        self.page = pages[page_index]
        self.source = source
        self.stop_typing()
        if self.header_texture is not None:
            self.header_texture.release()
        self.header_texture = Texture(self.render_header(lesson, lesson_count, pages, page_index))
        self.show_code()
        self.scroll_offset = 0.0
        self.scroll_lines(self.code_rows.first_rows[self.page.opening_line])

    def show_code(self):
        self.code_rows = CodeRows(self.page.source_text, self.longest_row())
        self.hovered_region = None
        if self.code_texture is not None:
            self.code_texture.release()
        self.code_texture = TiledTexture(self.render_code())

    def show_messages(self, status, problem):
        self.message_bar.show(status, "" if problem is None else problem.text)
        self.problem_line = None if problem is None else problem.line_number

    def start_typing(self, mouse_position):
        self.is_typing = True
        self.source.start_selection(*self.source_position_at(*mouse_position))
        self.cursor_age = 0.0

    def select_to(self, mouse_position):
        self.source.place_cursor(*self.source_position_at(*mouse_position))
        self.follow_cursor()

    def stop_typing(self):
        self.is_typing = False

    def source_position_at(self, mouse_x, mouse_y):
        text_left = self.left + self.sheet_margin + self.gutter_width
        row_index = (mouse_y - self.sheet_top - self.padding) // self.highlighter.line_height
        return self.code_rows.source_position_at(row_index, round((mouse_x - text_left) / self.cell_width))

    def follow_cursor(self):
        self.cursor_age = 0.0
        row_index, _cell_column = self.cursor_cell()
        row_top = self.sheet_margin + self.padding + row_index * self.highlighter.line_height
        row_bottom = row_top + self.highlighter.line_height
        margin = self.sheet_margin + self.padding
        if row_top - margin < self.scroll_offset:
            self.scroll_by(row_top - margin - self.scroll_offset)
        elif row_bottom + margin > self.scroll_offset + self.code_height:
            self.scroll_by(row_bottom + margin - self.code_height - self.scroll_offset)

    def cursor_cell(self):
        return self.code_rows.cell_of(self.source.cursor_line, self.source.cursor_column)

    @property
    def cell_width(self):
        return self.code_font.size("0")[0]

    @property
    def visible_row_count(self):
        return self.code_height // self.highlighter.line_height

    @property
    def gutter_width(self):
        return self.padding + self.code_font.size("000  ")[0]

    @property
    def sheet_width(self):
        return self.width - 2 * self.sheet_margin

    def longest_row(self):
        return (self.sheet_width - self.gutter_width - self.padding) // self.cell_width

    def scroll_by(self, pixels):
        self.scroll_offset = min(max(self.scroll_offset + pixels, 0.0), self.max_scroll())

    def scroll_lines(self, lines):
        self.scroll_by(lines * self.highlighter.line_height)

    def update(self, seconds, scroll_direction):
        self.cursor_age += seconds
        self.scroll_by(scroll_direction * self.scroll_speed * seconds)

    def hover(self, mouse_position):
        line_number = None if mouse_position is None else self.line_number_at(*mouse_position)
        self.hovered_region = None if line_number is None else self.explained_code.region_at(line_number)

    def contains_code(self, mouse_x, mouse_y):
        sheet_left = self.left + self.sheet_margin
        is_over_sheet = sheet_left <= mouse_x < sheet_left + self.code_texture.width
        is_over_code = self.code_top <= mouse_y < self.code_top + self.code_height
        return is_over_sheet and is_over_code

    def line_number_at(self, mouse_x, mouse_y):
        if not self.contains_code(mouse_x, mouse_y):
            return None
        row_index = (mouse_y - self.sheet_top - self.padding) // self.highlighter.line_height
        return self.code_rows.line_number_at(row_index)

    def render_header(self, lesson, lesson_count, pages, page_index):
        header = pygame.Surface((self.width, self.header_height), pygame.SRCALPHA)
        subtitle = f"LESSON {lesson.number} OF {lesson_count}  ·  {pages[page_index].label}"
        header.blit(self.small_font.render(subtitle, True, self.subtitle_color),
                    (self.padding, self.padding))
        header.blit(self.title_font.render(lesson.title, True, self.title_color),
                    (self.padding, self.padding + self.title_drop))
        if len(pages) > 1:
            page_hint = self.small_font.render(f"Tab: code {page_index + 1}/{len(pages)}", True,
                                               self.active_dot_color)
            header.blit(page_hint, (self.width - self.padding - page_hint.get_width(),
                                    self.padding + self.page_hint_drop))
        for dot_index in range(lesson_count):
            is_active = dot_index + 1 == lesson.number
            dot_color = self.active_dot_color if is_active else self.inactive_dot_color
            dots_after = lesson_count - 1 - dot_index
            dot_x = self.width - self.padding - self.dot_radius - dots_after * self.dot_spacing
            pygame.draw.circle(header, dot_color, (dot_x, self.padding + self.dot_drop), self.dot_radius)
        return header

    def render_code(self):
        rows = self.code_rows.rows
        line_height = self.highlighter.line_height
        sheet_height = len(rows) * line_height + 2 * self.padding
        sheet = pygame.Surface((self.sheet_width, sheet_height), pygame.SRCALPHA)
        pygame.draw.rect(sheet, self.sheet_color, sheet.get_rect(), border_radius=self.corner_radius)
        pygame.draw.rect(sheet, self.sheet_border_color, sheet.get_rect(), width=1,
                         border_radius=self.corner_radius)
        for row_index, row in enumerate(rows):
            row_top = self.padding + row_index * line_height
            if not row.is_continuation:
                line_number = self.code_font.render(f"{row.line_number:>3}", True, self.line_number_color)
                sheet.blit(line_number, (self.padding, row_top))
            is_text = row.line_number in self.explained_code.text_lines
            render = self.highlighter.render_text if is_text else self.highlighter.render_line
            sheet.blit(render(row.text), (self.gutter_width, row_top))
        self.render_markers(sheet)
        return sheet

    def render_markers(self, sheet):
        line_height = self.highlighter.line_height
        for region in self.explained_code.regions:
            first_row, row_count = self.code_rows.row_span(region.first_line, region.last_marked_line)
            marker_top = self.padding + first_row * line_height + 1
            marker_height = row_count * line_height - 2
            pygame.draw.rect(sheet, self.marker_color,
                             (self.marker_left, marker_top, self.marker_width, marker_height),
                             border_radius=1)

    def render_footer(self, hint):
        return self.small_font.render(hint, True, self.hint_color)

    def draw_scrollbar(self, overlay):
        if self.max_scroll() <= 0:
            return
        track_left = self.left + self.width - self.scrollbar_width - 2
        overlay.fill_rect(self.scrollbar_track_color, track_left, self.code_top,
                          self.scrollbar_width, self.code_height)
        thumb_height = self.code_height * self.code_height / self.content_height
        thumb_travel = self.code_height - thumb_height
        thumb_top = self.code_top + thumb_travel * self.scroll_offset / self.max_scroll()
        overlay.fill_rect(self.scrollbar_thumb_color, track_left, thumb_top,
                          self.scrollbar_width, thumb_height)

    def draw_hovered_lines(self, overlay):
        if self.hovered_region is not None:
            self.draw_line_band(overlay, self.hover_color, self.hovered_region.first_line,
                                self.hovered_region.last_line)

    def draw_problem_line(self, overlay):
        if self.is_editable and self.problem_line in self.code_rows.first_rows:
            self.draw_line_band(overlay, self.problem_line_color, self.problem_line, self.problem_line)

    def draw_line_band(self, overlay, color, first_line, last_line):
        line_height = self.highlighter.line_height
        first_row, row_count = self.code_rows.row_span(first_line, last_line)
        band_top = self.sheet_top + self.padding + first_row * line_height
        overlay.fill_rect(color, self.left + self.sheet_margin, band_top,
                          self.code_texture.width, row_count * line_height)

    def draw_selection(self, overlay):
        if not self.is_typing or not self.source.has_selection:
            return
        first, last = self.source.selection
        first_row, first_cell = self.code_rows.cell_of(*first)
        last_row, last_cell = self.code_rows.cell_of(*last)
        line_height = self.highlighter.line_height
        text_left = self.left + self.sheet_margin + self.gutter_width
        for row_index in range(first_row, last_row + 1):
            row = self.code_rows.rows[row_index]
            start_cell = first_cell if row_index == first_row else row.indent
            end_cell = last_cell if row_index == last_row else max(len(row.text), start_cell) + 1
            overlay.fill_rect(self.selection_color, text_left + start_cell * self.cell_width,
                              self.sheet_top + self.padding + row_index * line_height,
                              (end_cell - start_cell) * self.cell_width, line_height)

    def draw_cursor(self, overlay):
        is_blinked_off = self.cursor_age % self.cursor_blink_duration > self.cursor_blink_duration / 2
        if not self.is_typing or is_blinked_off:
            return
        row_index, cell_column = self.cursor_cell()
        line_height = self.highlighter.line_height
        cursor_left = self.left + self.sheet_margin + self.gutter_width + cell_column * self.cell_width
        overlay.fill_rect(self.cursor_color, cursor_left,
                          self.sheet_top + self.padding + row_index * line_height,
                          self.cursor_width, line_height)

    def draw(self, overlay):
        overlay.fill_rect(self.background_color, self.left, self.top, self.width, self.height)
        overlay.fill_rect(self.bar_color, self.left, self.top, self.width, self.header_height)
        if self.header_texture is not None:
            overlay.draw_texture(self.header_texture, self.left, self.top)
        if self.code_texture is not None:
            overlay.clip(self.left, self.code_top, self.width, self.code_height)
            self.code_texture.draw(overlay, self.left + self.sheet_margin, self.sheet_top)
            self.draw_problem_line(overlay)
            self.draw_hovered_lines(overlay)
            self.draw_selection(overlay)
            self.draw_cursor(overlay)
            overlay.unclip()
        self.draw_scrollbar(overlay)
        footer_top = self.top + self.height - self.footer_height
        overlay.fill_rect(self.bar_color, self.left, footer_top, self.width, self.footer_height)
        self.message_bar.draw(overlay, self.left, footer_top)
        footer_texture = self.typing_footer if self.is_typing else self.browsing_footer
        hint_top = footer_top + (self.footer_height - footer_texture.height) // 2
        overlay.draw_texture(footer_texture, self.left + self.padding, hint_top)
