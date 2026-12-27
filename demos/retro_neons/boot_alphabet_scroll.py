import math
import os

import pygame

from demos.retro_neons.stage_sprite import StageSprite


class OutlinedLetter(StageSprite):

    def __init__(self, image, white_outline_image):
        super().__init__(image)
        self.white_outline = StageSprite(white_outline_image)

    def set_scale(self, scale):
        super().set_scale(scale)
        self.white_outline.set_scale(scale)

    def place(self, left, bottom):
        super().place(left, bottom)
        self.white_outline.place(left, bottom)

    def draw(self, surface):
        super().draw(surface)
        self.white_outline.draw(surface)


class BootAlphabetScroll:

    def __init__(self, text, initial_frame, stage_width, stage_height):
        self.initial_frame = initial_frame
        self.stage_width = stage_width
        self.stage_height = stage_height
        self.start_x = 0.91 * stage_width
        self.end_x = 21.0
        self.speed = -10
        self.letter_scale = 0.8
        self.waiting_bottom = -93.0
        self.arc_height = 0.69 * stage_height + 40
        self.arc_phase = 0.2
        self.slide_off_x = 0.31 * stage_width
        self.alphabet_directory = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                               "..", "..", "lib", "resources", "alphabet")
        self.outline_color = (0, 255, 240)
        self.outline_color_tolerance = (2, 2, 2, 255)
        self.outline_blink_frames = 60
        self.letter_images = {}
        self.white_outline_images = {}
        self.appeared_letter_count = 0
        self.letters = [self._create_letter(character) for character in text.lower()]
        self.frames_before_first_letter = -7 * self.speed
        self.frames_between_letters = 0.1 * self.letters[0].width

    def _create_letter(self, character):
        letter = OutlinedLetter(self._letter_image(character), self._white_outline_image(character))
        letter.set_scale(self.letter_scale)
        letter.place(self.start_x - 1, self.waiting_bottom)
        return letter

    def _letter_image(self, character):
        if character not in self.letter_images:
            file_name = "space.png" if character == " " else f"{character}.png"
            path = os.path.join(self.alphabet_directory, file_name)
            self.letter_images[character] = pygame.image.load(path).convert_alpha()
        return self.letter_images[character]

    def _white_outline_image(self, character):
        if character not in self.white_outline_images:
            image = self._letter_image(character)
            cyan_pixels = pygame.mask.from_threshold(image, self.outline_color, self.outline_color_tolerance)
            outline = cyan_pixels.overlap_mask(pygame.mask.from_surface(image), (0, 0))
            self.white_outline_images[character] = outline.to_surface(setcolor=(255, 255, 255, 255),
                                                                      unsetcolor=(255, 255, 255, 0))
        return self.white_outline_images[character]

    def update(self, frame):
        self._blink_outlines(frame)
        scroll_frame = frame - self.initial_frame
        for index, letter in enumerate(self.letters):
            if scroll_frame <= self.frames_before_first_letter + index * self.frames_between_letters:
                break
            self.appeared_letter_count = max(self.appeared_letter_count, index + 1)
            if self.end_x < letter.left < self.start_x:
                self._move(letter)

    def _blink_outlines(self, frame):
        whiteness = 0.5 - 0.5 * math.cos(2 * math.pi * frame / self.outline_blink_frames)
        for letter in self.letters:
            letter.white_outline.opacity = whiteness

    def _move(self, letter):
        left = letter.left + self.speed
        bottom = self.arc_height * math.sin(math.pi * left / self.start_x + self.arc_phase)
        if left < self.slide_off_x:
            bottom -= self.slide_off_x - left
            left += 1
        letter.place(left, bottom)

    def draw(self, surface):
        for letter in self.letters:
            letter.draw(surface)
