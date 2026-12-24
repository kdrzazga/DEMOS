import math

import numpy

from lib.animals.dragon import catmull_rom, normalized, unit_or_fallback
from lib.fantasy.anatomy import smoothstep
from lib.fantasy.human_head import HumanHead, bell, groove_along, mixed


def angular_lobe(angle, center, width):
    offset = (angle - center + math.pi) % (2.0 * math.pi) - math.pi
    return numpy.exp(-(offset / width) ** 2)


def ripple(along, center, width):
    return numpy.exp(-((along - center) / width) ** 2)


def outward_from(grid, centers):
    return unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))


class HairLock:

    def __init__(self, generator, hairs, spread, frizz, sides):
        self.generator = generator
        self.hairs = hairs
        self.spread = spread
        self.frizz = frizz
        self.sides = sides
        self.tip_share = 0.18

    def build(self, mesh, guide, radius, color):
        generator = self.generator
        rings = 2 * len(guide)
        middle = catmull_rom(guide, rings)
        progress = numpy.linspace(0.0, 1.0, rings)
        tangents = normalized(numpy.gradient(middle, axis=0))
        sideways = normalized(numpy.cross(tangents, normalized(generator.normal(0.0, 1.0, 3))))
        upward = numpy.cross(sideways, tangents)
        turn = generator.uniform(0.0, 2.0 * math.pi, self.hairs)[:, None]
        reach = self.spread * numpy.sqrt(generator.uniform(0.0, 1.0, self.hairs))[:, None]
        waves = generator.uniform(3.0, 9.0, self.hairs)[:, None]
        reach = reach * (0.6 + 0.4 * progress) + self.frizz * progress * numpy.sin(progress * waves + turn)
        centers = (middle + (reach * numpy.cos(turn + progress))[..., None] * sideways
                   + (reach * numpy.sin(turn + progress))[..., None] * upward)
        around = numpy.arange(self.sides) * 2.0 * math.pi / self.sides
        spokes = (numpy.cos(around)[None, :, None] * sideways[:, None, :]
                  + numpy.sin(around)[None, :, None] * upward[:, None, :])
        thickness = radius * (1.0 - (1.0 - self.tip_share) * progress ** 1.5)
        shades = (color * generator.uniform(0.75, 1.25, (self.hairs, 1, 1, 1))
                  * (0.70 + 0.40 * progress)[None, :, None, None])
        first = mesh.vertex_count
        grid = centers[:, :, None, :] + thickness[None, :, None, None] * spokes
        mesh.add_vertices(grid, numpy.broadcast_to(spokes, grid.shape), numpy.broadcast_to(shades, grid.shape))
        columns = self.sides
        ring = (numpy.arange(self.hairs)[:, None, None] * rings * columns
                + numpy.arange(rings - 1)[None, :, None] * columns)
        side = numpy.arange(columns)[None, None, :]
        corner, following = ring + side, ring + (side + 1) % columns
        quads = numpy.stack((corner, corner + columns, following, following, corner + columns, following + columns),
                            axis=-1)
        mesh.indices.append((first + quads).reshape(-1).astype(numpy.uint32))
        return numpy.tile(numpy.repeat(progress, columns), self.hairs)


class TorsoDetail:

    def __init__(self):
        self.ring_count = 176
        self.segment_count = 184
        self.clavicle = ((0.016, 1.468), (0.09, 1.480), (0.175, 1.492))
        self.clavicle_height = 0.0050
        self.notch_depth = 0.0050
        self.navel = (0.0, 1.085)
        self.navel_depth = 0.0075
        self.spine_depth = 0.0070
        self.erector_height = 0.0050
        self.blade_center = (0.088, 1.355)
        self.blade_height = 0.0080
        self.blade_edge = ((0.050, 1.42), (0.060, 1.35), (0.088, 1.285))
        self.rib_heights = (1.275, 1.243, 1.211, 1.180)
        self.rib_height = 0.0016
        self.darkening = 0.16

    def rings(self, length):
        return self.ring_count

    def segments(self, widths, heights):
        return self.segment_count

    def displace(self, grid, centers, widths, heights, around):
        across, height = numpy.abs(grid[..., 0]), grid[..., 1]
        facing = numpy.cos(around)[None, :]
        front, back = smoothstep(facing / 0.35), smoothstep(-facing / 0.35)
        clavicle = groove_along(across, height, self.clavicle, 0.0080)
        above_clavicle = groove_along(across, height - 0.018, self.clavicle, 0.0090)
        notch = bell(across, height, (0.0, 1.476), (0.012, 0.012))
        navel = bell(across, height, self.navel, (0.0075, 0.0062))
        belly_line = groove_along(across, height, ((0.0, 1.30), (0.0, 1.11)), 0.0060)
        ribs = sum(groove_along(across, height, ((0.105, rib), (0.160, rib - 0.022)), 0.0065)
                   for rib in self.rib_heights)
        spine = numpy.exp(-(across / 0.011) ** 2) * smoothstep((height - 0.98) / 0.06) * (
                1.0 - smoothstep((height - 1.43) / 0.05))
        erectors = bell(across, height, (0.034, 1.13), (0.018, 0.14))
        blades = bell(across, height, self.blade_center, (0.036, 0.055))
        blade_edges = groove_along(across, height, self.blade_edge, 0.0060)
        relief = front * (self.clavicle_height * clavicle - 0.0030 * above_clavicle - self.notch_depth * notch
                          - self.navel_depth * navel - 0.0014 * belly_line + self.rib_height * ribs)
        relief = relief + back * (self.erector_height * erectors + self.blade_height * blades
                                  - self.spine_depth * spine - 0.0035 * blade_edges)
        shadow = front * (1.8 * navel + 0.7 * notch + 0.5 * above_clavicle + 0.3 * belly_line) + back * (
                spine + 0.8 * blade_edges)
        shade = 1.0 - self.darkening * numpy.clip(shadow, 0.0, 2.2)
        return grid + outward_from(grid, centers) * relief[..., None], shade


class ArmRelief:

    def __init__(self, side, cap_rings):
        self.side = side
        self.cap_rings = cap_rings
        self.vein_height = 0.0015
        self.veins = ((0.35, 0.40, 9.0, 0.0, (0.56, 0.95)), (1.15, 0.30, 11.0, 2.0, (0.58, 0.97)),
                      (-0.55, 0.28, 8.0, 4.0, (0.57, 0.90)), (0.25, 0.22, 10.0, 1.0, (0.22, 0.54)))
        self.surface = None

    def progress(self, count):
        steps = numpy.arange(count) - self.cap_rings
        return numpy.clip(steps / (count - 1.0 - 2.0 * self.cap_rings), 0.0, 1.0)[:, None]

    def vein_ridges(self, along, angle):
        ridges = numpy.zeros(numpy.broadcast(along, angle).shape)
        for start, swing, waves, phase, (first, last) in self.veins:
            path = start + swing * numpy.sin(along * waves + phase)
            window = smoothstep((along - first) / 0.05) * smoothstep((last - along) / 0.05)
            ridges = numpy.maximum(ridges, angular_lobe(angle, path, 0.060) * window)
        return ridges

    def displace(self, grid, centers, widths, heights, around):
        along = self.progress(len(centers))
        angle = numpy.arctan2(-self.side * numpy.sin(around), numpy.cos(around))[None, :]
        veins = self.vein_ridges(along, angle)
        parting = ripple(along, 0.31, 0.10) * (angular_lobe(angle, 1.50, 0.15) + angular_lobe(angle, -1.55, 0.15))
        deltoid_edge = ripple(along, 0.205, 0.022) * angular_lobe(angle, 1.5, 0.75)
        crease = ripple(along, 0.525, 0.006) * angular_lobe(angle, 0.0, 0.8)
        elbow = ripple(along, 0.545, 0.022) * angular_lobe(angle, math.pi, 0.42)
        relief = (0.0100 * ripple(along, 0.10, 0.085) * angular_lobe(angle, 1.5, 1.1)
                  + 0.0110 * ripple(along, 0.31, 0.095) * angular_lobe(angle, -0.1, 0.75)
                  + 0.0090 * ripple(along, 0.28, 0.11) * angular_lobe(angle, 3.0, 0.80)
                  + 0.0080 * ripple(along, 0.64, 0.075) * angular_lobe(angle, 1.05, 0.70)
                  + 0.0055 * ripple(along, 0.66, 0.090) * angular_lobe(angle, -1.2, 0.80)
                  + 0.0045 * elbow + 0.0035 * ripple(along, 0.965, 0.016) * angular_lobe(angle, 2.4, 0.35)
                  - 0.0035 * parting - 0.0030 * deltoid_edge - 0.0016 * crease + self.vein_height * veins)
        folds = elbow * (0.5 + 0.5 * numpy.sin(along * 620.0))
        shade = 1.0 - 0.14 * numpy.clip(parting + deltoid_edge + 1.4 * crease + folds, 0.0, 1.5) - 0.07 * veins
        self.surface = grid + outward_from(grid, centers) * relief[..., None]
        return self.surface, shade


class BaggyFolds:

    def __init__(self, side, long_depth, bunches, gathers):
        self.side = side
        self.long_depth = long_depth
        self.bunches = bunches
        self.gathers = gathers
        self.long_folds = 7.0
        self.seam_depth = 0.0022
        self.darkening = 0.30
        self.surface = None

    def displace(self, grid, centers, widths, heights, around):
        along = numpy.linspace(0.0, 1.0, len(centers))[:, None]
        angle = -self.side * around[None, :]
        long_wave = numpy.sin(self.long_folds * angle + 1.3 * numpy.sin(3.0 * angle + 2.5 * along) + 2.0 * along)
        relief = self.long_depth * (0.45 + 0.55 * along) * long_wave
        shadow = 0.45 * (0.5 - 0.5 * long_wave) * numpy.ones_like(along)
        for center, width, depth, waves in self.bunches:
            slant = 2.2 * numpy.sin(angle + center * 5.0) + 0.9 * numpy.sin(2.0 * angle + center * 9.0)
            wave = numpy.sin(along * waves + slant)
            wave = numpy.sign(wave) * numpy.abs(wave) ** 0.75
            strength = ripple(along, center, width)
            relief = relief + depth * strength * wave
            shadow = shadow + strength * (0.5 - 0.5 * wave)
        relief = relief + self.gathers * numpy.sin(24.0 * angle) * smoothstep((along - 0.94) / 0.05)
        seam = angular_lobe(angle, math.pi / 2.0, 0.030) + angular_lobe(angle, -math.pi / 2.0, 0.030)
        relief = relief - self.seam_depth * seam
        shade = 1.0 - self.darkening * numpy.clip(shadow + 0.8 * seam, 0.0, 1.2)
        self.surface = grid + outward_from(grid, centers) * relief[..., None]
        return self.surface, shade

    def rings(self, length):
        return 0

    def segments(self, widths, heights):
        return 0

    def columns(self, angles):
        count = self.surface.shape[1] - 1
        return numpy.round(-self.side * numpy.asarray(angles) / (2.0 * math.pi) * count).astype(numpy.int64) % count

    def rows(self, fractions):
        return numpy.round(numpy.asarray(fractions) * (len(self.surface) - 1)).astype(numpy.int64)

    def outward(self, rows, points):
        return unit_or_fallback(points - self.surface[rows][:, :-1].mean(axis=1), numpy.zeros(3))

    def path(self, fractions, angles, lift):
        rows = self.rows(fractions)
        points = self.surface[rows, self.columns(angles)]
        return points + self.outward(rows, points) * lift


class PazureHead(HumanHead):

    def configure(self):
        self.columns = 217
        self.wrinkles = 0.45
        self.brow_ridge = 0.0066
        self.nose_hook = 0.0012
        self.nose_widths = tuple((height, width * 1.10) for height, width in self.nose_widths)
        self.nostril_flare = 0.0092
        self.cheekbone = 0.0055
        self.cheek_hollow = 0.0030
        self.chin_ball = 0.0060
        self.larynx = 0.0050
        self.width_profile = ((-0.115, 0.080), (-0.09, 0.066), (-0.06, 0.059), (-0.03, 0.057), (-0.012, 0.057),
                              (0.012, 0.058), (0.03, 0.062), (0.05, 0.065), (0.08, 0.069), (0.11, 0.074),
                              (0.135, 0.077), (0.16, 0.080), (0.24, 0.080))
        self.eye_opening = (0.0120, 0.0042, 0.0034)
        self.iris_radius = 0.0064
        self.pupil_radius = 0.0025
        self.sclera_color = (0.84, 0.80, 0.74)
        self.flush_color = (0.62, 0.33, 0.25)
        self.flush = 0.30
        self.brow_hairs = 210
        self.brow_hair_length = 0.012
        self.brow_thickness = 0.0044
        self.brow_curve = ((0.009, 0.1350), (0.022, 0.1395), (0.036, 0.1420), (0.051, 0.1370))
        self.stubble = (0.13, 0.085, 0.06)
        self.stubble_share = 0.62
        self.beard_line = ((0.0, 0.036), (0.28, 0.037), (0.42, 0.058), (0.70, 0.066), (1.00, 0.078), (1.30, 0.100),
                           (1.50, 0.120), (1.62, 0.120))
        self.beard_reach = 1.62
        self.beard_bottom = -0.018

    def beard_mask(self, across, height, azimuth):
        reach = numpy.abs(azimuth)
        line = numpy.interp(reach, *zip(*self.beard_line))
        beard = (smoothstep((line - height) / 0.007 + 0.5) * smoothstep((height - self.beard_bottom) / 0.010)
                 * smoothstep((self.beard_reach - reach) / 0.10))
        mustache = self.mustache_mask(across, height) * (reach < 1.0)
        mouth = bell(numpy.abs(across), height, (0.0, self.mouth_height), (0.030, 0.0105))
        return numpy.maximum(beard * (1.0 - smoothstep((mouth - 0.35) / 0.2)), mustache)

    def mustache_mask(self, across, height):
        distance = numpy.abs(across)
        middle = 0.0625 - 7.0 * numpy.clip(distance - 0.010, 0.0, None) ** 2
        return (smoothstep((0.0048 - numpy.abs(height - middle)) / 0.0022) * smoothstep((0.033 - distance) / 0.005)
                * smoothstep((distance - 0.0015) / 0.002))

    def painted(self):
        colors = super().painted()
        mask = self.beard_mask(self.local[..., 0], self.local[..., 1], self.azimuth[None, :])
        return mixed(colors, self.stubble, self.stubble_share * mask * (1.0 - self.masks["lip"]))

    def scalp_rise(self, height):
        return height - self.hairline_heights()[None, :]

    def jaw_share(self, points):
        _, height, depth = ((points - self.origin) / self.scale).T
        cheek = smoothstep((self.mouth_height - height) / 0.03 + 0.5)
        throat = smoothstep((height - self.neck_top) / 0.035)
        return cheek * smoothstep((depth - 0.005) / 0.045) * throat
