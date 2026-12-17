import math
from OpenGL.GL import *
from OpenGL.GLU import *


class Snowball:
    def __init__(self, thrower, quadric):
        self.thrower = thrower
        self.quadric = quadric
        self.radius = 0.065
        self.growth = 0.0
        self.color = (0.74, 0.88, 0.94)
        self.outline_color = (0.10, 0.75, 0.88)
        self.outline_scale = 1.18
        self.gravity = 9.81
        self.position = (0.0, 0.0, 0.0)
        self.velocity = (0.0, 0.0, 0.0)
        self.flight_time = 0.0

    def launch(self, position, velocity):
        self.position = position
        self.velocity = velocity
        self.growth = 1.0

    def update(self, dt):
        self.flight_time += dt
        self.velocity = (self.velocity[0], self.velocity[1] - self.gravity * dt, self.velocity[2])
        self.position = tuple(coordinate + speed * dt for coordinate, speed in zip(self.position, self.velocity))

    def draw_at(self, position):
        if self.growth <= 0.0:
            return
        radius = self.radius * self.growth
        glPushMatrix()
        glTranslatef(*position)
        glColor3f(*self.color)
        gluSphere(self.quadric, radius, 12, 10)
        self._draw_outline(radius)
        glPopMatrix()

    def _draw_outline(self, radius):
        glPushAttrib(GL_ENABLE_BIT | GL_POLYGON_BIT)
        glDisable(GL_LIGHTING)
        glEnable(GL_CULL_FACE)
        glCullFace(GL_FRONT)
        glColor3f(*self.outline_color)
        gluSphere(self.quadric, radius * self.outline_scale, 12, 10)
        glPopAttrib()

    def draw(self):
        self.draw_at(self.position)


class SnowSplash:
    def __init__(self, position, random_generator, quadric):
        self.quadric = quadric
        self.color = (0.74, 0.88, 0.94)
        self.gravity = 9.81
        self.lifetime = 0.7
        self.age = 0.0
        self.flakes = []
        for _ in range(random_generator.randint(9, 14)):
            heading = random_generator.uniform(0.0, math.tau)
            lift = random_generator.uniform(0.2, 1.0)
            speed = random_generator.uniform(1.2, 2.8)
            velocity = (math.cos(heading) * speed * (1.0 - lift * 0.5), lift * speed,
                        math.sin(heading) * speed * (1.0 - lift * 0.5))
            self.flakes.append([position, velocity, random_generator.uniform(0.018, 0.035)])

    def finished(self):
        return self.age >= self.lifetime

    def update(self, dt):
        self.age += dt
        for flake in self.flakes:
            position, velocity, _ = flake
            velocity = (velocity[0], velocity[1] - self.gravity * dt, velocity[2])
            flake[0] = tuple(coordinate + speed * dt for coordinate, speed in zip(position, velocity))
            flake[1] = velocity

    def draw(self):
        shrink = max(0.0, 1.0 - self.age / self.lifetime)
        glColor3f(*self.color)
        for position, _, radius in self.flakes:
            glPushMatrix()
            glTranslatef(*position)
            gluSphere(self.quadric, radius * shrink, 6, 5)
            glPopMatrix()
