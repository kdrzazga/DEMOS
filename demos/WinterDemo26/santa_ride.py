import math
import os
import sys
import random
from OpenGL.GL import *
from OpenGL.GLU import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from demos.WinterDemo26.sleigh import Sleigh
from demos.WinterDemo26.tube import sweep_tube_3d
from demos.WinterDemo26.santa_claus import SantaClaus
from demos.WinterDemo26.reindeer import Reindeer


class SantaRide:
    def __init__(self, x, y, z, size=1.0, facing=0.0, pitch=0.0, bob=True, carry_santa=True, seed=0):
        self.x = x
        self.y = y
        self.z = z
        self.size = size
        self.facing = facing
        self.pitch = pitch
        self.bob = bob
        self.carry_santa = carry_santa
        self.random_generator = random.Random(seed)
        self.time = 0.0
        self.bob_phase = self.random_generator.uniform(0.0, math.tau)
        self.bob_lift = 0.10
        self.bob_tilt = 2.5

        self.rein_color = (0.28, 0.17, 0.10)
        self.rein_rail_z = 1.12
        self.rein_spread = 0.26
        self.rein_radius = 0.028
        self.rein_clearance = 0.036
        self.rein_touch_behind = 0.08
        self.rein_steps = 14

        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)

        self.sleigh = Sleigh(0.0, 0.0, 0.0, size=1.0, seed=seed + 1)
        seat = self.sleigh.seat_position()
        self.santa = SantaClaus(seat[0], seat[1], seat[2], size=0.8, wave=True, seed=seed + 2)
        self.reindeer = Reindeer(0.0, -0.40, 2.75, size=1.0, gallop=True, seed=seed + 3)
        self.rein_path = self._rein_path()

    def update(self, dt):
        self.time += dt
        self.santa.update(dt)
        self.reindeer.update(dt)

    def _rein_height_on_back(self, z):
        along = (z - self.reindeer.z) / self.reindeer.size
        return self.reindeer.y + self.reindeer.size * self.reindeer.back_height(
            self.rein_spread / self.reindeer.size, along, self.rein_clearance / self.reindeer.size)

    def _rein_path(self):
        anchor_z = self.rein_rail_z
        anchor_height = self.sleigh.rail_height(anchor_z)
        anchor_out = self.sleigh.rail_offset - self.rein_spread
        touch_z = self.reindeer.z + (self.reindeer.torso_back - self.rein_touch_behind) * self.reindeer.size
        harness_z = self.reindeer.harness_position()[2]
        touch_height = self._rein_height_on_back(touch_z)
        nudge = 0.001
        touch_slope = (self._rein_height_on_back(touch_z + nudge)
                       - self._rein_height_on_back(touch_z - nudge)) / (2.0 * nudge)
        reach = anchor_z - touch_z
        curve = (anchor_height - touch_height - touch_slope * reach) / reach ** 2
        path = []
        for step in range(self.rein_steps):
            behind = reach * (1.0 - step / self.rein_steps)
            path.append((self.rein_spread + anchor_out * (behind / reach) ** 2,
                         touch_height + touch_slope * behind + curve * behind ** 2, touch_z + behind))
        for step in range(self.rein_steps + 1):
            z = touch_z + (harness_z - touch_z) * step / self.rein_steps
            path.append((self.rein_spread, self._rein_height_on_back(z), z))
        return path

    def _draw_reins(self):
        glColor3f(*self.rein_color)
        for side in (-1.0, 1.0):
            sweep_tube_3d([(side * x, y, z) for x, y, z in self.rein_path], self.rein_radius, 7)

    def _flight_sway(self):
        if not self.bob:
            return 0.0, 0.0
        return (math.sin(self.time * 1.4 + self.bob_phase) * self.bob_lift,
                math.sin(self.time * 1.1 + self.bob_phase * 0.7) * self.bob_tilt)

    def draw(self):
        lift, tilt = self._flight_sway()
        glPushMatrix()
        glTranslatef(self.x, self.y + lift, self.z)
        glRotatef(self.facing, 0.0, 1.0, 0.0)
        glRotatef(self.pitch + tilt, 1.0, 0.0, 0.0)
        glScalef(self.size, self.size, self.size)
        self.sleigh.draw()
        if self.carry_santa:
            self.santa.draw()
        self.reindeer.draw()
        self._draw_reins()
        glPopMatrix()
