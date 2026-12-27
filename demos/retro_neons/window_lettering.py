import math

from OpenGL.GL import (
    GL_BLEND,
    GL_COLOR_BUFFER_BIT,
    GL_CURRENT_BIT,
    GL_ENABLE_BIT,
    GL_LIGHTING,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    glBegin,
    glBlendFunc,
    glColor4f,
    glDeleteLists,
    glDisable,
    glEnable,
    glEnd,
    glPopAttrib,
    glPushAttrib,
    glVertex3f,
)


class LetterPlacement:

    def __init__(self, facade, first_column, rows):
        self.facade = facade
        self.first_column = first_column
        self.rows = rows


class WindowLettering:

    def __init__(self, balcony_facade, next_door_facade):
        self.facades = (balcony_facade, next_door_facade)
        self.bottom_row = 8
        self.letter_height = 5
        self.dark_margin_rows = 1
        self.windows_per_second = 3.0
        self.next_door_caption_columns = 10
        self.lights_off_seconds = 1.0
        self.lights_off_stages = 3
        self.darkness_before_letters_seconds = 0.7
        self.light_up_seconds = 0.25
        self.blink_count = 2
        self.blink_dark_seconds = 0.35
        self.blink_lit_seconds = 0.35
        self.glass_offset = 0.06
        self.lit_color = (1.0, 0.93, 0.62)
        self.placements = (
            LetterPlacement(balcony_facade, 0, ("*.*",
                                                "*.*",
                                                "**.",
                                                "*.*",
                                                "*.*")),
            LetterPlacement(balcony_facade, 4, (".**..",
                                                "*..*.",
                                                ".**..",
                                                "*..*.",
                                                ".**.*")),
            LetterPlacement(next_door_facade, 1, (".***.",
                                                  "*...*",
                                                  "*****",
                                                  "*...*",
                                                  "*...*")),
            LetterPlacement(next_door_facade, 7, ("...",
                                                  ".*.",
                                                  "***",
                                                  ".*.",
                                                  "...")),
        )
        self.window_corners = [self._lifted_corners(pane) for placement in self.placements
                               for pane in self._alternating_from_top_and_bottom(self._panes_of(placement))]
        self.switched_on = False
        self.elapsed = 0.0
        self.switching_off_seconds = 0.0
        self.switched_off_count = 0
        self.lights_to_switch_off = self._scattered_over_stages(self._lit_windows_behind_caption())

    @property
    def lowest_dark_row(self):
        return self.bottom_row - self.dark_margin_rows

    @property
    def dark_row_count(self):
        return self.letter_height + 2 * self.dark_margin_rows

    @property
    def finished(self):
        return self.elapsed >= self.blinking_start_seconds + self.blink_count * self.blink_seconds

    @property
    def blinking_start_seconds(self):
        return len(self.window_corners) / self.windows_per_second + self.light_up_seconds

    @property
    def blink_seconds(self):
        return self.blink_dark_seconds + self.blink_lit_seconds

    @property
    def blinked_off(self):
        seconds_blinking = self.elapsed - self.blinking_start_seconds
        return (0.0 <= seconds_blinking < self.blink_count * self.blink_seconds
                and seconds_blinking % self.blink_seconds < self.blink_dark_seconds)

    def dark_band(self, facade):
        row_height = facade.plane.second_edge.length() / facade.rows
        return self.lowest_dark_row * row_height, (self.lowest_dark_row + self.dark_row_count) * row_height

    def switch_on(self):
        self.switched_on = True

    def update(self, seconds):
        if not self.switched_on:
            return
        if self.switching_off_seconds < self.switching_off_duration:
            self._switch_off_lights(seconds)
        else:
            self.elapsed += seconds

    @property
    def switching_off_duration(self):
        return self.lights_off_seconds + self.darkness_before_letters_seconds

    def _scattered_over_stages(self, lights):
        return [light for stage in range(self.lights_off_stages) for light in lights[stage::self.lights_off_stages]]

    def _switch_off_lights(self, seconds):
        self.switching_off_seconds += seconds
        stage_seconds = self.lights_off_seconds / self.lights_off_stages
        stage = min(int(self.switching_off_seconds / stage_seconds) + 1, self.lights_off_stages)
        due_count = math.ceil(len(self.lights_to_switch_off) * stage / self.lights_off_stages)
        changed_facades = []
        for facade, pane in self.lights_to_switch_off[self.switched_off_count:due_count]:
            self._switch_off(facade, pane)
            if facade not in changed_facades:
                changed_facades.append(facade)
        self.switched_off_count = due_count
        for facade in changed_facades:
            self._redraw_glass(facade)

    @staticmethod
    def _switch_off(facade, pane):
        facade.lit_panes.remove(pane)
        facade.dark_panes.append(pane)
        pane.apply_custom_shade(*facade.style.pane_tint, facade.style.pane_opacity)

    @staticmethod
    def _redraw_glass(facade):
        if facade.shape_list is None:
            return
        glDeleteLists(facade.shape_list, 1)
        glDeleteLists(facade.glass_list, 1)
        facade.shape_list = None
        facade.glass_list = None
        facade.prepare()

    def _panes_of(self, placement):
        facade = placement.facade
        panes = []
        for rows_below_top, row_pattern in enumerate(placement.rows):
            row = self.bottom_row + self.letter_height - 1 - rows_below_top
            for column_in_letter, mark in enumerate(row_pattern):
                if mark == "*":
                    mirrored_column = facade.columns - 1 - placement.first_column - column_in_letter
                    panes.append(facade.panes[row * facade.columns + mirrored_column])
        return panes

    @staticmethod
    def _alternating_from_top_and_bottom(panes):
        remaining = list(panes)
        ordered = []
        while remaining:
            ordered.append(remaining.pop(0 if len(ordered) % 2 == 0 else -1))
        return ordered

    def _lifted_corners(self, pane):
        return [corner + pane.normal * self.glass_offset for corner in pane.corners()]

    def _lit_windows_behind_caption(self):
        balcony_facade, next_door_facade = self.facades
        caption_columns = ((balcony_facade, balcony_facade.columns),
                           (next_door_facade, self.next_door_caption_columns))
        return [(facade, facade.panes[row * facade.columns + facade.columns - 1 - column])
                for row in reversed(range(self.lowest_dark_row, self.lowest_dark_row + self.dark_row_count))
                for facade, column_count in caption_columns
                for column in range(column_count)
                if facade.panes[row * facade.columns + facade.columns - 1 - column] in facade.lit_panes]

    def _brightness(self, window_index):
        seconds_lit = self.elapsed - window_index / self.windows_per_second
        return min(max(seconds_lit / self.light_up_seconds, 0.0), 1.0)

    def draw(self):
        if self.elapsed == 0.0 or self.blinked_off:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBegin(GL_QUADS)
        for window_index, corners in enumerate(self.window_corners):
            brightness = self._brightness(window_index)
            if brightness == 0.0:
                break
            glColor4f(*self.lit_color, brightness)
            for corner in corners:
                glVertex3f(*corner)
        glEnd()
        glPopAttrib()
