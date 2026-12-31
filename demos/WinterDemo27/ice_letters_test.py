import os
import sys
from OpenGL.GL import glPopMatrix, glPushMatrix, glTranslatef

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.winter_demo.ice_letters import IceLetter
from lib.winter_demo.caption_layout import StompedCaption


class IceLettersTest(ModelViewer):
    def __init__(self):
        super().__init__("Ice Letters Test", 1100, 700)
        self.ground_color = (0.86, 0.90, 0.95)
        self.ground_size = 14.0
        self.orbit_speed = 0.2
        self.orbit_radius = 9.0
        self.orbit_height = 6.5

    def build(self):
        self.caption = StompedCaption(0.0, 0.0)
        self.placed_letters = []
        for row_index, row in enumerate(self.caption.rows):
            center_z = self.caption.row_baseline(row_index) - self.caption.letter_height * 0.5
            for letter_index, character in enumerate(row):
                center_x = (self.caption.row_left(row_index) + letter_index
                            * (self.caption.letter_width + self.caption.letter_gap) + self.caption.letter_width * 0.5)
                letter = IceLetter(character, self.caption.font, self.caption.letter_width,
                                   self.caption.letter_height, seed=len(self.placed_letters) + 1)
                self.placed_letters.append((center_x, center_z, letter))

    def draw(self):
        for center_x, center_z, letter in self.placed_letters:
            glPushMatrix()
            glTranslatef(center_x, 0.0, center_z)
            letter.draw()
            glPopMatrix()


if __name__ == "__main__":
    IceLettersTest().run()
