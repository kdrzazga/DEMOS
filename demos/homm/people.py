import math

from demos.homm.mesh import Mesh


class Outfit:
    def __init__(self, coat, legs, hat=None, hat_color=(0.4, 0.3, 0.2), skirt=False, prop=None, scale=1.0,
                 skin=(0.86, 0.66, 0.50)):
        self.coat = coat
        self.legs = legs
        self.hat = hat
        self.hat_color = hat_color
        self.skirt = skirt
        self.prop = prop
        self.scale = scale
        self.skin = skin


class Body:
    def __init__(self, outfit):
        self.outfit = outfit
        self.wood = (0.42, 0.27, 0.15)
        self.steel = (0.72, 0.74, 0.78)
        self.hip_height = 0.82
        self.shoulder_height = 1.36
        self.trunk = Mesh()
        self.leg = Mesh()
        self.arm = Mesh()
        self.working_arm = Mesh()
        self._build_trunk()
        self._build_leg()
        self._build_arm(self.arm)
        self._build_arm(self.working_arm)
        self._build_prop()

    def _build_trunk(self):
        outfit = self.outfit
        self.trunk.frustum(0, 0.78, 0, 0.21, 0.25, 0.64, outfit.coat, 8)
        self.trunk.frustum(0, 0.86, 0, 0.235, 0.235, 0.07, self.wood, 8)
        if outfit.skirt:
            self.trunk.frustum(0, 0.12, 0, 0.42, 0.21, 0.76, outfit.coat, 10)
            self.trunk.box(0, 0.35, 0.26, 0.26, 0.5, 0.1, (0.92, 0.88, 0.78))
        self.trunk.frustum(0, 1.40, 0, 0.08, 0.08, 0.12, outfit.skin, 6)
        self.trunk.ball(0, 1.64, 0, 0.15, 0.18, 0.16, outfit.skin, 8, 6)
        for side in (-0.055, 0.055):
            self.trunk.box(side, 1.65, 0.145, 0.03, 0.04, 0.03, (0.12, 0.09, 0.08))
        self._build_hat()

    def _build_hat(self):
        hat, color = self.outfit.hat, self.outfit.hat_color
        if hat == "helmet":
            self.trunk.frustum(0, 1.68, 0, 0.19, 0.04, 0.24, color, 8)
            self.trunk.frustum(0, 1.66, 0, 0.25, 0.25, 0.04, color, 8)
        elif hat == "straw":
            self.trunk.frustum(0, 1.72, 0, 0.36, 0.30, 0.04, color, 10)
            self.trunk.frustum(0, 1.75, 0, 0.17, 0.13, 0.14, color, 8)
        elif hat == "hood":
            self.trunk.ball(0, 1.67, -0.04, 0.19, 0.21, 0.17, color, 8, 6)
        else:
            self.trunk.ball(0, 1.70, -0.03, 0.165, 0.15, 0.165, color, 8, 5)

    def _build_leg(self):
        self.leg.box(0, -0.74, 0, 0.14, 0.76, 0.16, self.outfit.legs)
        self.leg.box(0, -0.82, 0.04, 0.15, 0.12, 0.26, self.wood)

    def _build_arm(self, arm):
        arm.box(0, -0.46, 0, 0.11, 0.48, 0.13, self.outfit.coat)
        arm.ball(0, -0.52, 0, 0.07, 0.08, 0.07, self.outfit.skin, 6, 4)

    def _build_prop(self):
        prop = self.outfit.prop
        if prop == "spear":
            self.trunk.box(0.42, 0.02, 0.18, 0.05, 2.3, 0.05, self.wood)
            self.trunk.frustum(0.42, 2.3, 0.18, 0.08, 0.01, 0.35, self.steel, 4)
        elif prop == "shield_spear":
            self.trunk.box(0.42, 0.02, 0.18, 0.05, 2.3, 0.05, self.wood)
            self.trunk.frustum(0.42, 2.3, 0.18, 0.08, 0.01, 0.35, self.steel, 4)
            self.trunk.ball(-0.40, 1.05, 0.12, 0.07, 0.34, 0.28, (0.20, 0.52, 0.48), 10, 6)
            self.trunk.ball(-0.45, 1.05, 0.12, 0.05, 0.11, 0.10, (0.88, 0.68, 0.26), 8, 4)
        elif prop == "sack":
            self.trunk.ball(0.08, 1.28, -0.34, 0.26, 0.34, 0.22, (0.74, 0.62, 0.42), 8, 6)
        elif prop == "basket":
            self.working_arm.frustum(0, -0.82, 0.04, 0.16, 0.22, 0.2, (0.70, 0.52, 0.28), 8)
            self.working_arm.box(0, -0.62, 0.04, 0.03, 0.14, 0.36, (0.70, 0.52, 0.28))
        elif prop == "hammer":
            self.working_arm.box(0, -0.56, 0.16, 0.05, 0.05, 0.5, self.wood)
            self.working_arm.box(0, -0.62, 0.42, 0.14, 0.18, 0.14, self.steel)


class Pose:
    def __init__(self, left_leg=0.0, right_leg=0.0, left_arm=0.0, right_arm=0.0, lift=0.0):
        self.left_leg = left_leg
        self.right_leg = right_leg
        self.left_arm = left_arm
        self.right_arm = right_arm
        self.lift = lift


class Walker:
    def __init__(self, body, waypoints, speed, start_distance=0.0, fixed_height=None):
        self.body = body
        self.waypoints = waypoints
        self.speed = speed
        self.fixed_height = fixed_height
        self.stride = 4.6
        self.turn_rate = 5.0
        self.travelled = start_distance
        self.lengths = [math.dist(a, b) for a, b in zip(waypoints, waypoints[1:])]
        self.route_length = sum(self.lengths)
        self.x, self.z, self.yaw = self._locate()

    def _locate(self):
        along = self.travelled % (2 * self.route_length)
        returning = along > self.route_length
        if returning:
            along = 2 * self.route_length - along
        for start, end, length in zip(self.waypoints, self.waypoints[1:], self.lengths):
            if along <= length or end is self.waypoints[-1]:
                break
            along -= length
        t = min(along / length, 1.0)
        dx, dz = end[0] - start[0], end[1] - start[1]
        heading = math.atan2(dx, dz) + (math.pi if returning else 0.0)
        return start[0] + dx * t, start[1] + dz * t, heading

    def update(self, dt):
        self.travelled += self.speed * dt
        self.x, self.z, heading = self._locate()
        turn = (heading - self.yaw + math.pi) % math.tau - math.pi
        self.yaw += turn * min(1.0, self.turn_rate * dt)

    def height(self, terrain):
        return terrain.walking_height(self.x, self.z) if self.fixed_height is None else self.fixed_height

    def pose(self):
        phase = self.travelled * self.stride / self.body.outfit.scale
        swing = math.sin(phase)
        steady = self.body.outfit.prop in ("spear", "shield_spear")
        right_arm = -0.45 if steady else 0.5 * swing
        return Pose(0.55 * swing, -0.55 * swing, -0.5 * swing, right_arm, 0.035 * abs(math.cos(phase)))


class Worker:
    def __init__(self, body, x, z, yaw, activity, phase=0.0, fixed_height=None):
        self.body = body
        self.x = x
        self.z = z
        self.yaw = yaw
        self.activity = activity
        self.time = phase
        self.fixed_height = fixed_height

    def update(self, dt):
        self.time += dt

    def height(self, terrain):
        return terrain.walking_height(self.x, self.z) if self.fixed_height is None else self.fixed_height

    def pose(self):
        if self.activity == "hammer":
            blow = abs(math.sin(self.time * 2.8)) ** 1.5
            return Pose(0.15, -0.15, -0.6, -0.65 - 1.5 * blow)
        if self.activity == "wave":
            return Pose(0, 0, -0.35, -2.5 + 0.35 * math.sin(self.time * 5.0))
        if self.activity == "chat":
            return Pose(0, 0, -0.3 - 0.25 * math.sin(self.time * 1.9), -0.5 - 0.4 * math.sin(self.time * 2.6))
        return Pose(0, 0, 0.05 * math.sin(self.time), -0.45)


class Rider:
    def __init__(self, body, walker):
        self.body = body
        self.walker = walker
        self.hide = (0.46, 0.28, 0.16)
        self.mane = (0.20, 0.13, 0.10)
        self.cloth = (0.18, 0.48, 0.46)
        self.saddle_height = 0.62
        self.hip_height = 0.95
        self.horse = Mesh()
        self.horse_leg = Mesh()
        self._build_horse()

    def _build_horse(self):
        horse = self.horse
        horse.ball(0, 1.22, 0, 0.36, 0.38, 0.88, self.hide, 10, 6)
        horse.box(0, 0.95, -0.02, 0.78, 0.55, 0.8, self.cloth)
        horse.box(0, 1.56, -0.02, 0.42, 0.1, 0.55, (0.36, 0.20, 0.12))
        with horse.placed(0, 1.35, 0.65, pitch=0.6):
            horse.frustum(0, 0, 0, 0.26, 0.15, 0.85, self.hide, 8)
            horse.box(0, 0.05, -0.2, 0.07, 0.9, 0.16, self.mane)
        with horse.placed(0, 2.02, 1.2, pitch=0.5):
            horse.ball(0, 0, 0.16, 0.14, 0.16, 0.36, self.hide, 8, 5)
            for side in (-0.08, 0.08):
                horse.frustum(side, 0.1, -0.06, 0.05, 0.01, 0.18, self.hide, 4)
        with horse.placed(0, 1.4, -0.82, pitch=0.35):
            horse.frustum(0, -0.8, 0, 0.05, 0.12, 0.85, self.mane, 6)
        self.horse_leg.frustum(0, -0.85, 0, 0.07, 0.12, 0.9, self.hide, 6)
        self.horse_leg.frustum(0, -0.95, 0.02, 0.11, 0.08, 0.14, self.mane, 6)

    def leg_placements(self):
        phase = self.walker.travelled * 2.4
        for side, end, offset in ((-0.2, 0.55, 0.0), (0.2, 0.55, math.pi), (-0.2, -0.55, math.pi), (0.2, -0.55, 0.0)):
            yield side, end, 0.45 * math.sin(phase + offset)

    def update(self, dt):
        self.walker.update(dt)

    def rider_pose(self):
        lift = self.saddle_height + 0.04 * abs(math.sin(self.walker.travelled * 2.4))
        return Pose(-0.9, -0.9, -0.7, -0.45, lift)


class Townsfolk:
    def __init__(self, terrain, village, castle):
        self.terrain = terrain
        self.steel = (0.70, 0.72, 0.76)
        self.teal = (0.17, 0.47, 0.45)
        self.straw = (0.85, 0.70, 0.36)
        self.people = []
        self._add_travellers()
        self._add_children(village)
        self._add_workers(village)
        self._add_guards(castle)
        self.rider = self._create_rider()

    def _villager(self, coat, **details):
        return Body(Outfit(coat, (0.34, 0.28, 0.24), **details))

    def _guard(self, prop="spear"):
        return Body(Outfit(self.teal, (0.36, 0.36, 0.40), hat="helmet", hat_color=self.steel, prop=prop))

    def _add_travellers(self):
        to_castle = [(-0.9, 58), (-0.9, 20), (-0.6, -8), (-0.6, -10.6)]
        to_bridge = [(1.0, -10.8), (1.0, 20), (1.0, 62)]
        west_lane = [(-31, 19.4), (-3, 19.4), (-1.4, 26), (-1.4, 46)]
        east_lane = [(32, 18.8), (3, 20.4), (1.5, 6)]
        crossing = [(-29, 20.8), (0, 20.7), (33, 17.3), (33.4, 10)]
        self.people += [
            Walker(self._villager((0.66, 0.30, 0.20), hat="straw", hat_color=self.straw, prop="sack"), to_castle, 1.25, 5),
            Walker(self._villager((0.42, 0.30, 0.50), skirt=True, prop="basket"), to_bridge, 1.1, 24),
            Walker(self._villager((0.80, 0.58, 0.22), skirt=True, hat="hood", hat_color=(0.56, 0.25, 0.30), prop="basket"), west_lane, 1.0, 12),
            Walker(self._villager((0.34, 0.46, 0.28), hat="hood", hat_color=(0.28, 0.38, 0.24)), east_lane, 1.35, 8),
            Walker(self._villager((0.52, 0.40, 0.28), hat="straw", hat_color=self.straw), crossing, 1.2, 30),
            Walker(self._villager((0.28, 0.40, 0.56), hat_color=(0.62, 0.36, 0.16)), crossing, 1.4, 75),
            Walker(self._villager((0.72, 0.42, 0.38), skirt=True, hat_color=(0.22, 0.14, 0.10)), west_lane, 1.15, 60),
            Walker(self._villager((0.58, 0.52, 0.40), prop="sack", hat="hood", hat_color=(0.45, 0.38, 0.28)), to_bridge, 1.0, 95),
        ]

    def _add_children(self, village):
        well_x, well_z = village.well_spot
        circle = [(well_x + 1.7 * math.cos(math.tau * i / 14), well_z + 1.7 * math.sin(math.tau * i / 14))
                  for i in range(15)]
        for i, coat in enumerate(((0.86, 0.56, 0.18), (0.22, 0.54, 0.52), (0.72, 0.28, 0.30))):
            child = Body(Outfit(coat, (0.36, 0.28, 0.22), hat_color=(0.46 - i * 0.12, 0.28 - i * 0.06, 0.14), scale=0.62))
            self.people.append(Walker(child, circle, 2.2, i * 1.3))

    def _add_workers(self, village):
        coats = ((0.84, 0.74, 0.52), (0.50, 0.26, 0.36), (0.30, 0.42, 0.30))
        for index, ((x, z, yaw, _), coat) in enumerate(zip(village.stalls, coats)):
            merchant = self._villager(coat, hat="straw" if index == 0 else None, hat_color=self.straw if index == 0 else (0.30, 0.18, 0.10))
            behind = 0.35
            self.people.append(Worker(merchant, x - behind * math.sin(yaw), z - behind * math.cos(yaw), yaw,
                                      "wave" if index == 1 else "chat", index * 1.7))
        smith_x, smith_z = village.smithy_spot
        smith = self._villager((0.38, 0.24, 0.16), hat_color=(0.16, 0.11, 0.09), prop="hammer")
        self.people.append(Worker(smith, smith_x - 0.8, smith_z - 0.1, math.pi, "hammer", fixed_height=0.06))
        tavern_x, tavern_z = village.tavern_spot
        for offset, yaw, coat, phase in ((-1.5, math.pi / 2, (0.26, 0.44, 0.50), 0), (-0.5, -math.pi / 2, (0.70, 0.36, 0.22), 2)):
            self.people.append(Worker(self._villager(coat, hat_color=(0.40, 0.22, 0.12)),
                                      tavern_x + offset, tavern_z + 4.2, yaw, "chat", phase))

    def _add_guards(self, castle):
        gate_z = castle.terrain.castle_center[1] + 13.0
        for side in (-1, 1):
            self.people.append(Worker(self._guard("shield_spear"), side * 2.7, gate_z, 0.0, "stand", side))
        for index, (start, end) in enumerate(castle.patrols):
            route = [(start[0], start[2]), (end[0], end[2])]
            self.people.append(Walker(self._guard(), route, 0.8, index * 2.1, fixed_height=start[1]))

    def _create_rider(self):
        route = [(0.1, 66), (0.1, 20), (0.1, -11)]
        body = self._guard("shield_spear")
        return Rider(body, Walker(body, route, 2.4, 10))

    def update(self, dt):
        for person in self.people:
            person.update(dt)
        self.rider.update(dt)
