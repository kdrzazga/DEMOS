import math

from OpenGL.GL import glLoadIdentity, glRotatef, glTranslatef


def orbit_point(center_x, center_z, radius, height, angle):
    return center_x + radius * math.sin(angle), height, center_z + radius * math.cos(angle)


class OrbitCamera:

    def __init__(self, yaw_degrees=0.0, pitch_degrees=0.0, distance=50.0):
        self.yaw_degrees = yaw_degrees
        self.pitch_degrees = pitch_degrees
        self.distance = distance
        self.target = (0.0, 0.0, 0.0)
        self.degrees_per_pixel = 0.35
        self.lowest_pitch = -89.0
        self.highest_pitch = 90.0
        self.nearest = 0.0
        self.farthest = math.inf
        self.zoom_factor = 0.9
        self.idle_spin_degrees = 0.0
        self.idle_frames_before_spin = 0
        self.frames_since_drag = 0

    def set_view(self, yaw_degrees, pitch_degrees, distance):
        self.yaw_degrees = yaw_degrees
        self.pitch_degrees = pitch_degrees
        self.distance = distance
        self.frames_since_drag = 0

    def drag(self, delta_x, delta_y):
        self.yaw_degrees += delta_x * self.degrees_per_pixel
        self.pitch_degrees = max(self.lowest_pitch, min(self.highest_pitch,
                                                        self.pitch_degrees + delta_y * self.degrees_per_pixel))
        self.frames_since_drag = 0

    def zoom(self, steps):
        self.distance = max(self.nearest, min(self.farthest, self.distance * self.zoom_factor ** steps))

    def spin_when_idle(self):
        self.frames_since_drag += 1
        if self.frames_since_drag > self.idle_frames_before_spin:
            self.yaw_degrees += self.idle_spin_degrees

    def apply(self):
        glLoadIdentity()
        glTranslatef(0.0, 0.0, -self.distance)
        glRotatef(self.pitch_degrees, 1.0, 0.0, 0.0)
        glRotatef(self.yaw_degrees, 0.0, 1.0, 0.0)
        glTranslatef(*(-coordinate for coordinate in self.target))
