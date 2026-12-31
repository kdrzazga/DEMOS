import math

from demos.WinterDemo27.closing_words import ClosingWords
from demos.WinterDemo27.greeting_candy import GreetingCandy
from demos.WinterDemo27.held_candy_cane import HeldCandyCane
from demos.WinterDemo27.lifted_lollipop import LiftedLollipop
from demos.WinterDemo27.pulled_ribbon import PulledRibbon
from demos.WinterDemo27.sweet_burst import Obstacle, SweetBurst
from lib.winter_demo.vector_math import ease


class PresentFinale:
    def __init__(self, start_time, present, gathering, camera_tour, snowmen, ground_height, font_path, field_of_view,
                 aspect):
        self.start_time = start_time
        self.present = present
        self.gathering = gathering
        self.camera_tour = camera_tour
        self.snowmen = snowmen
        self.ground_height = ground_height
        self.sweet_count = 34
        self.eye_distance = 3.4
        self.eye_height = 1.9
        self.look_height = 0.55
        self.ribbon_time = 3.0
        self.ribbon_grab_time = 0.35
        self.ribbon_pull_time = 1.1
        self.rattle_time = 4.75
        self.open_time = 5.4
        self.greeting_delay = 1.9
        self.kid_radius = 0.28
        self.kid_top = 1.8
        self.lollipop_top = 2.2
        self.snowman_radius = 0.5
        self.eye_clearance = 0.8
        self.burst = SweetBurst(self.sweet_count - 1, ground_height, seed=34)
        self.greeting = GreetingCandy(font_path, field_of_view, aspect)
        self.closing_words = ClosingWords(self.greeting)
        self.view = None
        self.forward_angle = 0.0
        self.ribbon = PulledRibbon(present, ground_height)
        self.held_sweets = ()
        self.last_update = 0.0
        self.rattled = False

    def prepare(self):
        self.burst.prepare()
        self.greeting.prepare()
        self.closing_words.prepare()
        LiftedLollipop(None).prepare()
        HeldCandyCane(None, None, 0.0).prepare()

    def _gap_angles(self):
        angles = sorted(self.gathering.kid_angles())
        return [(angle + ((following - angle) % 360.0) * 0.5 + 180.0) % 360.0 - 180.0
                for angle, following in zip(angles, angles[1:] + angles[:1])]

    def _begin(self, since_start):
        self.forward_angle = min(self._gap_angles(), key=abs)
        x, z = self.present.target
        ground = self.ground_height(x, z)
        heading = math.radians(self.forward_angle)
        eye = (x + math.sin(heading) * self.eye_distance, ground + self.eye_height,
               z + math.cos(heading) * self.eye_distance)
        self.view = (eye, (x, ground + self.look_height, z))
        self.camera_tour.begin_finale(since_start, self.view)
        self.gathering.assign_roles(self.forward_angle)
        self.held_sweets = (LiftedLollipop(self.gathering.lollipop_thrower.child),
                            HeldCandyCane(self.gathering.cane_thrower.child, self.gathering.cane_hand, self.forward_angle))
        for held_sweet in self.held_sweets:
            held_sweet.prepare()

    def _pull_ribbon(self, pulled_for, dt):
        if pulled_for < 0.0:
            return
        self.gathering.pull_ribbon(ease((pulled_for - self.ribbon_grab_time) / self.ribbon_pull_time))
        hand = self.gathering.ribbon_thrower.child.mitten_position(self.gathering.ribbon_hand)
        self.ribbon.update(pulled_for, hand, dt)

    def _obstacles(self):
        kids = [Obstacle(thrower.child.x, thrower.child.z, self.kid_radius,
                         self.ground_height(thrower.child.x, thrower.child.z)
                         + (self.lollipop_top if thrower is self.gathering.lollipop_thrower else self.kid_top))
                for thrower in self.gathering.fight.throwers]
        return kids + [Obstacle(snowman.x, snowman.z, self.snowman_radius, snowman.ground_height + snowman.height())
                       for snowman in self.snowmen]

    def _open_present(self):
        lid_angle = math.radians(max(self._gap_angles(), key=abs))
        self.present.open((math.sin(lid_angle), math.cos(lid_angle)))
        self.gathering.cheer()
        self.burst.launch(self.present.mouth(), self.forward_angle, self._obstacles(), self.view[0], self.eye_clearance)
        self.greeting.launch(self.present.mouth(), self.view)

    def update(self, since_start):
        playing_for = since_start - self.start_time
        if playing_for < 0.0 or not self.present.landed:
            return
        if self.view is None:
            self._begin(since_start)
        self._pull_ribbon(playing_for - self.ribbon_time, playing_for - self.last_update)
        self.last_update = playing_for
        if not self.rattled and playing_for >= self.rattle_time:
            self.rattled = True
            self.present.rattle()
        if not self.present.opened() and playing_for >= self.open_time:
            self._open_present()
        since_opening = playing_for - self.open_time
        for held_sweet in self.held_sweets:
            held_sweet.update(self.gathering.sweets_held_for())
        self.burst.update(since_opening)
        self.greeting.update(since_opening - self.greeting_delay)
        self.closing_words.update(since_opening - self.greeting_delay - self.greeting.blinking_ends())

    def covers_screen(self):
        return self.greeting.arrived

    def draw(self):
        if not self.covers_screen():
            self.ribbon.draw()
            for held_sweet in self.held_sweets:
                held_sweet.draw()
            self.burst.draw()
        self.greeting.draw()
        self.closing_words.draw()
