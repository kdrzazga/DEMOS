import math

import numpy

from lib.animals.dragon import catmull_rom, normalized
from lib.fantasy.anatomy import smoothstep
from lib.fantasy.gargoyle import Gargoyle, GargoyleModel
from lib.fantasy.gpu_mesh import SwiftFigure
from lib.fantasy.pazure import Pazure
from lib.fantasy.rig import both_sides, side_name, sided


def blended_turn(start, end, share):
    return start + math.remainder(end - start, 2.0 * math.pi) * share


def steady_progress(fraction, ramp):
    fraction = min(max(fraction, 0.0), 1.0)
    if fraction < ramp:
        return fraction ** 2 / (2.0 * ramp * (1.0 - ramp))
    if fraction > 1.0 - ramp:
        return 1.0 - (1.0 - fraction) ** 2 / (2.0 * ramp * (1.0 - ramp))
    return (fraction - ramp / 2.0) / (1.0 - ramp)


class SneakRoute:

    def __init__(self, step_length):
        self.waypoints = ((-10.0, 5.0), (-6.0, 2.4), (-2.0, 4.0), (1.8, 1.0), (5.6, 2.2), (9.0, -0.6))
        self.samples_per_leg = 80
        self.speed = 0.74
        self.first_wait = 3.0
        self.hiding_seconds = 2.6
        self.easing_seconds = 0.8
        self.standoff_seconds = 13.0
        self.ramp = 0.16
        legs = len(self.waypoints) - 1
        points = catmull_rom([(x, 0.0, z) for x, z in self.waypoints], legs * self.samples_per_leg + 1)
        self.points = points[:, (0, 2)]
        steps = numpy.linalg.norm(numpy.diff(self.points, axis=0), axis=1)
        self.distances = numpy.concatenate(((0.0,), numpy.cumsum(steps)))
        self.stops = self.distances[::self.samples_per_leg]
        self.legs = []
        self.step_counts = []
        start = self.first_wait
        for first, last in zip(self.stops[:-1], self.stops[1:]):
            end = start + (last - first) / self.speed + self.easing_seconds
            self.legs.append((start, end))
            self.step_counts.append(max(1, round((last - first) / step_length)))
            start = end + self.hiding_seconds
        self.standoff = self.legs[-1][1]
        self.duration = self.standoff + self.standoff_seconds
        tangents = numpy.gradient(self.points, axis=0)
        self.headings = numpy.unwrap(numpy.arctan2(tangents[:, 0], tangents[:, 1]))

    def progress(self, seconds):
        distance, steps, stride = 0.0, 0.0, 2.0 * self.stops[1] / self.step_counts[0]
        for (start, end), first, last, count in zip(self.legs, self.stops[:-1], self.stops[1:], self.step_counts):
            if seconds < start:
                break
            share = steady_progress((seconds - start) / (end - start), self.ramp)
            distance = first + (last - first) * share
            stride = 2.0 * (last - first) / count
            steps += count * share
        return distance, steps / 2.0, stride

    def walking(self, seconds):
        return max(float(smoothstep((seconds - start + 0.1) / 0.6) * smoothstep((end + 0.1 - seconds) / 0.6))
                   for start, end in self.legs)

    def place(self, seconds):
        distance, _, _ = self.progress(seconds)
        return tuple(float(numpy.interp(distance, self.distances, self.points[:, axis])) for axis in (0, 1))

    def heading(self, seconds):
        distance, _, _ = self.progress(seconds)
        return float(numpy.interp(distance, self.distances, self.headings))

    def stop_place(self, stage):
        return self.points[stage * self.samples_per_leg]


class SneakingGait:

    def __init__(self, model, route, scale):
        self.route = route
        self.scale = scale
        hip, knee, ankle = (numpy.asarray(point) for point in (model.hip, model.knee, model.ankle))
        self.thigh_length = float(numpy.linalg.norm((knee - hip)[1:]))
        self.shin_length = float(numpy.linalg.norm((ankle - knee)[1:]))
        self.thigh_rest = math.atan2(knee[2] - hip[2], hip[1] - knee[1])
        self.shin_rest = math.atan2(ankle[2] - knee[2], knee[1] - ankle[1])
        self.stance_share = 0.60
        self.foot_lift = 0.13
        self.sneaking_hips = 0.655
        self.hiding_hips = 0.50
        self.standing_hips = 0.735
        self.pelvis_lean = 9.0
        self.releases = ()
        self.duration = route.duration
        self.watched = {}

    def foot_target(self, phase, stride):
        phase = phase % 1.0
        reach = 0.5 * self.stance_share * stride
        if phase < self.stance_share:
            return reach - 2.0 * reach * phase / self.stance_share, 0.0, 0.0
        swing = (phase - self.stance_share) / (1.0 - self.stance_share)
        ahead = -reach + 2.0 * reach * float(smoothstep(swing))
        return ahead, self.foot_lift * math.sin(math.pi * swing) ** 1.2, 24.0 * math.sin(math.pi * swing) * (1.0 - swing)

    def leg(self, pose, side, target, hips, lean):
        ahead, lift, toe_down = target
        drop = hips - lift
        thigh, shin = self.thigh_length, self.shin_length
        reach = min(math.hypot(ahead, drop), 0.995 * (thigh + shin))
        toward = math.atan2(ahead, drop)
        at_hip = math.acos((thigh ** 2 + reach ** 2 - shin ** 2) / (2.0 * thigh * reach))
        at_knee = math.acos((thigh ** 2 + shin ** 2 - reach ** 2) / (2.0 * thigh * shin))
        thigh_ahead = toward + at_hip
        shin_ahead = thigh_ahead - (math.pi - at_knee)
        thigh_pitch = -math.degrees(thigh_ahead - self.thigh_rest)
        shin_pitch = -math.degrees(shin_ahead - self.shin_rest)
        sided(pose, "thigh", side, thigh_pitch - lean)
        sided(pose, "shin", side, shin_pitch - thigh_pitch)
        sided(pose, "foot", side, toe_down - shin_pitch)

    def pose_at(self, seconds):
        route = self.route
        _, cycle, stride = route.progress(seconds)
        stride = stride / self.scale
        walking = route.walking(seconds)
        rising = float(smoothstep((seconds - route.standoff - 0.6) / 1.4))
        hiding = (1.0 - walking) * (1.0 - rising)
        breath = math.sin(seconds * 2.4)
        step = math.sin(2.0 * math.pi * cycle)
        bob = 0.012 * math.cos(4.0 * math.pi * cycle) * walking
        hips = (self.sneaking_hips + (self.hiding_hips - self.sneaking_hips) * hiding
                + (self.standing_hips - self.sneaking_hips) * rising + bob)
        lean = self.pelvis_lean * (1.0 - 0.8 * rising)
        pose = {"pelvis": (lean, 0.0, 0.0)}
        for side, offset in ((1.0, 0.0), (-1.0, 0.5)):
            self.leg(pose, side, self.foot_target(cycle + offset, stride), hips, lean)
        chest = 24.0 + 9.0 * hiding - 20.0 * rising + 1.2 * breath
        watch = self.watched.get("turn", 0.0)
        chest_turn = 6.0 * step * walking + 0.35 * watch
        pose["chest"] = (chest, chest_turn, 0.0)
        pose["head"] = (-0.80 * (chest + lean), 0.60 * watch - 6.0 * step * walking, 0.0)
        self.arms(pose, step * walking, hiding, rising, breath)
        self.fire(pose, seconds)
        return pose, 0.0

    def arms(self, pose, step, hiding, rising, breath):
        for side in (1.0, -1.0):
            upper = -30.0 - 13.0 * side * step - 14.0 * hiding + 1.5 * breath
            fore = -62.0 + 9.0 * side * step - 22.0 * hiding
            upper += (-48.0 - upper) * rising
            fore += (-78.0 - fore) * rising
            sided(pose, "upper_arm", side, upper, 0.0, 10.0 + 14.0 * rising)
            sided(pose, "forearm", side, fore)

    def fire_strength(self, seconds):
        return float(smoothstep((seconds - self.route.standoff - 3.4) / 1.6))

    def fire(self, pose, seconds):
        strength = self.fire_strength(seconds)
        for side in (1.0, -1.0):
            pose[side_name("fire_charge", side)] = (strength, 0.0, 0.0)


class NothingToHit:

    def __init__(self):
        self.center = numpy.array((0.0, 1.35, 3.6))

    def clear_scorch(self):
        pass

    def scorch(self, point):
        pass

    def crossing(self, start, end):
        return None

    def render(self):
        pass


class SneakingPazure(Pazure):

    def __init__(self, height, route):
        super().__init__(height)
        self.route = route
        self.choreography = SneakingGait(self.model, route, self.scale())
        self.target = NothingToHit()
        self.fireballs.target = self.target
        self.fire_light_color = numpy.array((1.0, 0.55, 0.20))
        self.fire_light_attenuation_around = (0.5, 0.0, 0.32)
        self.watch_limit = 62.0

    def look_at(self, place, seconds):
        x, z = self.route.place(seconds)
        bearing = math.atan2(place[0] - x, place[2] - z)
        turn = math.degrees(math.remainder(bearing - self.route.heading(seconds), 2.0 * math.pi))
        return min(max(turn, -self.watch_limit), self.watch_limit)

    def whereabouts(self, seconds, ground):
        x, z = self.route.place(seconds)
        return x, float(ground(x, z)), z

    def act(self, story_seconds, seconds, position, turn):
        self.position = position
        self.yaw = self.route.heading(story_seconds)
        self.choreography.watched["turn"] = turn
        self.seconds += seconds
        self.act_seconds = story_seconds
        self.pose()
        self.fireballs.update(seconds)

    def fire_lights(self):
        strength = max(self.charges.values())
        if strength < 0.05:
            return []
        middle = sum(self.palm_point(side) for side in self.charges) / 2.0 * self.scale()
        cosine, sine = math.cos(self.yaw), math.sin(self.yaw)
        ahead = numpy.array((middle[0] * cosine + middle[2] * sine, middle[1] + 0.2,
                             middle[2] * cosine - middle[0] * sine))
        return [(numpy.asarray(self.position) + ahead,
                 self.fire_light_color * strength * 1.3 * self.fireballs.flicker(0.0),
                 self.fire_light_attenuation_around)]


def thinned(arrays, bones, cell):
    positions, normals, colors, indices = arrays
    labels, overrides, targets = bones
    places = numpy.floor(positions / cell).astype(numpy.int64)
    facing = (normals > 0.0) @ numpy.array((1, 2, 4))
    keys = numpy.column_stack((places, facing, labels, targets))
    keys = keys - keys.min(axis=0)
    single = numpy.ravel_multi_index(tuple(keys.T), tuple(keys.max(axis=0) + 1))
    _, kept, renumbered = numpy.unique(single, return_index=True, return_inverse=True)
    triangles = renumbered.reshape(-1)[indices].reshape(-1, 3)
    first, second, third = triangles.T
    whole = (first != second) & (second != third) & (third != first)
    indices = numpy.ascontiguousarray(triangles[whole].reshape(-1).astype(numpy.uint32))
    return ((positions[kept], normals[kept], colors[kept], indices),
            (labels[kept], overrides[kept], targets[kept]))


class WingedGargoyleModel(GargoyleModel):

    def configure(self):
        super().configure()
        self.wing_scale = 0.62
        self.body_cell = 0.011
        self.wing_cell = 0.016

    def build(self):
        super().build()
        self.body, self.body_bones = thinned(self.body, self.body_bones, self.body_cell)
        self.wings, self.wing_bones = thinned(self.wings, self.wing_bones, self.wing_cell)
        self.prepare_wing_hinges()

    def attach_wings_to_chest(self):
        _, overrides, _ = self.wing_bones
        overrides[:] = 1.0


class Leap:

    def __init__(self, start, end, origin, landing, height):
        self.start = start
        self.end = end
        self.origin = numpy.asarray(origin, dtype=numpy.float64)
        self.landing = numpy.asarray(landing, dtype=numpy.float64)
        self.height = height

    def fraction(self, seconds):
        return min(max((seconds - self.start) / (self.end - self.start), 0.0), 1.0)

    def place(self, seconds):
        fraction = self.fraction(seconds)
        across = steady_progress(fraction, 0.25)
        place = self.origin + (self.landing - self.origin) * across
        place[1] += self.height * 4.0 * across * (1.0 - across)
        return place

    def airborne(self, seconds):
        fraction = self.fraction(seconds)
        return float(smoothstep(fraction / 0.22) * smoothstep((1.0 - fraction) / 0.25))

    def heading(self):
        span = self.landing - self.origin
        return math.atan2(span[0], span[2])


class HuntingGargoyle(SwiftFigure, Gargoyle):

    def __init__(self, height, model, number):
        self.flight = {"pelvis": (46.0, 0.0, 0.0), "chest": (8.0, 0.0, 0.0), "head": (-42.0, 0.0, 0.0)}
        both_sides(self.flight, "thigh", -8.0, 6.0)
        both_sides(self.flight, "shin", 6.0)
        both_sides(self.flight, "foot", 30.0)
        both_sides(self.flight, "upper_arm", -62.0, 0.0, 16.0)
        both_sides(self.flight, "forearm", -34.0)
        both_sides(self.flight, "hand", 0.0)
        self.airborne = 0.0
        self.head_turn = 0.0
        self.menace = 0.0
        self.number = number
        super().__init__(height, model)
        self.accelerate()
        self.eye_glow = 1.0
        self.flight_flap_degrees = 34.0
        self.flight_wingtip_degrees = 18.0
        self.wingbeats_per_second = 1.75
        self.head_limit = 58.0
        self.idle_interval = 4
        self.moving_interval = 2
        self.frames = number
        self.leaps = ()
        self.perched_yaws = ()
        self.foot_offset = self.measured_foot_offset()

    def measured_foot_offset(self):
        self.settled = False
        self.pose()
        positions = self.body_skin.positions
        touching = positions[:, 1] < self.ground + self.perch_contact_band
        return float(positions[touching, 2].mean()) * self.scale()

    def perch_angles(self):
        share = self.airborne
        angles = {}
        for name in {**self.perch, **self.flight}:
            perched = numpy.asarray(self.perch.get(name, (0.0, 0.0, 0.0)))
            flying = numpy.asarray(self.flight.get(name, (0.0, 0.0, 0.0)))
            angles[name] = tuple(perched + (flying - perched) * share)
        pitch, yaw, roll = angles["head"]
        angles["head"] = (pitch, yaw + 0.7 * self.head_turn, roll)
        pitch, yaw, roll = angles["chest"]
        angles["chest"] = (pitch, yaw + 0.3 * self.head_turn * (1.0 - share), roll)
        return angles

    def assign(self, leaps, perched_yaws):
        self.leaps = leaps
        self.perched_yaws = perched_yaws

    def whereabouts(self, seconds):
        stage = 0
        for number, leap in enumerate(self.leaps):
            if seconds >= leap.end:
                stage = number + 1
            elif seconds > leap.start:
                resting, landing = self.perched_yaws[number], self.perched_yaws[number + 1]
                fraction = leap.fraction(seconds)
                yaw = blended_turn(resting, leap.heading(), float(smoothstep(fraction / 0.25)))
                yaw = blended_turn(yaw, landing, float(smoothstep((fraction - 0.65) / 0.35)))
                return leap.place(seconds), yaw, leap.airborne(seconds)
        place = self.leaps[stage - 1].landing if stage else self.leaps[0].origin
        return place.copy(), self.perched_yaws[stage], 0.0

    def act(self, story_seconds, seconds, prey, menace):
        place, self.yaw, airborne = self.whereabouts(story_seconds)
        forward = numpy.array((math.sin(self.yaw), 0.0, math.cos(self.yaw)))
        self.position = tuple(place - forward * self.foot_offset * (1.0 - airborne))
        self.seconds += seconds
        self.frames += 1
        bearing = math.atan2(prey[0] - place[0], prey[2] - place[2])
        turn = math.degrees(math.remainder(bearing - self.yaw, 2.0 * math.pi))
        head_turn = min(max(turn, -self.head_limit), self.head_limit)
        still = airborne == 0.0 and self.airborne == 0.0 and menace == self.menace
        if self.frames % (self.idle_interval if still else self.moving_interval):
            return
        if still and abs(head_turn - self.head_turn) < 0.3:
            return
        self.airborne, self.menace, self.head_turn = airborne, menace, head_turn
        self.flap_phase = (story_seconds * self.wingbeats_per_second * 2.0 * math.pi + self.number) % (2.0 * math.pi)
        self.flap_degrees = self.flight_flap_degrees * airborne + 5.0 * menace
        self.wingtip_degrees = self.flight_wingtip_degrees * airborne + 5.0 * menace
        self.wing_spread = max(airborne, 0.8 * menace)
        self.settled = False
        self.pose()


class Hunt:

    def __init__(self, route, boulders, ground, gargoyles, camera_track, sun_direction):
        self.camera_times, self.camera_eyes = camera_track
        self.camera_clearance = 2.3
        self.leap_clearance = 1.9
        self.sunward = math.atan2(sun_direction[0], sun_direction[2])
        self.sentinel_stages = 2
        self.route = route
        self.ground = ground
        self.gargoyles = gargoyles
        self.ring_radii = (8.0, 6.8, 6.0, 5.2, 4.6, 2.9)
        self.ring_spreads = (2.2, 3.0, 3.8, 4.5, 5.4, 2.0 * math.pi)
        self.lowest_perch = 0.7
        self.highest_perch = 3.4
        self.search_reach = 2.6
        self.spacing = 1.7
        self.flight_speed = 2.9
        self.shortest_leap = 1.1
        self.perches = [numpy.array((rock.x, rock.top, rock.z)) for rock in boulders
                        if self.lowest_perch < rock.top - float(ground(rock.x, rock.z)) < self.highest_perch
                        and rock.reach < 1.5]
        self.boulders = boulders
        self.plan()

    def ring_place(self, stage, number):
        count = len(self.gargoyles)
        spread = self.ring_spreads[stage]
        share = (number + 0.5) / count - 0.5
        behind = self.route.headings[stage * self.route.samples_per_leg] + math.pi
        angle = (self.sunward if stage < self.sentinel_stages else behind) + spread * share
        x, z = self.route.stop_place(stage)
        radius = self.ring_radii[stage]
        return numpy.array((x + radius * math.sin(angle), 0.0, z + radius * math.cos(angle)))

    def on_ground(self, wanted):
        for push in numpy.linspace(0.0, 1.5, 16):
            for turn in numpy.linspace(0.0, 2.0 * math.pi, 12, endpoint=False):
                x, z = wanted[0] + push * math.cos(turn), wanted[2] + push * math.sin(turn)
                if all(math.hypot(x - rock.x, z - rock.z) > rock.reach + 0.35 for rock in self.boulders):
                    return numpy.array((x, float(self.ground(x, z)), z))
        return numpy.array((wanted[0], float(self.ground(wanted[0], wanted[2])), wanted[2]))

    def off_camera(self, place, stage):
        legs = self.route.legs
        first = legs[stage - 1][0] if stage else 0.0
        last = legs[stage][1] if stage < len(legs) else self.route.duration
        during = (self.camera_times >= first) & (self.camera_times <= last)
        distances = numpy.linalg.norm(self.camera_eyes[during] - (place + (0.0, 0.7, 0.0)), axis=1)
        return float(distances.min()) > self.camera_clearance

    def nearest_perch(self, wanted, taken, stage):
        if stage < len(self.route.legs):
            ranked = sorted(self.perches, key=lambda perch: math.hypot(perch[0] - wanted[0], perch[2] - wanted[2]))
            for perch in ranked:
                if math.hypot(perch[0] - wanted[0], perch[2] - wanted[2]) > self.search_reach:
                    break
                if self.off_camera(perch, stage) and all(numpy.linalg.norm(perch - other) > self.spacing
                                                         for other in taken):
                    return perch
        return self.on_ground(wanted)

    def plan(self):
        stages = len(self.ring_radii)
        spots = []
        for stage in range(stages):
            taken = []
            for number in range(len(self.gargoyles)):
                taken.append(self.nearest_perch(self.ring_place(stage, number), taken, stage))
            spots.append(taken)
        for number, gargoyle in enumerate(self.gargoyles):
            leaps, free = [], 0.0
            for stage in range(1, stages):
                origin, landing = spots[stage - 1][number], spots[stage][number]
                distance = float(numpy.linalg.norm(landing - origin))
                start, end = self.route.legs[stage - 1]
                begin = max(start + (end - start) * (0.15 + 0.70 * self.order(number, stage)), free + 0.4)
                lasting = max(self.shortest_leap, distance / self.flight_speed)
                leaps.append(self.clear_leap(begin, lasting, origin, landing, 0.8 + 0.16 * distance))
                free = leaps[-1].end
            gargoyle.assign(tuple(leaps), self.facing(spots, number))

    def clear_leap(self, begin, lasting, origin, landing, height):
        choices = [Leap(begin + delay, begin + delay + lasting, origin, landing, height + rise)
                   for rise in (0.0, 0.5, 1.0, 1.6) for delay in (0.0, 0.4, 0.8, 1.2)]
        for leap in choices:
            if self.leap_distance(leap) > self.leap_clearance:
                return leap
        return max(choices, key=self.leap_distance)

    def leap_distance(self, leap):
        during = (self.camera_times >= leap.start) & (self.camera_times <= leap.end)
        places = numpy.array([leap.place(seconds) for seconds in self.camera_times[during]]) + (0.0, 0.7, 0.0)
        return float(numpy.linalg.norm(self.camera_eyes[during] - places, axis=1).min())

    def order(self, number, stage):
        count = len(self.gargoyles)
        return ((number * 5 + stage * 2) % count) / count

    def facing(self, spots, number):
        yaws = []
        for stage, taken in enumerate(spots):
            x, z = self.route.stop_place(stage)
            yaws.append(math.atan2(x - taken[number][0], z - taken[number][2]))
        return tuple(yaws)

    def menace(self, seconds):
        return float(smoothstep((seconds - self.route.standoff - 1.6) / 1.5))

    def threat_turn(self, pazure, seconds):
        turns = []
        for gargoyle in self.gargoyles:
            place, _, airborne = gargoyle.whereabouts(seconds)
            x, z = self.route.place(seconds)
            nearness = 1.0 / max(math.hypot(place[0] - x, place[2] - z), 1.0) + 0.6 * airborne
            turns.append((nearness ** 4, pazure.look_at(place, seconds)))
        total = sum(weight for weight, _ in turns)
        toward = sum(weight * turn for weight, turn in turns) / total
        calm = 1.0 - float(smoothstep((seconds - self.route.standoff) / 1.2))
        sweep = 55.0 * math.sin((seconds - self.route.standoff) * 0.95)
        return toward * calm + sweep * (1.0 - calm)


class HuntCamera:

    def __init__(self, route, ground):
        self.route = route
        self.ground = ground
        self.lowest = 0.55
        self.shots = ((0.00, (-3.4, 1.7, 3.6), 0.75), (0.09, (-2.2, 1.2, 3.4), 0.75), (0.20, (0.6, 1.0, 3.5), 0.75),
                      (0.31, (3.2, 1.0, 2.2), 0.80), (0.42, (3.4, 1.15, 1.6), 0.80), (0.52, (0.6, 1.2, 3.6), 0.75),
                      (0.62, (-2.8, 1.15, 2.5), 0.85), (0.71, (-3.5, 1.1, 1.5), 1.05), (0.79, (-4.6, 1.0, 1.7), 1.15),
                      (0.87, (-4.6, 1.1, 3.6), 1.25), (0.94, (-5.0, 1.3, 4.2), 1.35), (1.00, (-5.6, 1.6, 4.8), 1.45))

    def keyframes(self):
        frames = []
        for share, offset, target_height in self.shots:
            seconds = share * self.route.duration
            x, z = self.route.place(seconds)
            level = float(self.ground(x, z))
            eye_x, eye_z = x + offset[0], z + offset[2]
            eye_y = max(level + offset[1], float(self.ground(eye_x, eye_z)) + self.lowest)
            frames.append((seconds, (eye_x, eye_y, eye_z), (x, level + target_height, z)))
        return frames
