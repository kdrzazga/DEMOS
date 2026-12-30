import os

import numpy
import pygame


class HerringboneCloth:
    def __init__(self):
        self.path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures", "herringbone.png")
        self.tile_width = 0.14
        self.tile_height = 0.094

    def pixels(self, coat_color):
        image = pygame.image.load(self.path)
        fabric = pygame.surfarray.array3d(image).transpose(1, 0, 2).astype(numpy.float32)
        tinted = fabric / fabric.mean(axis=(0, 1)) * numpy.array(coat_color) * 255.0
        return tinted.clip(0, 255).astype(numpy.uint8)

    def coordinates(self, part_name, corners):
        triangles = corners.reshape(-1, 3, 3)
        facing = numpy.abs(numpy.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]))
        widest_axis = numpy.repeat(facing.argmax(axis=1), 3)
        across = numpy.where(widest_axis == 0, corners[:, 2], corners[:, 0])
        along = numpy.where(widest_axis == 1, corners[:, 2], corners[:, 1])
        return numpy.column_stack((across / self.tile_width, along / self.tile_height))


class NordicCloth:
    def __init__(self, pattern_color):
        self.pattern_color = pattern_color
        self.stitch_size = 8
        self.lowest_row_height = -0.09
        self.chart_height = 0.14
        self.repeats_around = {"torso": 10, "upper_arm": 3, "forearm": 3}
        snowflake = (".....#.....", ".#..###..#.", "..#..#..#..", "...#.#.#...", ".#..###..#.", "###########",
                     ".#..###..#.", "...#.#.#...", "..#..#..#..", ".#..###..#.", ".....#.....")
        zigzag = ("....#...", "...###..", "..##.##.", ".##...##", "##.....#", "#.......")
        blank, line, dots = "." * 16, "#" * 16, "#..." * 4
        self.chart = ((blank,) + tuple(".." + row + "..." for row in snowflake) + (blank, blank)
                      + (line, blank) + tuple(row * 2 for row in zigzag) + (blank, dots, blank, line, blank, blank))

    def pixels(self, coat_color):
        stitches = numpy.array([[mark == "#" for mark in row] for row in self.chart], dtype=numpy.float32)
        marks = stitches.repeat(self.stitch_size, axis=0).repeat(self.stitch_size, axis=1)[:, :, None]
        colors = numpy.array(coat_color) * (1.0 - marks) + numpy.array(self.pattern_color) * marks
        rows, columns = numpy.indices(marks.shape[:2])
        from_middle = numpy.abs(columns % self.stitch_size - (self.stitch_size - 1) / 2.0)
        slanted_rows = (rows - from_middle) % self.stitch_size
        relief = numpy.where((slanted_rows < 1.5) | (from_middle > self.stitch_size / 2.0 - 1.0), 0.80, 1.0)
        return (colors * relief[:, :, None] * 255.0).clip(0, 255).astype(numpy.uint8)

    def coordinates(self, part_name, corners):
        turns = numpy.arctan2(corners[:, 0], corners[:, 2]) / (2.0 * numpy.pi)
        triangles = turns.reshape(-1, 3)
        crossing = triangles.max(axis=1) - triangles.min(axis=1) > 0.5
        triangles[crossing] = numpy.where(triangles[crossing] < 0.0, triangles[crossing] + 1.0, triangles[crossing])
        return numpy.column_stack((triangles.reshape(-1) * self.repeats_around[part_name],
                                   (corners[:, 1] - self.lowest_row_height) / self.chart_height))
