import math

from OpenGL.GL import GL_MODELVIEW, glLoadIdentity, glMatrixMode
from OpenGL.GLU import gluLookAt

from lib.orbit_camera import orbit_point


class BuildingCamera:
    def __init__(self, target_point, distance, azimuth=0.7, elevation=0.28):
        self.target_point = target_point
        self.distance = distance
        self.azimuth = azimuth
        self.elevation = elevation

    def apply_view_transform(self):
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        eye = orbit_point(self.target_point.x, self.target_point.z, self.distance * math.cos(self.elevation),
                          self.target_point.y + self.distance * math.sin(self.elevation), self.azimuth)
        gluLookAt(*eye, *self.target_point, 0.0, 1.0, 0.0)
