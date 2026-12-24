import math

import numpy
from OpenGL.GL import *

from demos.divided.dead_land import NightSky, flat_arrays, grid_triangles
from lib.animals.dragon import StatueMesh, mottling, normalized, surface_normals, unit_or_fallback
from lib.fantasy.anatomy import smoothstep
from lib.fantasy.fireballs import glow_disc
from lib.fantasy.human_head import mixed
from lib.fantasy.scenes.bridge import SineNoise
from lib.fantasy.sculpting import tuft_cloud


def begin_glow():
    glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT | GL_POINT_BIT)
    glDisable(GL_LIGHTING)
    glDisable(GL_FOG)
    glEnable(GL_BLEND)
    glDepthMask(GL_FALSE)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)


def draw_translucent(positions, colors, indices):
    glEnableClientState(GL_VERTEX_ARRAY)
    glEnableClientState(GL_COLOR_ARRAY)
    glVertexPointer(3, GL_FLOAT, 0, positions)
    glColorPointer(4, GL_FLOAT, 0, colors)
    glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
    glDisableClientState(GL_COLOR_ARRAY)
    glDisableClientState(GL_VERTEX_ARRAY)


class TwilightSky:

    def __init__(self, sun_direction, generator):
        self.sun_direction = normalized(sun_direction)
        self.radius = 40.0
        self.sun_distance = 36.0
        self.sun_radius = 1.9
        self.halo_radius = 12.0
        self.sun_core = (1.0, 0.90, 0.62)
        self.sun_rim = (1.0, 0.52, 0.16)
        self.halo_color = (1.0, 0.46, 0.16)
        self.zenith = numpy.array((0.075, 0.075, 0.17))
        self.middle = numpy.array((0.24, 0.15, 0.27))
        self.horizon = numpy.array((0.36, 0.20, 0.23))
        self.sunset = numpy.array((1.0, 0.44, 0.13))
        self.cloud_lit = numpy.array((1.0, 0.48, 0.26))
        self.cloud_dark = numpy.array((0.17, 0.11, 0.18))
        self.cloud_noise = SineNoise(generator, 6, 1.7, 2)
        self.ray_count = 26
        self.ray_reach = (13.0, 27.0)
        self.ray_strength = 0.20
        self.ray_angles = (numpy.arange(self.ray_count) + generator.uniform(-0.3, 0.3, self.ray_count)
                           ) * 2.0 * math.pi / self.ray_count
        self.ray_widths = generator.uniform(0.03, 0.10, self.ray_count)
        self.ray_lengths = generator.uniform(*self.ray_reach, self.ray_count)
        self.ray_rates = generator.uniform(0.10, 0.32, self.ray_count)
        self.ray_phases = generator.uniform(0.0, 2.0 * math.pi, self.ray_count)
        self.dome = self.build_dome()

    def build_dome(self):
        elevation = numpy.radians(numpy.linspace(-14.0, 90.0, 70))[:, None]
        azimuth = numpy.linspace(0.0, 2.0 * math.pi, 145)[None, :]
        directions = numpy.stack((numpy.cos(elevation) * numpy.cos(azimuth),
                                  numpy.sin(elevation) * numpy.ones_like(azimuth),
                                  numpy.cos(elevation) * numpy.sin(azimuth)), axis=-1)
        height = numpy.clip(directions[..., 1], 0.0, 1.0)
        toward_sun = numpy.clip(directions @ self.sun_direction, 0.0, 1.0)
        colors = mixed(numpy.broadcast_to(self.horizon, directions.shape), self.middle, smoothstep(height / 0.28))
        colors = mixed(colors, self.zenith, smoothstep((height - 0.12) / 0.6))
        warmth = toward_sun ** 3 * numpy.exp(-(height / 0.30) ** 2)
        colors = mixed(colors, self.sunset, 0.85 * warmth)
        overhead = height + 0.16
        streaks = self.cloud_noise(directions[..., 0] / overhead * 0.8, directions[..., 2] / overhead * 1.9)
        clouds = smoothstep((streaks - 0.02) / 0.35) * smoothstep((height - 0.03) / 0.08) * (
                1.0 - smoothstep((height - 0.55) / 0.35))
        lit = mixed(numpy.broadcast_to(self.cloud_dark, directions.shape), self.cloud_lit, toward_sun ** 2)
        colors = mixed(colors, lit, 0.62 * clouds)
        positions, colors = flat_arrays(directions * self.radius, numpy.clip(colors, 0.0, 1.0))
        return positions, colors, grid_triangles(*directions.shape[:2])

    def sun_axes(self):
        across = normalized(numpy.cross((0.0, 1.0, 0.0), -self.sun_direction))
        return self.sun_direction * self.sun_distance, across, numpy.cross(-self.sun_direction, across)

    def render(self, dusk, seconds):
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glDepthMask(GL_FALSE)
        glEnable(GL_BLEND)
        glPushMatrix()
        glTranslatef(*NightSky.eye())
        glBlendColor(0.0, 0.0, 0.0, dusk)
        glBlendFunc(GL_CONSTANT_ALPHA, GL_ONE_MINUS_CONSTANT_ALPHA)
        positions, colors, indices = self.dome
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, positions)
        glColorPointer(3, GL_FLOAT, 0, colors)
        glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        center, across, upward = self.sun_axes()
        self.render_rays(center, across, upward, dusk, seconds)
        glow_disc(center, self.halo_radius, self.halo_color, 0.55 * dusk, self.halo_color, across, upward, 48)
        glow_disc(center, self.sun_radius * 2.0, self.sun_rim, 0.85 * dusk, self.sun_rim, across, upward, 48)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self.render_sun(center, across, upward, dusk)
        glPopMatrix()
        glPopAttrib()

    def render_sun(self, center, across, upward, dusk):
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*self.sun_core, dusk)
        glVertex3f(*center)
        glColor4f(*self.sun_rim, dusk)
        for angle in numpy.linspace(0.0, 2.0 * math.pi, 49):
            glVertex3f(*(center + (across * math.cos(angle) + upward * math.sin(angle)) * self.sun_radius))
        glEnd()

    def render_rays(self, center, across, upward, dusk, seconds):
        glBegin(GL_TRIANGLES)
        for angle, width, length, rate, phase in zip(self.ray_angles, self.ray_widths, self.ray_lengths,
                                                     self.ray_rates, self.ray_phases):
            shimmer = 0.62 + 0.38 * math.sin(seconds * rate * 2.0 * math.pi + phase)
            middle = angle + 0.03 * math.sin(seconds * rate + phase)
            edges = [center + (across * math.cos(turn) + upward * math.sin(turn)) * length
                     for turn in (middle - width, middle, middle + width)]
            for first, second in zip(edges[:-1], edges[1:]):
                glColor4f(*self.halo_color, self.ray_strength * shimmer * dusk)
                glVertex3f(*center)
                glColor4f(*self.halo_color, 0.0)
                glVertex3f(*first)
                glVertex3f(*second)
        glEnd()


class Rock:

    def __init__(self, x, z, ground, extents, turn, sunk):
        self.x = x
        self.z = z
        self.extents = numpy.asarray(extents, dtype=numpy.float64)
        self.turn = turn
        self.reach = max(extents[0], extents[2])
        self.center = numpy.array((x, ground + extents[1] * (1.0 - 2.0 * sunk), z))
        self.flat_share = 0.86
        self.top = self.center[1] + extents[1] * self.flat_share

    def turned(self, points):
        cosine, sine = math.cos(self.turn), math.sin(self.turn)
        x, y, z = numpy.moveaxis(points, -1, 0)
        return numpy.stack((x * cosine + z * sine, y, z * cosine - x * sine), axis=-1)

    def unturned(self, points):
        cosine, sine = math.cos(self.turn), math.sin(self.turn)
        x, y, z = numpy.moveaxis(points, -1, 0)
        return numpy.stack((x * cosine - z * sine, y, z * cosine + x * sine), axis=-1)


class RockShadows:

    def __init__(self, rocks, sun_direction):
        self.rocks = rocks
        self.sun_direction = sun_direction
        self.softness = 0.30
        self.solidity = 0.90
        self.centers = numpy.array([rock.center for rock in rocks])
        self.extents = numpy.array([rock.extents for rock in rocks]) * self.solidity
        self.bounds = self.extents.max(axis=1) * (1.0 + 0.5 * self.softness)
        cosines, sines = (numpy.array([turn(rock.turn) for rock in rocks]) for turn in (math.cos, math.sin))
        empty, whole = numpy.zeros(len(rocks)), numpy.ones(len(rocks))
        self.unturning = numpy.stack((numpy.stack((cosines, empty, -sines), axis=-1),
                                      numpy.stack((empty, whole, empty), axis=-1),
                                      numpy.stack((sines, empty, cosines), axis=-1)), axis=1)
        self.directions = numpy.einsum("rij,j->ri", self.unturning, sun_direction) / self.extents
        self.direction_squares = (self.directions ** 2).sum(axis=1)

    def casting(self, points):
        low, high = points.min(axis=0), points.max(axis=0)
        middle = (low + high) / 2.0
        reach = float(numpy.linalg.norm(high - low)) / 2.0 + self.bounds
        offsets = self.centers - middle
        ahead = offsets @ self.sun_direction
        aside = numpy.linalg.norm(offsets - ahead[:, None] * self.sun_direction, axis=1)
        return numpy.flatnonzero((aside < reach) & (ahead > -reach))

    def shade_from(self, number, points):
        start = (points - self.centers[number]) @ self.unturning[number].T / self.extents[number]
        direction = self.directions[number]
        ahead = numpy.clip(-(start @ direction) / self.direction_squares[number], 0.0, None)
        nearest = numpy.linalg.norm(start + ahead[:, None] * direction, axis=1)
        return smoothstep((1.0 - nearest) / self.softness + 0.5) * (ahead > 0.0)

    def sunlight(self, points, ignored=None):
        points = numpy.asarray(points, dtype=numpy.float64)
        flat = points.reshape(-1, 3)
        light = numpy.ones(len(flat))
        for number in self.casting(flat):
            if self.rocks[number] is not ignored:
                light *= 1.0 - self.shade_from(number, flat)
        return light.reshape(points.shape[:-1])

    def sunlight_at(self, points):
        offsets = numpy.asarray(points, dtype=numpy.float64)[:, None, :] - self.centers
        start = numpy.einsum("rij,prj->pri", self.unturning, offsets) / self.extents
        ahead = numpy.clip(-(start * self.directions).sum(axis=-1) / self.direction_squares, 0.0, None)
        nearest = numpy.linalg.norm(start + ahead[..., None] * self.directions, axis=-1)
        shade = smoothstep((1.0 - nearest) / self.softness + 0.5) * (ahead > 0.0)
        return (1.0 - shade).prod(axis=1)


class SunShafts:

    def __init__(self, land, center, generator):
        self.sun_direction = land.sun_direction
        self.count = 46
        self.candidates = 6000
        self.spread = 13.0
        self.gap_half_width = 0.75
        self.lengths = (7.0, 13.0)
        self.half_widths = (0.16, 0.48)
        self.strengths = (0.10, 0.22)
        self.color = numpy.array((1.0, 0.58, 0.26))
        self.lengthwise = numpy.linspace(0.0, 1.0, 9)
        self.crosswise = numpy.linspace(-1.0, 1.0, 7)
        self.near_fade = 1.6
        self.mote_count = 900
        self.mote_color = numpy.array((1.0, 0.78, 0.48))
        self.mote_drift = 0.16
        self.feet = self.sunny_gaps(land, center, generator)
        count = len(self.feet)
        self.length = generator.uniform(*self.lengths, count)
        self.half_width = generator.uniform(*self.half_widths, count)
        self.strength = generator.uniform(*self.strengths, count)
        self.rates = generator.uniform(0.05, 0.16, count)
        self.phases = generator.uniform(0.0, 2.0 * math.pi, count)
        self.indices = self.build_indices(count)
        self.prepare_motes(count, generator)

    def sunny_gaps(self, land, center, generator):
        offsets = generator.uniform(-self.spread, self.spread, (self.candidates, 2))
        x, z = center[0] + offsets[:, 0], center[1] + offsets[:, 1]
        feet = numpy.stack((x, land.ground_height(x, z) + 0.05, z), axis=-1)
        across = normalized(numpy.cross(self.sun_direction, (0.0, 1.0, 0.0)))
        lifted = feet + (0.0, 0.25, 0.0)
        light = land.shadows.sunlight(lifted)
        beside = sum(1.0 - land.shadows.sunlight(lifted + side * self.gap_half_width * across)
                     for side in (1.0, -1.0))
        order = numpy.argsort(-(light * (0.2 + beside)), kind="stable")
        chosen = []
        for index in order:
            if light[index] > 0.7 and all(abs((feet[index] - feet[other]) @ across) > 0.35
                                          or numpy.linalg.norm(feet[index] - feet[other]) > 5.0 for other in chosen):
                chosen.append(index)
            if len(chosen) == self.count:
                break
        return feet[chosen]

    def build_indices(self, count):
        rows, columns = len(self.lengthwise), len(self.crosswise)
        single = grid_triangles(rows, columns)
        offsets = numpy.arange(count, dtype=numpy.uint32)[:, None] * rows * columns
        return numpy.ascontiguousarray((offsets + single[None, :]).reshape(-1).astype(numpy.uint32))

    def prepare_motes(self, count, generator):
        self.mote_shaft = generator.integers(0, count, self.mote_count)
        self.mote_along = generator.uniform(0.0, 0.75, self.mote_count)
        self.mote_offsets = generator.normal(0.0, 0.5, (self.mote_count, 3)) * self.half_width[self.mote_shaft][:, None]
        self.mote_phases = generator.uniform(0.0, 2.0 * math.pi, (self.mote_count, 3))
        self.mote_rates = generator.uniform(0.2, 0.7, (self.mote_count, 3))

    def shimmer(self, seconds):
        return 0.78 + 0.22 * numpy.sin(seconds * self.rates * 2.0 * math.pi + self.phases)

    def surfaces(self, eye, seconds):
        middles = self.feet + self.sun_direction * (self.length * 0.4)[:, None]
        sides = unit_or_fallback(numpy.cross(numpy.broadcast_to(self.sun_direction, middles.shape), middles - eye),
                                 numpy.array((0.0, 1.0, 0.0)))
        along = self.lengthwise[None, :, None]
        across = self.crosswise[None, None, :]
        widening = self.half_width[:, None, None] * (1.15 - 0.45 * along)
        positions = (self.feet[:, None, None, :]
                     + self.sun_direction * (along * self.length[:, None, None])[..., None]
                     + sides[:, None, None, :] * (widening * across)[..., None])
        toward = eye - self.feet
        nearest = numpy.clip(toward @ self.sun_direction, 0.0, self.length)
        distance = numpy.linalg.norm(toward - self.sun_direction * nearest[:, None], axis=1)
        strength = self.strength * self.shimmer(seconds) * smoothstep((distance - 0.3) / self.near_fade)
        fade = smoothstep(along / 0.10) * (1.0 - smoothstep((along - 0.35) / 0.65)) * (1.0 - across ** 2) ** 1.5
        colors = numpy.empty((*positions.shape[:3], 4), dtype=numpy.float32)
        colors[..., :3] = self.color
        colors[..., 3] = strength[:, None, None] * fade
        return numpy.ascontiguousarray(positions.reshape(-1, 3), dtype=numpy.float32), colors.reshape(-1, 4)

    def motes(self, seconds):
        shaft = self.mote_shaft
        swing = numpy.sin(seconds * self.mote_rates + self.mote_phases)
        positions = (self.feet[shaft] + self.sun_direction * (self.mote_along * self.length[shaft])[:, None]
                     + self.mote_offsets + swing * self.mote_drift)
        colors = numpy.empty((self.mote_count, 4), dtype=numpy.float32)
        colors[:, :3] = self.mote_color
        colors[:, 3] = 0.55 * self.shimmer(seconds)[shaft] * (0.5 + 0.5 * swing[:, 0])
        return numpy.ascontiguousarray(positions, dtype=numpy.float32), colors

    def render(self, eye, seconds):
        begin_glow()
        draw_translucent(*self.surfaces(numpy.asarray(eye), seconds), self.indices)
        positions, colors = self.motes(seconds)
        glPointSize(2.0)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, positions)
        glColorPointer(4, GL_FLOAT, 0, colors)
        glDrawArrays(GL_POINTS, 0, self.mote_count)
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()


class LongShadows:

    def __init__(self, land):
        self.land = land
        sun = land.sun_direction
        self.away = -normalized((sun[0], 0.0, sun[2]))
        self.across = numpy.cross(self.away, (0.0, 1.0, 0.0))
        self.slope = math.hypot(sun[0], sun[2]) / sun[1]
        self.longest = 4.6
        self.darkness = 0.50
        self.color = (0.05, 0.025, 0.06)
        self.along = numpy.linspace(-0.08, 1.0, 18)[:, None]
        self.sideways = numpy.linspace(-1.0, 1.0, 7)[None, :]
        self.indices = grid_triangles(self.along.shape[0], self.sideways.shape[1])

    def render(self, figures):
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        for position, height, half_width, sunlight in figures:
            draw_translucent(*self.surface(position, height, half_width, sunlight), self.indices)
        glPopAttrib()

    def surface(self, position, height, half_width, sunlight):
        position = numpy.asarray(position, dtype=numpy.float64)
        altitude = max(position[1] - float(self.land.ground_height(position[0], position[2])), 0.0)
        start = position + self.away * min(altitude * self.slope, 9.0)
        length = min(height * self.slope, self.longest)
        width = half_width * (1.0 - 0.45 * numpy.clip(self.along, 0.0, 1.0))
        x = start[0] + self.away[0] * length * self.along + self.across[0] * width * self.sideways
        z = start[2] + self.away[2] * length * self.along + self.across[2] * width * self.sideways
        positions = numpy.stack((x, self.land.ground_height(x, z) + 0.025, z), axis=-1)
        fade = (smoothstep((self.along + 0.08) / 0.10) * (1.0 - smoothstep((self.along - 0.25) / 0.75))
                * (1.0 - self.sideways ** 2))
        colors = numpy.empty((*x.shape, 4), dtype=numpy.float32)
        colors[..., :3] = self.color
        colors[..., 3] = self.darkness * sunlight * fade / (1.0 + 0.35 * altitude)
        return numpy.ascontiguousarray(positions.reshape(-1, 3), dtype=numpy.float32), colors.reshape(-1, 4)


class TwilightLand:

    def __init__(self, path_points, hiding_places, sight_lines_over, seed=61):
        self.generator = numpy.random.default_rng(seed)
        self.path_points = path_points
        self.terrain_extent = ((-32.0, 34.0), (-24.0, 20.0))
        self.terrain_step = 0.2
        self.sun_direction = normalized((0.93, 0.19, -0.32))
        self.ground_color = (0.33, 0.25, 0.20)
        self.dust_color = (0.46, 0.34, 0.25)
        self.rock_color = numpy.array((0.40, 0.31, 0.27))
        self.rock_dark = numpy.array((0.24, 0.18, 0.18))
        self.rock_pale = numpy.array((0.56, 0.45, 0.36))
        self.lichen = numpy.array((0.42, 0.40, 0.22))
        self.grass_colors = numpy.array(((0.42, 0.33, 0.17), (0.33, 0.25, 0.13), (0.50, 0.40, 0.23)))
        self.shadow_strength = 0.62
        self.path_margin = 0.42
        self.plane_count = 17
        self.facet_sharpness = 14.0
        self.boulder_count = 34
        self.stone_count = 90
        self.pebble_count = 700
        self.crag_count = 20
        self.grass_count = 3600
        self.grass_clumps = 120
        self.sun_corridor = math.radians(11.0)
        self.ground_noise = SineNoise(self.generator, 5, 0.32, 2)
        self.detail_noise = SineNoise(self.generator, 4, 1.7, 2)
        self.rock_noise = SineNoise(self.generator, 5, 2.6, 3)
        self.sight_lines = sight_lines_over(self.ground_height)
        self.rocks = []
        self.place_rocks(hiding_places)
        self.shadows = RockShadows(tuple(self.rocks), self.sun_direction)
        self.terrain = self.build_terrain()
        self.scenery = self.build_scenery()

    def ground_height(self, x, z):
        x = numpy.asarray(x, dtype=numpy.float64)
        z = numpy.asarray(z, dtype=numpy.float64)
        return 0.40 + 0.24 * self.ground_noise(x, z) + 0.035 * self.detail_noise(x, z)

    def clear_of_story(self, rock):
        distances = numpy.hypot(self.path_points[:, 0] - rock.x, self.path_points[:, 1] - rock.z)
        if distances.min() < rock.reach + self.path_margin:
            return False
        eyes, targets = self.sight_lines
        spans = targets - eyes
        offsets = numpy.array((rock.x, 0.0, rock.z)) - eyes
        flat = spans[:, (0, 2)]
        along = numpy.clip((offsets[:, (0, 2)] * flat).sum(axis=1) / (flat ** 2).sum(axis=1), 0.0, 1.0)
        nearest = eyes + spans * along[:, None]
        beside = numpy.hypot(nearest[:, 0] - rock.x, nearest[:, 2] - rock.z) - rock.reach
        blocking = (beside < 0.25) & (nearest[:, 1] < rock.top + 0.35)
        return not blocking.any() and float(beside[along <= 0.02].min(initial=9.0)) > 0.6

    def clear_of_rocks(self, rock, overlap):
        return all(math.hypot(rock.x - other.x, rock.z - other.z) > overlap * (rock.reach + other.reach)
                   for other in self.rocks)

    def try_rock(self, x, z, extents, sunk, overlap):
        rock = Rock(x, z, float(self.ground_height(x, z)), extents, self.generator.uniform(0.0, 2.0 * math.pi), sunk)
        if self.clear_of_rocks(rock, overlap) and self.clear_of_story(rock):
            self.rocks.append(rock)
            return True
        return False

    def boulder_extents(self):
        generator = self.generator
        width = generator.uniform(0.55, 1.05)
        return width, generator.uniform(0.75, 1.55), width * generator.uniform(0.75, 1.1)

    def place_rocks(self, hiding_places):
        generator = self.generator
        for x, z in hiding_places:
            for _ in range(400):
                angle = generator.uniform(0.0, 2.0 * math.pi)
                extents = self.boulder_extents()
                reach = extents[0] * 1.1 + self.path_margin + generator.uniform(0.02, 0.35)
                if self.try_rock(x + reach * math.cos(angle), z + reach * math.sin(angle), extents, 0.16, 0.8):
                    break
        middle = self.path_points.mean(axis=0)
        placed, attempts = 0, 0
        while placed < self.boulder_count and attempts < 6000:
            attempts += 1
            near = self.path_points[generator.integers(len(self.path_points))]
            spot = near + generator.normal(0.0, 4.2, 2)
            placed += self.try_rock(*spot, self.boulder_extents(), 0.16, 0.95)
        placed, attempts = 0, 0
        while placed < self.crag_count and attempts < 4000:
            attempts += 1
            angle, distance = generator.uniform(0.0, 2.0 * math.pi), generator.uniform(11.0, 19.0)
            sunward = math.atan2(self.sun_direction[2], self.sun_direction[0])
            if abs(math.remainder(angle - sunward, 2.0 * math.pi)) < self.sun_corridor:
                continue
            width = generator.uniform(1.0, 2.2)
            extents = (width, generator.uniform(2.0, 3.8), width * generator.uniform(0.7, 1.1))
            placed += self.try_rock(middle[0] + distance * math.cos(angle), middle[1] + distance * math.sin(angle),
                                    extents, 0.14, 0.9)
        self.boulders = tuple(self.rocks)
        placed, attempts = 0, 0
        while placed < self.stone_count and attempts < 6000:
            attempts += 1
            size = generator.uniform(0.14, 0.42)
            spot = middle + generator.normal(0.0, 7.0, 2)
            extents = (size, size * generator.uniform(0.5, 0.9), size * generator.uniform(0.7, 1.0))
            placed += self.try_rock(*spot, extents, 0.22, 0.9)

    def build_terrain(self):
        (left, right), (back, front) = self.terrain_extent
        xs = numpy.linspace(left, right, round((right - left) / self.terrain_step) + 1)
        zs = numpy.linspace(back, front, round((front - back) / self.terrain_step) + 1)
        z, x = numpy.meshgrid(zs, xs, indexing="ij")
        grid = numpy.stack((x, self.ground_height(x, z), z), axis=-1)
        normals = unit_or_fallback(surface_normals(grid, grid - (0.0, 1.0, 0.0), False), numpy.array((0.0, 1.0, 0.0)))
        dust = smoothstep((self.detail_noise(x * 0.5 + 3.0, z * 0.5) + 0.1) / 0.6)
        colors = mixed(numpy.broadcast_to(self.ground_color, grid.shape), self.dust_color, dust)
        cracks = numpy.abs(self.detail_noise(x * 2.3, z * 2.3)) < 0.045
        colors = colors * mottling(grid * 0.8, 0.22)[..., None] * numpy.where(cracks, 0.72, 1.0)[..., None]
        colors = colors * self.sunlit(grid + (0.0, 0.03, 0.0))[..., None] * self.contact_shade(x, z)[..., None]
        mesh = StatueMesh()
        mesh.add_grid(grid, normals, colors)
        return mesh.arrays()

    def sunlit(self, points, ignored=None):
        return 1.0 - self.shadow_strength * (1.0 - self.shadows.sunlight(points, ignored))

    def contact_shade(self, x, z):
        shade = numpy.ones(x.shape)
        for rock in self.rocks:
            distance = numpy.hypot(x - rock.x, z - rock.z) - 0.8 * rock.reach
            shade = shade * (1.0 - 0.35 * numpy.exp(-(numpy.clip(distance, 0.0, None) / (0.3 * rock.reach)) ** 2))
        return shade

    def faceted(self, directions):
        generator = self.generator
        planes = normalized(generator.normal(0.0, 1.0, (self.plane_count, 3)))
        distances = generator.uniform(0.74, 1.0, self.plane_count)
        planes = numpy.vstack((planes, (0.0, 1.0, 0.0)))
        distances = numpy.append(distances, 0.86)
        facing = numpy.clip(directions @ planes.T / distances, 0.0, None)
        return numpy.minimum((facing ** self.facet_sharpness).sum(axis=-1) ** (-1.0 / self.facet_sharpness), 1.12)

    def build_rock(self, mesh, rock, rows, columns):
        polar = numpy.linspace(0.0, math.pi, rows)[:, None]
        around = numpy.linspace(0.0, 2.0 * math.pi, columns)[None, :]
        directions = numpy.stack((numpy.sin(polar) * numpy.cos(around), numpy.cos(polar) * numpy.ones_like(around),
                                  numpy.sin(polar) * numpy.sin(around)), axis=-1)
        directions[:, -1] = directions[:, 0]
        shape = self.faceted(directions)[..., None] * directions
        place = shape * rock.extents
        phase = rock.x * 3.7 + rock.z * 2.3
        coarse = self.rock_noise(place[..., 0] + phase, place[..., 1], place[..., 2])
        fissures = numpy.exp(-(self.rock_noise(place[..., 0] * 0.8, place[..., 1] * 0.5 + phase,
                                               place[..., 2] * 0.8) / 0.06) ** 2)
        flatness = 1.0 - smoothstep((directions[..., 1] - 0.75) / 0.2)
        shape = shape * (1.0 + flatness * (0.055 * coarse - 0.045 * fissures))[..., None]
        grid = rock.center + rock.turned(shape * rock.extents)
        normals = unit_or_fallback(surface_normals(grid, numpy.broadcast_to(rock.center, grid.shape), True),
                                   numpy.array((0.0, 1.0, 0.0)))
        strata = 0.5 + 0.5 * numpy.sin(grid[..., 1] * 11.0 + 2.5 * coarse + phase)
        colors = mixed(numpy.broadcast_to(self.rock_color, grid.shape), self.rock_dark, 0.45 * strata)
        colors = mixed(colors, self.rock_pale, 0.55 * smoothstep((normals[..., 1] - 0.5) / 0.4))
        growth = smoothstep((self.rock_noise(place[..., 0] * 1.7 + 5.0, place[..., 1] * 1.7, place[..., 2] * 1.7
                                             + phase) - 0.25) / 0.2)
        colors = mixed(colors, self.lichen, 0.40 * growth)
        foot = smoothstep((grid[..., 1] - self.ground_height(grid[..., 0], grid[..., 2])) / 0.5)
        shade = (1.0 - 0.45 * fissures) * (0.62 + 0.38 * foot) * self.sunlit(grid + normals * 0.02, rock)
        mesh.add_grid(grid, normals, colors * (shade * mottling(grid * 2.5, 0.16))[..., None])

    def build_scenery(self):
        mesh = StatueMesh()
        boulders = len(self.boulders)
        for rock in self.rocks[:boulders]:
            self.build_rock(mesh, rock, 56, 85)
        for rock in self.rocks[boulders:]:
            self.build_rock(mesh, rock, 18, 27)
        self.scatter_pebbles(mesh)
        self.grow_grass(mesh)
        return mesh.arrays()

    def scatter_pebbles(self, mesh):
        generator = self.generator
        middle = self.path_points.mean(axis=0)
        spots = middle + generator.normal(0.0, 6.5, (self.pebble_count, 2))
        ground = self.ground_height(spots[:, 0], spots[:, 1])
        light = self.sunlit(numpy.stack((spots[:, 0], ground + 0.05, spots[:, 1]), axis=-1))
        for (x, z), level, sunlit in zip(spots, ground, light):
            size = generator.uniform(0.02, 0.075)
            pebble = Rock(x, z, float(level), (size, size * 0.6, size * 0.8),
                          generator.uniform(0.0, 6.3), 0.25)
            self.build_pebble(mesh, pebble, sunlit)

    def build_pebble(self, mesh, pebble, sunlit):
        polar = numpy.linspace(0.0, math.pi, 6)[:, None]
        around = numpy.linspace(0.0, 2.0 * math.pi, 9)[None, :]
        directions = numpy.stack((numpy.sin(polar) * numpy.cos(around), numpy.cos(polar) * numpy.ones_like(around),
                                  numpy.sin(polar) * numpy.sin(around)), axis=-1)
        grid = pebble.center + pebble.turned(self.faceted(directions)[..., None] * directions * pebble.extents)
        shade = self.generator.uniform(0.7, 1.2) * sunlit
        mesh.add_grid(grid, pebble.turned(directions), self.rock_color * shade)

    def grow_grass(self, mesh):
        generator = self.generator
        middle = self.path_points.mean(axis=0)
        clumps = middle + generator.normal(0.0, 6.5, (self.grass_clumps * 3, 2))
        distances = numpy.linalg.norm(clumps[:, None, :] - self.path_points[None, :, :], axis=2).min(axis=1)
        clumps = clumps[distances > 0.45][:self.grass_clumps]
        count = self.grass_count
        spots = clumps[generator.integers(0, len(clumps), count)] + generator.normal(0.0, 0.09, (count, 2))
        x, z = spots[:, 0], spots[:, 1]
        roots = numpy.stack((x, self.ground_height(x, z) - 0.01, z), axis=-1)
        directions = normalized(numpy.stack((generator.normal(-0.15, 0.32, count), numpy.ones(count),
                                             generator.normal(0.0, 0.32, count)), axis=-1))
        shades = (self.grass_colors[generator.integers(0, len(self.grass_colors), count)]
                  * self.sunlit(roots + (0.0, 0.1, 0.0))[:, None])
        upward = numpy.broadcast_to((0.0, 1.0, 0.0), roots.shape)
        tuft_cloud(mesh, roots, normalized(upward + (0.3, 0.0, 0.1)), directions, generator.uniform(0.10, 0.34, count),
                   generator.uniform(0.002, 0.005, count), generator.uniform(0.0, 0.6, count), shades * 0.7,
                   shades * 1.25, rings=5)
