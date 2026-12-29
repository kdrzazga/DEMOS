import os

import pygame

from demos.retro_neons.boot_alphabet_scroll import BootAlphabetScroll
from demos.retro_neons.neon_shimmer import NeonShimmer
from demos.retro_neons.rosette import Rosette
from demos.retro_neons.stage_sprite import StageSprite


class Scene1Kick:

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.frame = 0
        self.background_color = (0, 0, 0)
        self.tuff_guy_frame = 200
        self.kick_sound_frame = 370
        self.kick_frame = 420
        self.kick_fade_frame = 530
        self.big_boot_frame = 3050
        self.big_boot_faster_frame = 3060
        self.squash_frame = 3120
        self.end_frame = 3550
        self.faded_kick_opacity = 0.2
        self.kick_fade_step = 0.005
        self.big_boot_landing_bottom = 85
        self.squash_factor = 0.985
        self.scroll_text = ("Welcome to this ass kicking demo     "
                            "In the beginning I would like to send greetings to Pan Areczek "
                            "of Komoda and Amiga PLUS            "
                            "Respect for publishing a great magazine and releasing games "
                            "    Hope to see you soon   ")
        self.resources_directory = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "kickass")
        self.looking_at_sound = self._load_sound("WhatAreYouLookingAt.mp3")
        self.kick_sound = self._load_sound("fok.mp3")
        self.tuff_guy = self._load_centered_sprite("wb.png", 0.1 * height)
        self.kick = self._load_centered_sprite("kick.png", 0.1 * height)
        self.boot = self._load_centered_sprite("boot.png", 0.1 * height)
        self.boot.left = self.kick.left
        self.big_boot = self._load_centered_sprite("leftboot.png", 1.2 * height)
        self.big_boot.set_scale(1.3)
        self.boot_shimmer = NeonShimmer(self.big_boot, self.squash_frame)
        self.scroll = BootAlphabetScroll(self.scroll_text, 480, width, height)
        self.rosette = Rosette(3300, self.background_color, width, height)

    def _load_sound(self, file_name):
        return pygame.mixer.Sound(os.path.join(self.resources_directory, "audio", file_name))

    def _load_centered_sprite(self, file_name, bottom):
        sprite = StageSprite.from_file(os.path.join(self.resources_directory, file_name))
        sprite.place((self.width - sprite.width) / 2, bottom)
        return sprite

    @property
    def finished(self):
        return self.frame >= self.end_frame

    def skip_to_end(self):
        self.frame = self.end_frame

    def update(self):
        self.frame += 1
        if self.frame == self.tuff_guy_frame:
            self.looking_at_sound.play()
        if self.frame == self.kick_sound_frame:
            self.kick_sound.play()
        self.scroll.update(self.frame)
        if self.frame > self.kick_fade_frame and self.kick.opacity > self.faded_kick_opacity:
            self.kick.opacity -= self.kick_fade_step
        if self.frame > self.big_boot_frame and self.big_boot.bottom > self.big_boot_landing_bottom:
            self._stomp()
        self.boot_shimmer.update(self.frame)
        self.rosette.update(self.frame)

    def _stomp(self):
        self.big_boot.bottom -= 4
        if self.frame > self.big_boot_faster_frame:
            self.big_boot.bottom -= 2
        if self.frame > self.squash_frame:
            self.big_boot.bottom -= 5
            self.kick.scale_up *= self.squash_factor
            self.kick.bottom -= 3
            self.boot.bottom -= 6.6

    def draw(self, surface):
        surface.fill(self.background_color)
        if self.tuff_guy_frame < self.frame < self.kick_frame:
            self.tuff_guy.draw(surface)
        if self.frame > self.kick_frame:
            self.kick.draw(surface)
            self.scroll.draw(surface)
            self.boot.draw(surface)
            self.big_boot.draw(surface)
            self.boot_shimmer.draw(surface)
        self.rosette.draw(surface)
