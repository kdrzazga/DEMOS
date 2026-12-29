import colorsys
import math

import numpy
import pygame
from OpenGL.GL import *

from demos.retro_neons.butterfly_model import Mesh
from lib.urban.neon.textures import GlTexture
from lib.vector3 import Vector3


def eased(progress):
    progress = min(max(progress, 0.0), 1.0)
    return progress * progress * (3.0 - 2.0 * progress)


class BalloonSprite:

    def __init__(self):
        self.data = ((0, 127, 0), (1, 255, 192), (3, 255, 224), (3, 231, 224), (7, 217, 240), (7, 223, 240),
                     (7, 217, 240), (3, 231, 224), (3, 255, 224), (3, 255, 224), (2, 255, 160), (1, 127, 64),
                     (1, 62, 64), (0, 156, 128), (0, 156, 128), (0, 73, 0), (0, 73, 0), (0, 62, 0), (0, 62, 0),
                     (0, 62, 0), (0, 28, 0))
        self.column_count = 24
        self.row_count = len(self.data)
        self.middle_column = 12
        self.envelope_row_count = 10
        self.first_basket_row = 17

    def is_set(self, row, column):
        return bool(self.data[row][column // 8] >> (7 - column % 8) & 1)

    def set_columns(self, row):
        return [column for column in range(self.column_count) if self.is_set(row, column)]

    def core_reach(self, row):
        offsets = {column - self.middle_column for column in self.set_columns(row)}
        if row < self.envelope_row_count:
            return max(offsets)
        reach = 0
        while reach + 1 in offsets:
            reach += 1
        return reach

    def rope_offsets(self, row):
        reach = self.core_reach(row)
        return [column - self.middle_column for column in self.set_columns(row)
                if abs(column - self.middle_column) > reach]

    def is_letter(self, row, offset):
        return (row < self.envelope_row_count and abs(offset) < self.core_reach(row)
                and not self.is_set(row, self.middle_column + offset))


class ManualPage:

    def __init__(self, sprite):
        self.sprite = sprite
        self.first_column_x = 45.0
        self.column_width = 11.85
        self.row_lines = (72, 86, 99, 114, 128, 142, 156, 171, 187, 200, 215, 229, 243, 257, 271, 286, 300, 315, 329,
                          344, 359, 373)
        self.line_thickness = 2
        self.paper_color = (255, 255, 255, 255)
        self.line_color = (45, 45, 45, 255)

    @property
    def row_height(self):
        return (self.row_lines[-1] - self.row_lines[0]) / self.sprite.row_count

    @property
    def balloon_middle(self):
        return (self.first_column_x + (self.sprite.middle_column + 0.5) * self.column_width,
                (self.row_lines[0] + self.row_lines[-1]) / 2.0)

    def without_balloon(self, page):
        emptied = page.copy()
        cells = [self._cell(row, column) for row in range(self.sprite.row_count)
                 for column in self.sprite.set_columns(row)]
        for cell in cells:
            emptied.fill(self.paper_color, cell)
        for cell in cells:
            pygame.draw.rect(emptied, self.line_color, cell, self.line_thickness)
        return emptied

    def _cell(self, row, column):
        left = round(self.first_column_x + column * self.column_width)
        right = round(self.first_column_x + (column + 1) * self.column_width)
        top, bottom = self.row_lines[row], self.row_lines[row + 1]
        return pygame.Rect(left, top, right - left + 1, bottom - top + 1)


class BalloonModel:

    def __init__(self, sprite):
        self.sprite = sprite
        self.ambient = 0.55
        self.light_direction = numpy.array((0.35, 0.45, 0.82))
        self.roundness = 0.7
        self.letter_brightness = 1.0
        self.face_directions = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        self.colored_list = None
        self.letter_list = None

    def prepare(self):
        colored, letter = self.meshes()
        self.colored_list = colored.compile()
        self.letter_list = letter.compile()

    def cubes(self):
        filled = set()
        for row in range(self.sprite.row_count):
            reach = self.sprite.core_reach(row)
            is_basket = row >= self.sprite.first_basket_row
            for across in range(-reach, reach + 1):
                for depth in range(-reach, reach + 1):
                    if is_basket or math.hypot(across, depth) <= reach + 0.3:
                        filled.add((across, row, depth))
            for offset in self.sprite.rope_offsets(row):
                filled.update(((offset, row, 0), (0, row, offset)))
        return filled

    def meshes(self):
        cubes = self.cubes()
        colored_faces, letter_faces = [], []
        for across, row, depth in sorted(cubes):
            for direction in self.face_directions:
                if (across + direction[0], row - direction[1], depth + direction[2]) in cubes:
                    continue
                shows_letter = direction[2] != 0 and self.sprite.is_letter(row, across * direction[2])
                (letter_faces if shows_letter else colored_faces).append(((across, row, depth), direction))
        return self._mesh(colored_faces, False), self._mesh(letter_faces, True)

    def _mesh(self, faces, is_letter):
        positions, colors = [], []
        for cube, direction in faces:
            positions.extend(self._face_corners(cube, numpy.array(direction, dtype=float)))
            brightness = self.letter_brightness if is_letter else self._brightness(cube, direction)
            colors.extend([(brightness, brightness, brightness)] * 4)
        first_corners = numpy.arange(len(faces))[:, None] * 4
        indices = (first_corners + numpy.array((0, 1, 2, 0, 2, 3))).ravel()
        return Mesh(positions, colors, numpy.full((len(positions), 2), 0.5 / Rainbow().color_count), indices)

    def _height_of(self, row):
        return (self.sprite.row_count - 1) / 2.0 - row

    def _face_corners(self, cube, normal):
        across, row, depth = cube
        first = numpy.roll(numpy.abs(normal), 1) * 0.5
        second = numpy.roll(numpy.abs(normal), 2) * 0.5
        middle = numpy.array((across, self._height_of(row), depth)) + normal * 0.5
        return [middle - first - second, middle + first - second, middle + first + second, middle - first + second]

    def _brightness(self, cube, direction):
        across, row, depth = cube
        outward = numpy.array((across, 5.0 - row if row < self.sprite.envelope_row_count else 0.0, depth), dtype=float)
        outward /= max(numpy.linalg.norm(outward), 1.0)
        normal = outward * self.roundness + numpy.array(direction) * (1.0 - self.roundness)
        lit = 0.5 + 0.5 * float(normal @ self.light_direction) / float(numpy.linalg.norm(self.light_direction))
        return self.ambient + (1.0 - self.ambient) * lit

    def draw(self, rainbow):
        with rainbow:
            glCallList(self.colored_list)
        glCallList(self.letter_list)


class Rainbow:

    def __init__(self):
        self.color_count = 256
        self.colors_per_second = 90.0
        self.elapsed_colors = 0.0
        self.texture = None

    def prepare(self):
        strip = pygame.Surface((self.color_count, 1), pygame.SRCALPHA)
        for index in range(self.color_count):
            strip.set_at((index, 0), self._pixel(index))
        self.texture = GlTexture(strip, repeating=True)

    def _pixel(self, index):
        return tuple(round(255 * channel) for channel in self.color_at(index)) + (255,)

    def color_at(self, index):
        return colorsys.hsv_to_rgb(index / self.color_count, 1.0, 1.0)

    def update(self, seconds):
        self.elapsed_colors = (self.elapsed_colors + self.colors_per_second * seconds) % self.color_count

    @property
    def color_index(self):
        return int(self.elapsed_colors)

    @property
    def color(self):
        return self.color_at(self.color_index)

    def __enter__(self):
        glEnable(GL_TEXTURE_2D)
        self.texture.bind()
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        glMatrixMode(GL_TEXTURE)
        glPushMatrix()
        glLoadIdentity()
        glTranslatef(self.color_index / self.color_count, 0.0, 0.0)
        glMatrixMode(GL_MODELVIEW)

    def __exit__(self, *exception_details):
        glMatrixMode(GL_TEXTURE)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glDisable(GL_TEXTURE_2D)


class BalloonFlight:

    def __init__(self, start, wall_normal):
        self.start = start
        self.wall_normal = wall_normal
        self.circle_middle = Vector3(19.0, 20.0, -32.0)
        self.circle_radius = 13.0
        self.seconds_per_circle = 14.0
        self.leaving_speed = 2.2
        self.joining_seconds = 5.0
        self.bobbing_height = 1.2
        self.bobbing_seconds = 5.0
        self.circles_before_company = 2.5
        self.climb_for_company = 2.5
        self.climbing_seconds = 6.0
        self.start_angle = math.atan2(start.z - self.circle_middle.z, start.x - self.circle_middle.x)

    def position(self, seconds):
        seconds = max(seconds, 0.0)
        leaving = self.start + self.wall_normal * (self.leaving_speed * seconds)
        joined_share = eased(seconds / self.joining_seconds)
        return leaving + (self._on_circle(seconds) - leaving) * joined_share

    @property
    def company_seconds(self):
        return self.circles_before_company * self.seconds_per_circle

    def angle(self, seconds):
        return self.start_angle + 2.0 * math.pi * seconds / self.seconds_per_circle

    def _rise(self, seconds):
        return self.climb_for_company * eased((seconds - self.company_seconds) / self.climbing_seconds)

    def _on_circle(self, seconds):
        angle = self.angle(seconds)
        bobbing = self.bobbing_height * math.sin(2.0 * math.pi * seconds / self.bobbing_seconds)
        return self.circle_middle + Vector3(math.cos(angle) * self.circle_radius, bobbing + self._rise(seconds),
                                            math.sin(angle) * self.circle_radius)

    def velocity(self, seconds):
        step = 0.05
        return (self.position(seconds + step) - self.position(seconds)) * (1.0 / step)


class CompanionFlight(BalloonFlight):

    def __init__(self, start, wall_normal, leader):
        super().__init__(start, wall_normal)
        self.leader_flight = leader.flight
        self.leader_head_start_seconds = leader.flight_seconds
        self.circle_middle = Vector3(19.0, 9.5, -32.0)
        self.circle_radius = 11.0
        self.joining_seconds = 6.0
        self.degrees_behind_leader = 35.0
        self.climb_for_company = 0.0

    def angle(self, seconds):
        return (self.leader_flight.angle(self.leader_head_start_seconds + seconds)
                - math.radians(self.degrees_behind_leader))


class Halo:

    def __init__(self):
        self.slice_count = 32
        self.radius_share = 0.95
        self.strength = 0.4

    def draw(self, middle, size, color, freedom, camera):
        right, up = camera.right(), camera.up()
        radius = self.radius_share * size
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDepthMask(GL_FALSE)
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*color, self.strength * freedom)
        glVertex3f(*middle)
        glColor4f(*color, 0.0)
        for index in range(self.slice_count + 1):
            angle = 2.0 * math.pi * index / self.slice_count
            glVertex3f(*(middle + right * (math.cos(angle) * radius) + up * (math.sin(angle) * radius)))
        glEnd()
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)


class RainbowBalloon:

    def __init__(self, sign):
        self.sign = sign
        self.sprite = BalloonSprite()
        self.page = ManualPage(self.sprite)
        self.model = BalloonModel(self.sprite)
        self.rainbow = Rainbow()
        self.halo = Halo()
        self.empty_page_texture = None
        self.page_size = None
        self.glowing = False
        self.glowing_seconds = 0.0
        self.seconds_before_leaving = 1.0
        self.flight = None
        self.flight_seconds = 0.0
        self.inflating_seconds = 1.2
        self.growing_seconds = 5.0
        self.full_height = 9.0
        self.flat_depth_share = 0.02
        self.lift_over_page = 0.03
        self.seconds_per_spin = 11.0

    def prepare(self):
        page = pygame.image.load(self.sign.picture_path).convert_alpha()
        self.page_size = page.get_size()
        self.empty_page_texture = GlTexture(self.page.without_balloon(page), repeating=False)
        self.model.prepare()
        self.rainbow.prepare()

    def start_glowing(self):
        if self.glowing:
            return
        self.glowing = True
        self.sign.texture = self.empty_page_texture

    @property
    def flying(self):
        return self.flight is not None

    @property
    def position(self):
        return self.flight.position(self.flight_seconds) if self.flying else self._place_on_page()

    def track_position(self, seconds_behind):
        return self.flight.position(self.flight_seconds - seconds_behind)

    def track_velocity(self, seconds_behind):
        return self.flight.velocity(self.flight_seconds - seconds_behind)

    @property
    def clearance(self):
        return 0.62 * self.height

    @property
    def height(self):
        return self._cell_sizes()[1] * self.sprite.row_count

    def _place_on_page(self):
        bottom_left, bottom_right, _, top_left = self.sign.picture_corners()
        x, y = self.page.balloon_middle
        return (bottom_left + (bottom_right - bottom_left) * (1.0 - x / self.page_size[0])
                + (top_left - bottom_left) * (1.0 - y / self.page_size[1])
                + self.sign.facing * self.lift_over_page)

    def update(self, seconds):
        if not self.glowing:
            return
        self.glowing_seconds += seconds
        self.rainbow.update(seconds)
        if self.flying:
            self.flight_seconds += seconds
        elif self.glowing_seconds >= self.seconds_before_leaving:
            self.flight = self._take_off()

    def _take_off(self):
        return BalloonFlight(self._place_on_page(), self.sign.facing)

    def _cell_sizes(self):
        bottom_left, bottom_right, _, top_left = self.sign.picture_corners()
        page_width = (bottom_right - bottom_left).length() * self.page.column_width / self.page_size[0]
        page_height = (top_left - bottom_left).length() * self.page.row_height / self.page_size[1]
        grown = eased(self.flight_seconds / self.growing_seconds)
        full = self.full_height / self.sprite.row_count
        width = page_width + (full - page_width) * grown
        height = page_height + (full - page_height) * grown
        inflated = self.flat_depth_share + (1.0 - self.flat_depth_share) * eased(self.flight_seconds
                                                                                / self.inflating_seconds)
        return width, height, width * inflated

    def placement_matrix(self):
        spin = 2.0 * math.pi * self.flight_seconds / self.seconds_per_spin * eased(self.flight_seconds / 3.0)
        image_right = (self.sign.across * -1.0).normalized()
        facing = self.sign.facing
        right = image_right * math.cos(spin) + facing * math.sin(spin)
        front = facing * math.cos(spin) - image_right * math.sin(spin)
        width, height, depth = self._cell_sizes()
        return (*(right * width), 0.0, 0.0, height, 0.0, 0.0, *(front * depth), 0.0, *self.position, 1.0)

    def draw(self, camera):
        if not self.glowing:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_TEXTURE_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_CULL_FACE)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        if self.flying:
            self.halo.draw(self.position, self.height, self.rainbow.color,
                           eased(self.flight_seconds / self.growing_seconds), camera)
        glDisable(GL_BLEND)
        glPushMatrix()
        glMultMatrixf(self.placement_matrix())
        self.model.draw(self.rainbow)
        glPopMatrix()
        glPopAttrib()


class CompanionBalloon(RainbowBalloon):

    def __init__(self, sign, leader):
        super().__init__(sign)
        self.leader = leader
        self.full_height = 6.0
        self.rainbow.elapsed_colors = self.rainbow.color_count / 2.0

    def update(self, seconds):
        if self.leader.flying and self._leader_seconds_to_company <= self.seconds_before_leaving:
            self.start_glowing()
        super().update(seconds)

    @property
    def joined(self):
        return self.flying and self.flight_seconds >= self.flight.joining_seconds

    @property
    def _leader_seconds_to_company(self):
        return self.leader.flight.company_seconds - self.leader.flight_seconds

    def _take_off(self):
        return CompanionFlight(self._place_on_page(), self.sign.facing, self.leader)
