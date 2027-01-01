import textwrap

import pygame

from tutorial.overlay import Texture


class MessageBar:
    def __init__(self, width, scale):
        self.width = width
        self.padding = scale.pixels(10)
        self.most_problem_lines = 5
        self.background_color = (30, 33, 47, 255)
        self.status_color = (255, 210, 90)
        self.problem_color = (255, 130, 120)
        self.font = scale.font("consolas", 14)
        self.line_height = self.font.get_linesize()
        self.longest_line = (width - 2 * self.padding) // self.font.size("0")[0]
        self.shown_texts = ("", "")
        self.texture = None

    @property
    def height(self):
        return 0 if self.texture is None else self.texture.height

    def show(self, status, problem_text):
        if (status, problem_text) == self.shown_texts:
            return
        self.shown_texts = (status, problem_text)
        if self.texture is not None:
            self.texture.release()
            self.texture = None
        if status or problem_text:
            self.texture = Texture(self.render(status, problem_text))

    def render(self, status, problem_text):
        problem_lines = textwrap.wrap(problem_text, self.longest_line)[:self.most_problem_lines]
        colored_lines = [(status, self.status_color)]
        colored_lines += [(line, self.problem_color) for line in problem_lines]
        bar = pygame.Surface((self.width, len(colored_lines) * self.line_height + 2 * self.padding),
                             pygame.SRCALPHA)
        bar.fill(self.background_color)
        for line_index, (line, color) in enumerate(colored_lines):
            bar.blit(self.font.render(line, True, color),
                     (self.padding, self.padding + line_index * self.line_height))
        return bar

    def draw(self, overlay, left, bottom):
        if self.texture is not None:
            overlay.draw_texture(self.texture, left, bottom - self.texture.height)
