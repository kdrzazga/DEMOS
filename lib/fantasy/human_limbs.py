import math

import numpy

from lib.animals.dragon import catmull_rom, normalized, unit_or_fallback
from lib.animals.shark import hermite_profile
from lib.fantasy.anatomy import smoothstep
from lib.fantasy.rig import mirrored, side_name


class PalmRelief:

    def __init__(self):
        self.tendon_height = 0.0013
        self.tendon_width = 0.0028
        self.tendon_fan = (0.25, 0.70)
        self.palm_hollow = 0.0030
        self.vein_height = 0.0007

    def displace(self, grid, centers, widths, heights, around):
        along = numpy.linspace(0.0, 1.0, len(centers))[:, None]
        across = numpy.sin(around)[None, :]
        backside = smoothstep(-numpy.cos(around)[None, :] / 0.4)
        palmside = smoothstep(numpy.cos(around)[None, :] / 0.4)
        narrow, wide = self.tendon_fan
        fan = narrow + (wide - narrow) * along
        width = self.tendon_width / widths.max()
        tendons = sum(numpy.exp(-((across - fan * place) / width) ** 2) for place in (-1.0, -0.33, 0.33, 1.0))
        veins = numpy.exp(-((across - 0.35 * numpy.sin(along * 7.0)) / (0.8 * width)) ** 2)
        swelling = numpy.sin(math.pi * numpy.clip(along * 1.05, 0.0, 1.0))
        hollow = numpy.exp(-(across / 0.45) ** 2) * swelling
        relief = (backside * (self.tendon_height * tendons * smoothstep(along / 0.3) + self.vein_height * veins
                              * swelling) - palmside * self.palm_hollow * hollow)
        outward = unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))
        shade = 1.0 - 0.16 * backside * (1.0 - numpy.clip(tendons, 0.0, 1.0)) * swelling - 0.12 * palmside * hollow
        return grid + outward * relief[..., None], shade


class ClothCreases:

    def __init__(self, joints, amplitude):
        self.joints = joints
        self.amplitude = amplitude
        self.spread = 0.09
        self.waves = 62.0
        self.drape = 0.25
        self.darkening = 0.28
        self.front_crease = 0.0

    def displace(self, grid, centers, widths, heights, around):
        along = numpy.linspace(0.0, 1.0, len(centers))[:, None]
        around = around[None, :]
        strength = self.drape + sum(numpy.exp(-((along - joint) / self.spread) ** 2) for joint in self.joints)
        slant = 1.3 * numpy.sin(around + 0.6) + 0.7 * numpy.sin(2.0 * around + 2.0)
        wave = 0.65 * numpy.sin(along * self.waves + slant * 2.0) + 0.35 * numpy.sin(along * self.waves * 1.7
                                                                                 - slant * 3.0 + 1.0)
        crease = self.front_crease * numpy.exp(-(numpy.sin(around / 2.0) / 0.06) ** 2)
        outward = unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))
        shade = 1.0 - self.darkening * numpy.clip(strength, 0.0, 1.0) * (0.5 - 0.5 * wave)
        return grid + outward * (self.amplitude * strength * wave + crease)[..., None], shade


class HumanLimbs:

    def configure_limbs(self):
        self.finger_offsets = (-0.027, -0.009, 0.009, 0.027)
        self.finger_scales = (0.85, 1.0, 0.95, 0.8)
        self.finger_lengths = (0.035, 0.026, 0.020)
        self.finger_radii = (0.0098, 0.0066)
        self.knuckle_swell = 0.0011
        self.finger_rings = 34
        self.finger_segments = 18
        self.nail_overhang = 0.003
        self.nail_width = 0.0052
        self.knuckle_flush = (0.72, 0.46, 0.46)
        self.knuckle_flush_share = 0.22
        self.sole = (0.05, 0.035, 0.03)
        self.shoe_length = (-0.055, 0.245)
        self.shoe_stations = ((0.0, 0.010, 0.050), (0.06, 0.027, 0.076), (0.20, 0.034, 0.100), (0.34, 0.034, 0.098),
                              (0.50, 0.036, 0.070), (0.68, 0.041, 0.052), (0.84, 0.034, 0.038), (0.95, 0.018, 0.028),
                              (1.0, 0.004, 0.018))
        self.trouser_creases = ClothCreases((0.0, 0.50, 0.98), 0.0030)
        self.trouser_creases.front_crease = 0.0030
        self.trouser_profile = ((0.0, 0.080, 0.084), (0.25, 0.072, 0.076), (0.48, 0.057, 0.060), (0.62, 0.056, 0.059),
                                (0.85, 0.050, 0.052), (1.0, 0.052, 0.055))

    def finger_path(self, start, heading, palm, lengths, curl, scale):
        points = [start]
        headings = []
        for length in lengths:
            heading = normalized(heading * math.cos(curl) + palm * math.sin(curl))
            headings.append(heading)
            points.append(points[-1] + heading * length * scale)
        return points, headings

    def finger(self, points, across, radii, nail):
        sculptor = self.sculptor
        steps = numpy.linalg.norm(numpy.diff(points, axis=0), axis=1)
        distances = numpy.concatenate(((0.0,), numpy.cumsum(steps))) / steps.sum()
        centers = catmull_rom(points, self.finger_rings)
        spans = numpy.linspace(0.0, len(points) - 1.0, self.finger_rings)
        along = numpy.interp(spans, numpy.arange(len(points)), distances)
        joints = distances[1:-1]
        swell = sum(numpy.exp(-((along - joint) / 0.075) ** 2) for joint in joints)
        thickness = radii[0] + (radii[1] - radii[0]) * along
        folds = sum(numpy.exp(-((along - joint - shift) / 0.012) ** 2) for joint in joints
                    for shift in (-0.035, 0.0, 0.035))
        blush = numpy.clip(swell + 0.7 * smoothstep((along - 0.85) / 0.15), 0.0, 1.0) * self.knuckle_flush_share
        skin = numpy.asarray(self.skin)
        colors = skin + (numpy.asarray(self.knuckle_flush) - skin) * blush[:, None]
        colors = colors * (1.0 - 0.16 * numpy.clip(folds, 0.0, 1.0))[:, None]
        domes = sculptor.dome_rings
        colors = numpy.concatenate((numpy.repeat(colors[:1], domes, axis=0), colors,
                                    numpy.repeat(colors[-1:], domes, axis=0)))[:, None, :]
        up_hint = tuple(across)
        sculptor.sweep(centers, 0.94 * thickness + 0.6 * self.knuckle_swell * swell,
                       thickness + self.knuckle_swell * swell, colors, up_hint=up_hint,
                       segments=self.finger_segments, cap_start=True, cap_end=True, mottle=0.03)
        heading = normalized(points[-1] - points[-2])
        back = -normalized(numpy.cross(across, heading))
        self.fingernail(points[-1], heading, back, across, radii[1], nail)

    def fingernail(self, tip, heading, back, across, radius, scale):
        count = 12
        along = numpy.linspace(-0.010, 0.0045 + self.nail_overhang, count) * scale
        progress = numpy.linspace(0.0, 1.0, count)
        bend = back * (radius * 0.80 - 0.0022 * progress ** 2 - 0.10 * self.nail_overhang * progress ** 3)[:, None]
        centers = tip + heading * along[:, None] + bend
        pointed = numpy.clip((self.nail_overhang - 0.004) / 0.008, 0.0, 1.0)
        width = self.nail_width * scale * numpy.minimum(1.0, (progress + 0.12) * 4.0) ** 0.5
        width = width * (1.0 - pointed * 0.92 * progress ** 1.8) * (1.0 - 0.25 * progress ** 6)
        nail = numpy.asarray(self.nail)
        moon = numpy.exp(-(progress / 0.16) ** 2)[:, None]
        colors = (nail * (1.0 + 0.35 * moon))[:, None, :]
        self.sculptor.sweep(centers, numpy.full(count, 0.0011), width, colors, up_hint=tuple(across), segments=14,
                            mottle=0.0)

    def build_hand(self, side):
        sculptor = self.sculptor
        wrist = numpy.asarray(self.wrists[side], dtype=numpy.float64)
        direction = normalized(self.hand_directions[side])
        palm = numpy.asarray(self.palm_normals[side], dtype=numpy.float64)
        palm = normalized(palm - direction * (palm @ direction))
        across = numpy.cross(direction, palm)
        curl = math.radians(self.finger_curls[side])
        spread = self.finger_spreads[side]
        thumb_side = self.thumb_sides[side]
        palm_center = wrist + direction * 0.04
        reach = numpy.linspace(-0.030, 0.088, 34)
        stations = (-0.030, 0.0, 0.025, 0.055, 0.078, 0.088)
        widths = hermite_profile(stations, (0.0250, 0.0255, 0.0350, 0.0400, 0.0375, 0.0330), reach)
        depths = hermite_profile(stations, (0.0200, 0.0185, 0.0165, 0.0150, 0.0118, 0.0085), reach)
        sculptor.sweep(wrist + direction * reach[:, None], widths, depths, self.skin, up_hint=tuple(palm), segments=48,
                       cap_start=True, cap_end=True, mottle=0.03, scales=PalmRelief())
        for offset, scale in zip(self.finger_offsets, self.finger_scales):
            root = palm_center + direction * 0.038 + across * (-thumb_side * offset)
            heading = normalized(direction + across * (-thumb_side * offset) * spread * 10.0)
            points, _ = self.finger_path(root, heading, palm, self.finger_lengths, curl, scale)
            base_radius, tip_radius = self.finger_radii
            self.finger(numpy.array(points), across, (base_radius * (0.75 + 0.25 * scale), tip_radius), scale)
            sculptor.ellipsoid(root - palm * 0.0035, direction, 0.0125, 0.0092, 0.0085, self.skin,
                               up_hint=tuple(palm), rings=12, segments=16, mottle=0.03)
        self.build_thumb(palm_center, direction, palm, across * thumb_side, curl)

    def build_thumb(self, palm_center, direction, palm, outward, curl):
        heading = normalized(direction * 0.6 + outward * 0.7 - palm * 0.2)
        root = palm_center + outward * 0.024 - direction * 0.022
        points = [root, palm_center + outward * 0.033 - direction * 0.004]
        for length in (0.030, 0.027):
            heading = normalized(heading * math.cos(curl * 0.6) + palm * math.sin(curl * 0.6))
            points.append(points[-1] + heading * length)
        nail_across = normalized(numpy.cross(heading, palm))
        self.finger(numpy.array(points), nail_across, (0.0135, 0.0078), 1.15)
        self.sculptor.ellipsoid(palm_center + outward * 0.020 - direction * 0.012 + palm * 0.006,
                                normalized(direction + outward * 0.5), 0.030, 0.015, 0.012, self.skin,
                                up_hint=tuple(palm), rings=20, segments=24, mottle=0.03)

    def build_leg(self, side):
        sculptor = self.sculptor
        hip, knee, ankle = (mirrored(point, side) for point in (self.hips, self.knees, self.ankles))
        self.use_bones(side_name("thigh", side), side_name("shin", side))
        knots, widths, depths = (numpy.array(column) for column in zip(*self.trouser_profile))
        along = numpy.linspace(0.0, 1.0, 110)
        centers = catmull_rom((hip, (hip + knee) / 2.0, knee, (knee + ankle) / 2.0, ankle), len(along))
        sculptor.sweep(centers, hermite_profile(knots, widths, along), hermite_profile(knots, depths, along),
                       self.trousers, up_hint=(0.0, 0.0, 1.0), segments=60, cap_start=True, mottle=0.04,
                       scales=self.trouser_creases)
        sculptor.ellipsoid(knee, (0.0, 1.0, 0.0), 0.055, 0.054, 0.057, self.trousers, rings=24, segments=36,
                           mottle=0.04)
        self.use_bones(side_name("shin", side), side_name("foot", side))
        self.build_shoe(ankle)

    def shoe_top(self, along):
        knots, _, tops = (numpy.array(column) for column in zip(*self.shoe_stations))
        return hermite_profile(knots, tops, numpy.atleast_1d(along))

    def build_shoe(self, ankle):
        sculptor = self.sculptor
        back, front = self.shoe_length
        along = 0.5 - 0.5 * numpy.cos(numpy.linspace(0.0, math.pi, 64))
        knots, widths, _ = (numpy.array(column) for column in zip(*self.shoe_stations))
        widths = numpy.maximum(hermite_profile(knots, widths, along), 0.002)
        tops = numpy.maximum(self.shoe_top(along), 0.012)
        arch = 0.010 * numpy.exp(-((along - 0.42) / 0.12) ** 2)
        depth = ankle[2] + back + (front - back) * along
        floor = 0.010 + arch
        centers = numpy.stack((numpy.full(len(along), ankle[0]), floor + (tops - floor) / 2.0, depth), axis=-1)
        sculptor.sweep(centers, widths, (tops - floor) / 2.0 + 0.002, self.boot, up_hint=(0.0, 1.0, 0.0), segments=44,
                       cap_start=True, cap_end=True, mottle=0.03)
        welt = centers.copy()
        welt[:, 1] = 0.009 + arch
        sculptor.sweep(welt, widths * 1.06, numpy.full(len(along), 0.0075), self.sole, up_hint=(0.0, 1.0, 0.0),
                       segments=32, cap_start=True, cap_end=True, mottle=0.05)
        heel = numpy.array((ankle[0], 0.0, ankle[2] - 0.018))
        sculptor.tube((heel + (0.0, 0.002, 0.0), heel + (0.0, 0.012, 0.0), heel + (0.0, 0.022, 0.0)),
                      ((0.0, 0.028, 0.034), (1.0, 0.030, 0.036)), self.sole, rings=8, segments=36,
                      up_hint=(0.0, 0.0, 1.0), cap_start=False, cap_end=False, mottle=0.04)
        sculptor.tube((ankle + (0.0, 0.055, 0.0), ankle + (0.0, 0.01, 0.0), ankle + (0.0, -0.035, 0.004)),
                      ((0.0, 0.042, 0.045), (0.5, 0.040, 0.046), (1.0, 0.034, 0.050)), self.boot, rings=20,
                      segments=36, up_hint=(0.0, 0.0, 1.0), cap_start=False, cap_end=False, mottle=0.03)
        for place in (0.40, 0.45, 0.50, 0.55):
            self.build_lace(ankle, place)

    def build_lace(self, ankle, place):
        back, front = self.shoe_length
        top = float(self.shoe_top(place)[0])
        depth = ankle[2] + back + (front - back) * place
        for lean in (-1.0, 1.0):
            points = [(ankle[0] + across, top + 0.0025 - 9.0 * across ** 2, depth + lean * across * 0.45)
                      for across in numpy.linspace(-0.016, 0.016, 5)]
            self.sculptor.tube(points, ((0.0, 0.0014, 0.0014), (1.0, 0.0014, 0.0014)), self.lace, rings=12, segments=8,
                               up_hint=(0.0, 1.0, 0.0), mottle=0.0)
