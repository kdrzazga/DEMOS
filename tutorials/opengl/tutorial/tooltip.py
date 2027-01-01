import pygame

from tutorial.overlay import Texture


class Tooltip:
    def __init__(self, window_width, window_height, scale):
        self.window_width = window_width
        self.window_height = window_height
        self.text_width = scale.pixels(440)
        self.padding = scale.pixels(14)
        self.title_gap = scale.pixels(8)
        self.corner_radius = scale.pixels(8)
        self.window_margin = scale.pixels(8)
        self.mouse_offset_x = scale.pixels(18)
        self.mouse_offset_y = scale.pixels(24)
        self.fade_duration = 0.15
        self.background_color = (38, 43, 62, 250)
        self.border_color = (255, 210, 90, 255)
        self.title_color = (255, 210, 90)
        self.text_color = (232, 234, 242)
        self.title_font = scale.font("consolas", 16, bold=True)
        self.text_font = scale.font("segoeui", 17)
        self.explanation = None
        self.texture = None
        self.mouse_position = (0, 0)
        self.age = 0.0

    def show(self, explanation, mouse_position):
        self.mouse_position = mouse_position
        if explanation is self.explanation:
            return
        self.explanation = explanation
        self.age = 0.0
        if self.texture is not None:
            self.texture.release()
            self.texture = None
        if explanation is not None:
            self.texture = Texture(self.render(explanation))

    def update(self, seconds):
        self.age += seconds

    def render(self, explanation):
        title = self.title_font.render(explanation.title, True, self.title_color,
                                       wraplength=self.text_width)
        text = self.text_font.render(explanation.text, True, self.text_color,
                                     wraplength=self.text_width)
        width = max(title.get_width(), text.get_width()) + 2 * self.padding
        text_top = self.padding + title.get_height() + self.title_gap
        height = text_top + text.get_height() + self.padding
        box = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(box, self.background_color, box.get_rect(), border_radius=self.corner_radius)
        pygame.draw.rect(box, self.border_color, box.get_rect(), width=1, border_radius=self.corner_radius)
        box.blit(title, (self.padding, self.padding))
        box.blit(text, (self.padding, text_top))
        return box

    def position(self):
        mouse_x, mouse_y = self.mouse_position
        rightmost_left = self.window_width - self.window_margin - self.texture.width
        left = min(mouse_x + self.mouse_offset_x, rightmost_left)
        top = mouse_y + self.mouse_offset_y
        if top + self.texture.height > self.window_height - self.window_margin:
            top = mouse_y - self.mouse_offset_y // 2 - self.texture.height
        return left, max(top, self.window_margin)

    def draw(self, overlay):
        if self.texture is None:
            return
        alpha = min(self.age / self.fade_duration, 1.0)
        overlay.draw_texture(self.texture, *self.position(), alpha)
