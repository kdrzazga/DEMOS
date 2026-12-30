import math

import numpy

from demos.WinterDemo28.bomb_shapes import polar_around, sphere_points


class BombDecoration:
    def __init__(self, glass_shape):
        self.glass_shape = glass_shape
        self.width = 2048
        self.height = 1024
        self.edge_softness = 0.005
        self.band_latitude = 0.77
        self.band_half_height = 0.06
        self.band_line = 0.010
        self.band_bead_count = 60
        self.band_bead_radius = 0.022
        self.bowl_ring_angle = 0.585
        self.bowl_ring_line = 0.014
        self.bowl_bead_angle = 0.635
        self.bowl_bead_count = 40
        self.bowl_bead_radius = 0.019
        self.snowflake_radius = 0.33
        self.snowflake_line = 0.012
        self.snowflake_branches = ((0.32, 0.22), (0.55, 0.26), (0.78, 0.16))
        self.gap_star_latitude = 0.50
        self.gap_star_radius = 0.08
        self.top_star_latitude = 0.92
        self.top_star_radius = 0.06
        self.top_star_count = 14
        self.snow_cap_latitude = 1.10
        self.petal_count = 12
        self.petal_start = 0.90
        self.petal_length = 0.50
        self.petal_width = 0.13
        self.petal_line = 0.009

    def _inked(self, distance, reach):
        return numpy.clip((reach - distance) / self.edge_softness + 0.5, 0.0, 1.0)

    def _repeated_arc(self, azimuth, count, offset, shrink):
        period = math.tau / count
        return ((azimuth - offset + period * 0.5) % period - period * 0.5) * shrink

    def _star(self, across, along, radius):
        spread = (numpy.sqrt(numpy.abs(across)) + numpy.sqrt(numpy.abs(along))) / math.sqrt(radius)
        return numpy.clip((1.0 - spread) * 14.0, 0.0, 1.0)

    def _segment_distance(self, across, along, start, direction, length):
        offset_x = across - start
        travel = numpy.clip(offset_x * direction[0] + along * direction[1], 0.0, length)
        return numpy.hypot(offset_x - travel * direction[0], along - travel * direction[1])

    def _snowflake(self, angle, turn):
        sector = math.pi / 3.0
        folded = numpy.abs((turn + sector * 0.5) % sector - sector * 0.5)
        across = angle * numpy.cos(folded)
        along = angle * numpy.sin(folded)
        distance = self._segment_distance(across, along, 0.0, (1.0, 0.0), self.snowflake_radius)
        branch_direction = (math.cos(sector), math.sin(sector))
        for position, length in self.snowflake_branches:
            branch = self._segment_distance(across, along, position * self.snowflake_radius, branch_direction,
                                            length * self.snowflake_radius)
            distance = numpy.minimum(distance, branch)
        return self._inked(distance, self.snowflake_line)

    def _bands(self, azimuth, latitude):
        from_band = numpy.abs(numpy.abs(latitude) - self.band_latitude)
        lines = self._inked(numpy.abs(from_band - self.band_half_height), self.band_line)
        bead_arc = self._repeated_arc(azimuth, self.band_bead_count, 0.0, numpy.cos(latitude))
        return numpy.maximum(lines, self._inked(numpy.hypot(bead_arc, from_band), self.band_bead_radius))

    def _bowl_frame(self, angle, turn):
        ring = self._inked(numpy.abs(angle - self.bowl_ring_angle), self.bowl_ring_line)
        bead_arc = self._repeated_arc(turn, self.bowl_bead_count, 0.0, math.sin(self.bowl_bead_angle))
        beads = self._inked(numpy.hypot(bead_arc, angle - self.bowl_bead_angle), self.bowl_bead_radius)
        return numpy.maximum(ring, beads)

    def _petals(self, azimuth, latitude):
        progress = (-latitude - self.petal_start) / self.petal_length
        inside = (progress > 0.0) & (progress < 1.0)
        clipped = numpy.clip(progress, 0.0, 1.0)
        half_width = self.petal_width * numpy.sin(math.pi * clipped) ** 0.8 * (1.0 - 0.45 * clipped)
        arc = numpy.abs(self._repeated_arc(azimuth, self.petal_count, 0.0, numpy.cos(latitude)))
        outline = self._inked(numpy.abs(arc - half_width), self.petal_line) * inside
        filling = self._inked(arc, half_width - 0.024) * inside * (half_width > 0.024)
        return outline, filling

    def _snow_cap(self, azimuth, latitude):
        edge = self.snow_cap_latitude + 0.07 * numpy.sin(5.0 * azimuth) + 0.04 * numpy.sin(11.0 * azimuth + 1.0)
        return self._inked(edge, latitude)

    def pixels(self):
        azimuth, polar_angle = numpy.meshgrid((numpy.arange(self.width) + 0.5) * math.tau / self.width,
                                              (numpy.arange(self.height) + 0.5) * math.pi / self.height)
        latitude = 0.5 * math.pi - polar_angle
        points = sphere_points(polar_angle, azimuth)
        gold = self._bands(azimuth, latitude)
        glitter = self._snow_cap(azimuth, latitude)
        reflector = numpy.zeros_like(gold)
        for bowl_azimuth in self.glass_shape.bowl_azimuths:
            angle, turn = polar_around(points, bowl_azimuth)
            gold = numpy.maximum(gold, self._bowl_frame(angle, turn))
            reach = numpy.clip(angle / self.glass_shape.bowl_reach, 0.0, 1.0)
            reflector = numpy.maximum(reflector, numpy.sin(0.5 * math.pi * numpy.clip(reach * 1.6, 0.0, 1.0))
                                      * self._inked(angle, self.bowl_ring_angle))
            angle, turn = polar_around(points, bowl_azimuth + math.pi / 3.0)
            glitter = numpy.maximum(glitter, self._snowflake(angle, turn))
        shrink = numpy.cos(latitude)
        gap_arc = self._repeated_arc(azimuth, 3, self.glass_shape.bowl_azimuths[0] + math.pi / 3.0, shrink)
        gold = numpy.maximum(gold, self._star(gap_arc, numpy.abs(latitude) - self.gap_star_latitude,
                                              self.gap_star_radius))
        top_arc = self._repeated_arc(azimuth, self.top_star_count, 0.0, shrink)
        gold = numpy.maximum(gold, self._star(top_arc, latitude - self.top_star_latitude, self.top_star_radius))
        petal_outline, petal_filling = self._petals(azimuth, latitude)
        gold = numpy.maximum(gold, petal_outline)
        glitter = numpy.maximum(glitter, petal_filling) * (1.0 - gold)
        channels = numpy.stack((gold, glitter, reflector), axis=-1)
        return numpy.round(channels * 255.0).astype(numpy.uint8)
