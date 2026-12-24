import math

import numpy as np
from OpenGL.GLU import gluLookAt


class TownCamera:
    def __init__(self, terrain):
        self.terrain = terrain
        self.target = np.array((0.0, 4.0, 4.0))
        self.azimuth = 0.45
        self.elevation = 0.36
        self.distance = 58.0
        self.nearest = 8.0
        self.farthest = 85.0
        self.lowest = 0.04
        self.highest = 1.35
        self.ground_clearance = 1.5
        self.automatic_speed = 0.07
        self.pan_limit = 45.0
        self.automatic = True

    def update(self, dt):
        if self.automatic:
            self.azimuth += self.automatic_speed * dt

    def orbit(self, azimuth_change, elevation_change):
        self.azimuth += azimuth_change
        self.elevation = min(self.highest, max(self.lowest, self.elevation + elevation_change))

    def zoom(self, factor):
        self.distance = min(self.farthest, max(self.nearest, self.distance * factor))

    def pan(self, rightward, forward):
        c, s = math.cos(self.azimuth), math.sin(self.azimuth)
        self.target[0] += rightward * c - forward * s
        self.target[2] += -rightward * s - forward * c
        self.target[[0, 2]] = np.clip(self.target[[0, 2]], -self.pan_limit, self.pan_limit)
        self.target[1] = float(self.terrain.height(self.target[0], self.target[2])) + 2.5

    def eye(self):
        flat = self.distance * math.cos(self.elevation)
        eye = self.target + np.array((flat * math.sin(self.azimuth),
                                      self.distance * math.sin(self.elevation),
                                      flat * math.cos(self.azimuth)))
        eye[1] = max(eye[1], float(self.terrain.height(eye[0], eye[2])) + self.ground_clearance)
        return eye

    def billboard_axes(self):
        forward = self.target - self.eye()
        forward /= np.linalg.norm(forward)
        right = np.cross(forward, (0.0, 1.0, 0.0))
        right /= np.linalg.norm(right)
        return right, np.cross(right, forward)

    def apply(self):
        gluLookAt(*self.eye(), *self.target, 0.0, 1.0, 0.0)
