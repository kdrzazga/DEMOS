import math

from OpenGL.GL import *

from demos.retro_neons.rainbow_balloon import CompanionFlight
from lib.amiga.amiga_ball import AmigaBall
from lib.vector3 import Vector3
from lib.easing import ease


class AmigaBallFlight(CompanionFlight):

    def __init__(self, start, wall_normal, leader):
        super().__init__(start, wall_normal, leader)
        self.circle_middle = Vector3(19.0, 15.5, -32.0)
        self.circle_radius = 12.0
        self.joining_seconds = 4.0
        self.degrees_behind_leader = 75.0


class AmigaBallGuest:

    def __init__(self, wall_screen, leader):
        self.leader = leader
        bottom_left, bottom_right, top_right, _ = wall_screen.corners
        self.screen_middle = (bottom_left + top_right) * 0.5
        self.screen_normal = wall_screen.face.normal
        self.image_right = (bottom_left - bottom_right).normalized()
        self.radius = 2.2
        self.ball = AmigaBall(self.radius)
        self.lift_over_screen = 0.08
        self.flat_depth_share = 0.02
        self.appearing_seconds = 0.6
        self.inflating_seconds = 1.0
        self.sideways_reach = 3.2
        self.sideways_seconds = 4.4
        self.bounce_height = 2.6
        self.bounce_seconds = 1.1
        self.lowest_middle = -1.5
        self.shown = False
        self.seconds_on_screen = 0.0
        self.flight = None
        self.flight_seconds = 0.0

    def show_on_screen(self):
        self.shown = True

    def take_off(self):
        if self.flight is None:
            self.flight = AmigaBallFlight(self._place_on_screen(), self.screen_normal, self.leader)

    @property
    def flying(self):
        return self.flight is not None

    @property
    def position(self):
        return self.flight.position(self.flight_seconds) if self.flying else self._place_on_screen()

    @property
    def clearance(self):
        return 1.5 * self.radius

    def _place_on_screen(self):
        sideways = self.sideways_reach * math.sin(2.0 * math.pi * self.seconds_on_screen / self.sideways_seconds)
        bounce = self.bounce_height * abs(math.sin(math.pi * self.seconds_on_screen / self.bounce_seconds))
        return (self.screen_middle + self.image_right * sideways + Vector3(0.0, self.lowest_middle + bounce, 0.0)
                + self.screen_normal * self.lift_over_screen)

    def update(self, seconds):
        if not self.shown:
            return
        self.ball.update(seconds)
        if self.flying:
            self.flight_seconds += seconds
        else:
            self.seconds_on_screen += seconds

    def placement_matrix(self):
        size = ease(self.seconds_on_screen / self.appearing_seconds)
        depth = size * (self.flat_depth_share + (1.0 - self.flat_depth_share)
                        * ease(self.flight_seconds / self.inflating_seconds))
        return (*(self.image_right * size), 0.0, 0.0, size, 0.0, 0.0, *(self.screen_normal * depth), 0.0,
                *self.position, 1.0)

    def draw(self):
        if not self.shown or self.seconds_on_screen == 0.0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_TEXTURE_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_CULL_FACE)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glPushMatrix()
        glMultMatrixf(self.placement_matrix())
        self.ball.render()
        glPopMatrix()
        glPopAttrib()
