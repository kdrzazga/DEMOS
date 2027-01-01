import os

from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh
from lib.modelling.piece_model import PieceModel


class SnowScooterModels:
    def __init__(self):
        self.colors = {"plastic": (0.09, 0.09, 0.10), "seat": (0.05, 0.05, 0.06), "metal": (0.52, 0.54, 0.57),
                       "rubber": (0.07, 0.07, 0.08), "snow": (0.88, 0.93, 0.97), "lamp": (0.86, 0.92, 0.98),
                       "indicator": (0.96, 0.42, 0.06), "stripe": (0.98, 0.76, 0.08)}
        self.tread_phases = 4
        model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "snow_scooter.npz")
        self.model = PieceModel(model_path)
        self.track = compile_mesh(*self.model.part("track", self.colors))
        self.treads = [compile_mesh(*self.model.part("tread_%d" % phase, self.colors))
                       for phase in range(self.tread_phases)]
        self.bodies = {}

    def body(self, body_color):
        if body_color not in self.bodies:
            self.bodies[body_color] = compile_mesh(*self.model.part("body", {**self.colors, "body": body_color}))
        return self.bodies[body_color]


class SnowScooter:
    def __init__(self, models, body_color=(0.80, 0.07, 0.09)):
        self.models = models
        self.body = models.body(body_color)
        self.seat_height = 0.665
        self.seat_z = -0.20
        self.grip_x = 0.27
        self.grip_height = 0.955
        self.grip_z = 0.225
        self.board_height = 0.30
        self.track_spots = ((-0.50, 0.62), (0.50, 0.62), (-0.50, -0.62), (0.50, -0.62))
        self.half_length = 1.0
        self.belt_length = 2.0972
        self.lug_count = 24
        self.travelled = 0.0
        self.front_droop = 0.0
        self.rear_droop = 0.0
        self.track_tilt = 0.0

    def drive(self, distance):
        self.travelled += distance

    def tread_phase(self):
        lug_pitch = self.belt_length / self.lug_count
        return int(self.travelled / lug_pitch * self.models.tread_phases) % self.models.tread_phases

    def _draw_track(self, x, z, droop):
        glPushMatrix()
        glTranslatef(x, -droop, z)
        glTranslatef(0.0, 0.365, 0.0)
        glRotatef(self.track_tilt, 1.0, 0.0, 0.0)
        glTranslatef(0.0, -0.365, 0.0)
        draw_mesh(self.models.track)
        draw_mesh(self.models.treads[self.tread_phase()])
        glPopMatrix()

    def draw(self):
        draw_mesh(self.body)
        for x, z in self.track_spots:
            self._draw_track(x, z, self.front_droop if z > 0.0 else self.rear_droop)
