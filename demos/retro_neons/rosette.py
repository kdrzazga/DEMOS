import pygame


class Rosette:

    def __init__(self, start_frame, color, stage_width, stage_height):
        self.start_frame = start_frame
        self.color = color
        self.stage_width = stage_width
        self.stage_height = stage_height
        self.duration_frames = 250
        self.growth = 1.0
        self.reach = 0.0
        self.curtain_width = 0.0
        self.visible = False

    def update(self, frame):
        elapsed_frames = frame - self.start_frame
        self.visible = 0 < elapsed_frames <= self.duration_frames
        if not self.visible:
            return
        self.reach = self.growth * elapsed_frames
        self.growth += 0.1
        if self.growth * elapsed_frames > 1.5 * self.stage_width:
            self.growth += 1
            self.curtain_width = 2 * elapsed_frames + 3 * self.growth
        for stage_widths, growth_boost in ((3, 1), (4.5, 1), (5, 10)):
            if self.growth * elapsed_frames > stage_widths * self.stage_width:
                self.growth += growth_boost

    def draw(self, surface):
        if not self.visible:
            return
        center_x, center_y = self.stage_width / 2, self.stage_height / 2
        self._triangle(surface, (center_x, center_y), (0, 0), (self.reach, 0))
        self._triangle(surface, (center_x, center_y), (0, self.stage_height), (self.reach, self.stage_height))
        self._triangle(surface, (center_x + 1, center_y + 1), (0, self.reach), (1, 0))
        if self.curtain_width > 0:
            surface.fill(self.color, (0, 0, round(self.curtain_width), self.stage_height))

    def _triangle(self, surface, *corners):
        pygame.draw.polygon(surface, self.color, [(x, self.stage_height - y) for x, y in corners])
