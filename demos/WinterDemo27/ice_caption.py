import math
import random

import numpy
from OpenGL.GL import *
from OpenGL.GLU import *

from lib.people.snowball import SnowSplash
from demos.WinterDemo27.ice_letters import IceLetter


class PlacedIceLetter:
    def __init__(self, letter, center_x, center_z, ground_height, sink, sample_spacing):
        self.letter = letter
        self.center_x = center_x
        self.center_z = center_z
        self.stroke_points = self._stroke_samples(sample_spacing)
        offsets = numpy.array([(1.0, x, z) for x, z in self.stroke_points])
        terrain = numpy.array([ground_height(center_x + x, center_z + z) for x, z in self.stroke_points])
        (self.base_height, self.slope_x, self.slope_z), *_ = numpy.linalg.lstsq(offsets, terrain, rcond=None)
        plane = offsets @ numpy.array((self.base_height, self.slope_x, self.slope_z))
        self.base_height -= float(numpy.max(plane - terrain)) + sink
        self.landed = False

    def _stroke_samples(self, spacing):
        samples = []
        for bar in self.letter.shell_bars:
            for start_index, end_index in bar.segment_indices():
                start, end = bar.points[start_index], bar.points[end_index]
                pieces = max(1, math.ceil(math.dist(start, end) / spacing))
                samples += [(start[0] + (end[0] - start[0]) * piece / pieces,
                             start[1] + (end[1] - start[1]) * piece / pieces) for piece in range(pieces + 1)]
        return samples

    def ground_point(self, local_x, local_z):
        return (self.center_x + local_x, self.base_height + self.slope_x * local_x + self.slope_z * local_z,
                self.center_z + local_z)

    def draw(self, lift):
        glPushMatrix()
        glTranslatef(self.center_x, self.base_height + lift, self.center_z)
        glRotatef(math.degrees(math.atan(self.slope_x)), 0.0, 0.0, 1.0)
        glRotatef(-math.degrees(math.atan(self.slope_z)), 1.0, 0.0, 0.0)
        self.letter.draw()
        glPopMatrix()


class IceCaption:
    def __init__(self, caption, ground_height, seed=0):
        self.drop_interval = 0.35
        self.fall_duration = 0.55
        self.drop_height = 4.0
        self.bounce_height = 0.07
        self.bounce_duration = 0.22
        self.sink = 0.04
        self.sample_spacing = 0.1
        self.splashes_per_letter = 6
        self.random_generator = random.Random(seed)
        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)
        self.splashes = []
        self.placed_letters = []
        for row_index, row in enumerate(caption.rows):
            center_z = caption.row_baseline(row_index) - caption.letter_height * 0.5
            for letter_index, character in enumerate(row):
                center_x = (caption.row_left(row_index) + letter_index * (caption.letter_width + caption.letter_gap)
                            + caption.letter_width * 0.5)
                letter = IceLetter(character, caption.font, caption.letter_width, caption.letter_height,
                                   seed=seed + len(self.placed_letters) + 1)
                self.placed_letters.append(PlacedIceLetter(letter, center_x, center_z, ground_height,
                                                           self.sink, self.sample_spacing))
        self.since_start = None

    def duration(self):
        return (len(self.placed_letters) - 1) * self.drop_interval + self.fall_duration + self.bounce_duration

    def _lift(self, falling_for):
        if falling_for < self.fall_duration:
            progress = falling_for / self.fall_duration
            return self.drop_height * (1.0 - progress * progress)
        bouncing_for = falling_for - self.fall_duration
        if bouncing_for < self.bounce_duration:
            return self.bounce_height * math.sin(math.pi * bouncing_for / self.bounce_duration)
        return 0.0

    def _splash_under(self, placed):
        for _ in range(self.splashes_per_letter):
            local_x, local_z = self.random_generator.choice(placed.stroke_points)
            self.splashes.append(SnowSplash(placed.ground_point(local_x, local_z), self.random_generator,
                                            self.quadric))

    def update(self, since_start, dt):
        self.since_start = since_start
        for index, placed in enumerate(self.placed_letters):
            if not placed.landed and since_start - index * self.drop_interval >= self.fall_duration:
                placed.landed = True
                self._splash_under(placed)
        for splash in self.splashes:
            splash.update(dt)
        self.splashes = [splash for splash in self.splashes if not splash.finished()]

    def draw(self):
        if self.since_start is None or self.since_start < 0.0:
            return
        for splash in self.splashes:
            splash.draw()
        for index, placed in enumerate(self.placed_letters):
            falling_for = self.since_start - index * self.drop_interval
            if falling_for >= 0.0:
                placed.draw(self._lift(falling_for))
