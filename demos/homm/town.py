import math

import numpy as np

from demos.homm.castle import Castle
from demos.homm.dragon import Dragon
from demos.homm.mesh import Mesh
from demos.homm.people import Townsfolk
from demos.homm.terrain import Terrain
from demos.homm.village import Village


class Town:
    def __init__(self):
        self.sun_direction = np.array((-0.55, 0.62, 0.56))
        self.wheel_speed = 0.7
        self.sail_speed = 0.55
        self.water_color = (0.20, 0.42, 0.48)
        self.terrain = Terrain()
        self.castle = Castle(self.terrain)
        self.village = Village(self.terrain)
        self.buildings = Mesh()
        self.castle.build(self.buildings)
        self.village.build(self.buildings)
        self.ground = Mesh()
        self.terrain.build(self.ground, self.buildings.triangles(), self.sun_direction)
        self.wheel = Mesh()
        self.village.build_wheel(self.wheel)
        self.sails = Mesh()
        self.village.build_sails(self.sails)
        self.townsfolk = Townsfolk(self.terrain, self.village, self.castle)
        self.dragon = Dragon()
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        self.townsfolk.update(dt)
        self.dragon.update(dt)

    def moving_parts(self, place):
        with place(*self.village.wheel_center(), roll=self.time * self.wheel_speed):
            yield self.wheel
        with place(*self.village.sail_center(), yaw=self.village.windmill_yaw, roll=self.time * self.sail_speed):
            yield self.sails
        for person in self.townsfolk.people:
            with place(person.x, person.height(self.terrain), person.z, yaw=person.yaw):
                yield from self._body_parts(place, person.body, person.pose())
        yield from self._rider_parts(place)
        yield from self.dragon.parts(place)

    def _body_parts(self, place, body, pose):
        with place(0, pose.lift, 0, scale=body.outfit.scale):
            yield body.trunk
            for side, angle in ((-0.11, pose.left_leg), (0.11, pose.right_leg)):
                with place(side, body.hip_height, 0, pitch=angle):
                    yield body.leg
            with place(-0.31, body.shoulder_height, 0, pitch=pose.left_arm):
                yield body.arm
            with place(0.31, body.shoulder_height, 0, pitch=pose.right_arm):
                yield body.working_arm

    def _rider_parts(self, place):
        rider = self.townsfolk.rider
        walker = rider.walker
        with place(walker.x, walker.height(self.terrain), walker.z, yaw=walker.yaw):
            yield rider.horse
            for side, end, angle in rider.leg_placements():
                with place(side, rider.hip_height, end, pitch=angle):
                    yield rider.horse_leg
            yield from self._body_parts(place, rider.body, rider.rider_pose())

    def flag_wave(self, along, index):
        return 0.22 * along * math.sin(self.time * 6.0 - along * 4.0 + index)
