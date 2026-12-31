import math
import random
from OpenGL.GL import *

from lib.display_list import new_display_list


class BeatWindows:
    def __init__(self, city, seed=0):
        self.city = city
        self.random_generator = random.Random(seed)
        self.windows_per_house = (1, 2)
        self.lit_color = (1.0, 0.84, 0.18)
        self.dark_color = (0.02, 0.02, 0.02)
        self.lift = 0.035
        self.windows = self._pick_windows()
        self.display_lists = (self._compile(0), self._compile(1))

    def _house_windows(self, house):
        bay = house.width / house.windows_per_floor
        entrance = house.windows_per_floor // 2
        window_height = house.window_size[1]
        return [(-house.width / 2.0 + bay * (column + 0.5),
                 floor * house.floor_height + (house.floor_height - window_height) * house.sill_fraction)
                for floor in range(house.floor_count) for column in range(house.windows_per_floor)
                if floor > 0 or column != entrance]

    def _pick_windows(self):
        picked = []
        for town in self.city.towns:
            for quarter in town.quarters:
                for index, house in enumerate(quarter.houses):
                    if index in quarter.hidden:
                        continue
                    choices = self._house_windows(house)
                    count = min(len(choices), self.random_generator.randint(*self.windows_per_house))
                    front = 1.0 if house.facing == 0.0 else -1.0
                    center_x = town.x + quarter.x + house.x
                    center_z = town.z + quarter.z + house.z
                    for offset, bottom in self.random_generator.sample(choices, count):
                        picked.append((center_x + offset * front, bottom,
                                       center_z + (house.depth / 2.0 + self.lift) * front, front,
                                       house.window_size, self.random_generator.randrange(2)))
        return tuple(picked)

    def _compile(self, beat_parity):
        with new_display_list() as display_list:
            glBegin(GL_QUADS)
            for center_x, bottom, z, front, (width, height), phase in self.windows:
                glColor3f(*(self.lit_color if phase == beat_parity else self.dark_color))
                left = center_x - width / 2.0 * front
                right = center_x + width / 2.0 * front
                glVertex3f(left, bottom, z)
                glVertex3f(right, bottom, z)
                glVertex3f(right, bottom + height, z)
                glVertex3f(left, bottom + height, z)
            glEnd()
        return display_list

    def draw(self, music_beat):
        glPushAttrib(GL_ENABLE_BIT | GL_POLYGON_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-1.0, -4.0)
        glPushMatrix()
        glTranslatef(self.city.x, self.city.y, self.city.z)
        glCallList(self.display_lists[math.floor(music_beat) % 2])
        glPopMatrix()
        glPopAttrib()
