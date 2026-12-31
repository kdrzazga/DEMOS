import math

from OpenGL.GL import *

from lib.winter_demo.bonfire import Bonfire
from lib.winter_demo.igloo import Igloo


class SmokingIgloo:
    def __init__(self, x, z, facing, hills, size=0.8, seed=0):
        self.x = x
        self.z = z
        self.facing = facing
        self.size = size
        self.igloo = Igloo(0.0, 0.0, 0.0)
        self.radius = self.igloo.base_radius * size
        self.ground_height = min(hills.surface_height(x + math.sin(angle) * self.radius, z + math.cos(angle) * self.radius)
                                 for angle in (step * math.tau / 12.0 for step in range(12)))
        self.smoke_height = 3.0 * self.igloo.base_radius
        self.flames_distance = 22.0
        self.bonfire = Bonfire(0.0, 0.0, 0.0, scale=0.9, seed=seed, smoke_fade_height=self.smoke_height)

    def update(self, dt):
        self.bonfire.update(dt)

    def draw(self, view_cone):
        half_height = self.smoke_height * self.size / 2.0
        if not view_cone.touches((self.x, self.ground_height + half_height, self.z), half_height + self.radius):
            return
        glPushMatrix()
        glTranslatef(self.x, self.ground_height, self.z)
        glRotatef(self.facing, 0.0, 1.0, 0.0)
        glScalef(self.size, self.size, self.size)
        self.igloo.draw(self.bonfire.glow_intensity())
        if math.dist((self.x, self.z), view_cone.eye[::2]) < self.flames_distance:
            self.bonfire.draw()
        else:
            self.bonfire.draw_smoke()
        glPopMatrix()
