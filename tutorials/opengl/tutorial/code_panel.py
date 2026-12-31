import pygame

from tutorial.code_rows import CodeRows
from tutorial.overlay import Texture
from tutorial.syntax_highlighter import SyntaxHighlighter


class CodePanel:
    def __init__(self, left, top, width, height):
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.header_height = 78
        self.footer_height = 34
        self.padding = 14
        self.sheet_margin = 12
        self.scroll_speed = 480.0
        self.background_color = (0.07, 0.08, 0.11, 1.0)
        self.bar_color = (0.12, 0.13, 0.19, 1.0)
        self.scrollbar_track_color = (1.0, 1.0, 1.0, 0.06)
        self.scrollbar_thumb_color = (1.0, 1.0, 1.0, 0.32)
        self.scrollbar_width = 6
        self.sheet_color = (23, 26, 36, 255)
        self.sheet_border_color = (52, 58, 80, 255)
        self.line_number_color = (85, 92, 115)
        self.subtitle_color = (140, 150, 175)
        self.title_color = (240, 240, 250)
        self.hint_color = (160, 168, 190)
        self.active_dot_color = (255, 210, 90)
        self.inactive_dot_color = (70, 76, 100)
        self.marker_color = (255, 210, 90, 255)
        self.marker_left = 5
        self.marker_width = 3
        self.hover_color = (1.0, 0.82, 0.35, 0.13)
        self.code_font = pygame.font.SysFont("consolas", 15)
        self.title_font = pygame.font.SysFont("consolas", 21, bold=True)
        self.small_font = pygame.font.SysFont("consolas", 14)
        self.highlighter = SyntaxHighlighter(self.code_font)
        self.scroll_offset = 0.0
        self.explained_code = None
        self.code_rows = None
        self.hovered_region = None
        self.header_texture = None
        self.code_texture = None
        self.footer_texture = Texture(self.render_footer())

    @property
    def code_top(self):
        return self.top + self.header_height

    @property
    def code_height(self):
        return self.height - self.header_height - self.footer_height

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

    def show(self, lesson, lesson_count, pages, page_index):
        page = pages[page_index]
        self.explained_code = page.explained_code
        self.code_rows = CodeRows(page.source_text, self.longest_row())
        self.hovered_region = None
        for texture in (self.header_texture, self.code_texture):
            if texture is not None:
                texture.release()
        self.header_texture = Texture(self.render_header(lesson, lesson_count, pages, page_index))
        self.code_texture = Texture(self.render_code())
        self.scroll_offset = 0.0
        self.scroll_lines(self.code_rows.first_rows[page.opening_line])

    @property
    def gutter_width(self):
        return self.padding + self.code_font.size("000  ")[0]

    @property
    def sheet_width(self):
        return self.width - 2 * self.sheet_margin

    def longest_row(self):
        return (self.sheet_width - self.gutter_width - self.padding) // self.code_font.size("0")[0]

    def scroll_by(self, pixels):
        self.scroll_offset = min(max(self.scroll_offset + pixels, 0.0), self.max_scroll())

    def scroll_lines(self, lines):
        self.scroll_by(lines * self.highlighter.line_height)

    def update(self, seconds, scroll_direction):
        self.scroll_by(scroll_direction * self.scroll_speed * seconds)

    def hover(self, mouse_position):
        line_number = None if mouse_position is None else self.line_number_at(*mouse_position)
        self.hovered_region = None if line_number is None else self.explained_code.region_at(line_number)

    def line_number_at(self, mouse_x, mouse_y):
        sheet_left = self.left + self.sheet_margin
        is_over_sheet = sheet_left <= mouse_x < sheet_left + self.code_texture.width
        is_over_code = self.code_top <= mouse_y < self.code_top + self.code_height
        if not (is_over_sheet and is_over_code):
            return None
        row_index = (mouse_y - self.sheet_top - self.padding) // self.highlighter.line_height
        return self.code_rows.line_number_at(row_index)

    def render_header(self, lesson, lesson_count, pages, page_index):
        header = pygame.Surface((self.width, self.header_height), pygame.SRCALPHA)
        subtitle = f"LESSON {lesson.number} OF {lesson_count}  ·  {pages[page_index].label}"
        header.blit(self.small_font.render(subtitle, True, self.subtitle_color),
                    (self.padding, self.padding))
        header.blit(self.title_font.render(lesson.title, True, self.title_color),
                    (self.padding, self.padding + 24))
        if len(pages) > 1:
            page_hint = self.small_font.render(f"Tab: code {page_index + 1}/{len(pages)}", True,
                                               self.active_dot_color)
            header.blit(page_hint, (self.width - self.padding - page_hint.get_width(), self.padding + 28))
        dot_spacing = 13
        dot_radius = 4
        for dot_index in range(lesson_count):
            is_active = dot_index + 1 == lesson.number
            dot_color = self.active_dot_color if is_active else self.inactive_dot_color
            dot_x = self.width - self.padding - dot_radius - (lesson_count - 1 - dot_index) * dot_spacing
            pygame.draw.circle(header, dot_color, (dot_x, self.padding + 8), dot_radius)
        return header

    def render_code(self):
        rows = self.code_rows.rows
        line_height = self.highlighter.line_height
        sheet_height = len(rows) * line_height + 2 * self.padding
        sheet = pygame.Surface((self.sheet_width, sheet_height), pygame.SRCALPHA)
        pygame.draw.rect(sheet, self.sheet_color, sheet.get_rect(), border_radius=10)
        pygame.draw.rect(sheet, self.sheet_border_color, sheet.get_rect(), width=1, border_radius=10)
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

    def render_footer(self):
        hint = "Hover: explain  Space: next  Left: back  Wheel: scroll  R: replay  P: pause"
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
        if self.hovered_region is None:
            return
        line_height = self.highlighter.line_height
        first_row, row_count = self.code_rows.row_span(self.hovered_region.first_line,
                                                       self.hovered_region.last_line)
        region_top = self.sheet_top + self.padding + first_row * line_height
        overlay.fill_rect(self.hover_color, self.left + self.sheet_margin, region_top,
                          self.code_texture.width, row_count * line_height)

    def draw(self, overlay):
        overlay.fill_rect(self.background_color, self.left, self.top, self.width, self.height)
        overlay.fill_rect(self.bar_color, self.left, self.top, self.width, self.header_height)
        if self.header_texture is not None:
            overlay.draw_texture(self.header_texture, self.left, self.top)
        if self.code_texture is not None:
            overlay.clip(self.left, self.code_top, self.width, self.code_height)
            overlay.draw_texture(self.code_texture, self.left + self.sheet_margin, self.sheet_top)
            self.draw_hovered_lines(overlay)
            overlay.unclip()
        self.draw_scrollbar(overlay)
        footer_top = self.top + self.height - self.footer_height
        overlay.fill_rect(self.bar_color, self.left, footer_top, self.width, self.footer_height)
        hint_top = footer_top + (self.footer_height - self.footer_texture.height) // 2
        overlay.draw_texture(self.footer_texture, self.left + self.padding, hint_top)
