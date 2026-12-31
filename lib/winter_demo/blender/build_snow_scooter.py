import math
import os
import sys

import bpy
from mathutils import Vector, noise

WINTER_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(WINTER_FOLDER, "..", "..")))

from lib.modelling.piece_scene import PieceScene
from lib.modelling.shapes import OcclusionBaker, Shape, catmull_rom, ellipsoid, merged, tube

COLORS = {"body": (0.80, 0.07, 0.09), "plastic": (0.09, 0.09, 0.10), "seat": (0.05, 0.05, 0.06),
          "metal": (0.52, 0.54, 0.57), "rubber": (0.07, 0.07, 0.08), "snow": (0.88, 0.93, 0.97),
          "lamp": (0.86, 0.92, 0.98), "indicator": (0.96, 0.42, 0.06), "stripe": (0.98, 0.76, 0.08)}


class SnowScooterBuilder:
    def __init__(self):
        self.track_width = 0.24
        self.track_wheels = ((-0.33, 0.115, 0.095), (0.33, 0.115, 0.095), (0.0, 0.365, 0.105))
        self.belt_thickness = 0.022
        self.lug_count = 24
        self.lug_height = 0.032
        self.tread_phases = 4
        self.scene = PieceScene(COLORS)

    def _hull(self, stations, segments=20, steps=5, squareness=3.0):
        shape = Shape()
        rings = []
        for row in range((len(stations) - 1) * steps + 1):
            z, half_width, bottom, top = catmull_rom(stations, row / steps)
            middle, half_height = (bottom + top) / 2.0, (top - bottom) / 2.0
            ring = []
            for segment in range(segments):
                around = math.tau * segment / segments
                sine, cosine = math.sin(around), math.cos(around)
                rounding = (abs(sine) ** squareness + abs(cosine) ** squareness) ** (-1.0 / squareness)
                ring.append(shape.add_point((cosine * half_width * rounding, middle + sine * half_height * rounding, z)))
            rings.append(ring)
        shape.join_rings(rings)
        shape.close_ends(rings)
        return shape

    def _box(self, center, half_size):
        shape = Shape()
        rings = [[shape.add_point((center[0] + across * half_size[0], center[1] + lift * half_size[1],
                                   center[2] + along * half_size[2]))
                  for across, lift in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for along in (-1, 1)]
        shape.join_rings(rings)
        shape.close_ends(rings)
        return shape

    def _plate(self, path, inner_x, outer_x, thickness, droop=0.0, columns=5):
        shape = Shape()
        path = [Vector((0.0, y, z)) for z, y in path]
        rings = []
        for index, point in enumerate(path):
            along = (path[min(index + 1, len(path) - 1)] - path[max(index - 1, 0)]).normalized()
            normal = Vector((0.0, along.z, -along.y))
            normal = normal if normal.y >= 0.0 or abs(normal.y) < 0.2 else -normal
            top, bottom = [], []
            for column in range(columns + 1):
                share = column / columns
                x = inner_x + (outer_x - inner_x) * share
                drop = Vector((0.0, -droop * share ** 3, 0.0))
                top.append(shape.add_point(point + Vector((x, 0.0, 0.0)) + drop + normal * thickness))
                bottom.append(shape.add_point(point + Vector((x, 0.0, 0.0)) + drop))
            rings.append(top + bottom[::-1])
        shape.join_rings(rings)
        shape.close_ends(rings)
        return shape

    def _mirrored(self, make):
        return merged([make(1.0), make(-1.0)])

    def _wheel(self, center_z, center_y, radius, half_width, segments=18):
        shape = Shape()
        rings = []
        for x, share in ((-half_width, 0.72), (-half_width, 1.0), (half_width, 1.0), (half_width, 0.72)):
            rings.append([shape.add_point((x, center_y + math.sin(math.tau * step / segments) * radius * share,
                                           center_z + math.cos(math.tau * step / segments) * radius * share))
                          for step in range(segments)])
        shape.join_rings(rings)
        shape.close_ends(rings)
        return shape

    def _belt_line(self, samples):
        circles = self.track_wheels
        order = (0, 1, 2)
        outline = []
        for position, index in enumerate(order):
            before, here, after = circles[order[position - 1]], circles[index], circles[order[(position + 1) % 3]]
            start, end = self._outer_angle(before, here), self._outer_angle(here, after)
            while end < start:
                end += math.tau
            for step in range(13):
                angle = start + (end - start) * step / 12
                outline.append((here[0] + math.cos(angle) * here[2], here[1] + math.sin(angle) * here[2]))
        lengths = [0.0]
        for first, second in zip(outline, outline[1:] + outline[:1]):
            lengths.append(lengths[-1] + math.dist(first, second))
        self.belt_length = lengths[-1]
        return [self._along_belt(outline, lengths, lengths[-1] * sample / samples) for sample in range(samples)]

    def _outer_angle(self, first, second):
        gap_z, gap_y = second[0] - first[0], second[1] - first[1]
        distance = math.hypot(gap_z, gap_y)
        return math.atan2(gap_y, gap_z) - math.acos((first[2] - second[2]) / distance)

    def _along_belt(self, outline, lengths, distance):
        for index in range(len(outline)):
            if lengths[index + 1] >= distance:
                share = (distance - lengths[index]) / max(1e-9, lengths[index + 1] - lengths[index])
                start, end = outline[index], outline[(index + 1) % len(outline)]
                spot = (start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share)
                length = math.dist(start, end) or 1.0
                return spot, ((end[1] - start[1]) / length, -(end[0] - start[0]) / length)
        return outline[0], (0.0, -1.0)

    def _belt_block(self, spots, reach_out, reach_in, half_width, closed):
        shape = Shape()
        rings = []
        for (z, y), (out_z, out_y) in spots:
            rings.append([shape.add_point((x, y + out_y * reach, z + out_z * reach))
                          for x, reach in ((-half_width, reach_in), (half_width, reach_in),
                                           (half_width, reach_out), (-half_width, reach_out))])
        shape.join_rings(rings + rings[:1] if closed else rings)
        if not closed:
            shape.close_ends(rings)
        return shape

    def _snowed(self, shape, seed, amount):
        for index, point in enumerate(shape.points):
            shape.weights[index] = max(0.0, min(1.0, noise.noise(Vector((point.x * 17.0 + seed, point.y * 17.0, point.z * 17.0))) * 2.6 - 1.0 + amount))
        return shape

    def _build_track(self):
        half_width = self.track_width / 2.0
        belt = self._belt_block(self._belt_line(72), self.belt_thickness, 0.0, half_width, True)
        self.scene.add("track", "belt", self._snowed(belt, 3.0, 0.25), "rubber", "snow", sharp_angle=35)
        wheels = [self._wheel(z, y, radius - 0.004, half_width * 0.86) for z, y, radius in self.track_wheels]
        wheels += [self._wheel(z, 0.072, 0.052, half_width * 0.8) for z in (-0.165, 0.0, 0.165)]
        self.scene.add("track", "wheels", merged(wheels), "plastic", sharp_angle=35)
        arms = []
        for side in (-1.0, 1.0):
            x = side * half_width * 0.9
            for z, y, radius in self.track_wheels[:2]:
                arms.append(tube([(x, 0.365, 0.0), (x, y, z)], [0.022, 0.018], 6, facing=lambda point: (1.0, 0.0, 0.0)))
            arms.append(tube([(x, 0.115, -0.33), (x, 0.09, 0.0), (x, 0.115, 0.33)], [0.016] * 3, 6))
        arms += [self._wheel(z, y, radius * 0.38, half_width * 0.98, 12) for z, y, radius in self.track_wheels]
        self.scene.add("track", "frame", merged(arms), "metal", sharp_angle=40)

    def _build_treads(self):
        samples = self.lug_count * self.tread_phases * 3
        line = self._belt_line(samples)
        for phase in range(self.tread_phases):
            lugs = []
            for lug in range(self.lug_count):
                middle = lug * self.tread_phases * 3 + phase * 3
                spots = [line[(middle + step) % samples] for step in (-2, 2)]
                shift = 0.014 * (1 if lug % 2 else -1)
                block = self._belt_block(spots, self.belt_thickness + self.lug_height, self.belt_thickness * 0.5,
                                         self.track_width / 2.0 + 0.004, False)
                for point in block.points:
                    point.x += shift
                lugs.append(self._snowed(block, lug * 1.7, 0.45))
            self.scene.add("tread_%d" % phase, "lugs", merged(lugs), "rubber", "snow", sharp_angle=30)

    def _build_body(self):
        hood = self._hull(((0.20, 0.13, 0.52, 0.80), (0.38, 0.17, 0.48, 0.80), (0.60, 0.21, 0.44, 0.75),
                           (0.82, 0.22, 0.42, 0.68), (0.97, 0.17, 0.44, 0.60)))
        tank = self._hull(((0.02, 0.09, 0.52, 0.70), (0.14, 0.115, 0.50, 0.79), (0.28, 0.12, 0.50, 0.84),
                           (0.40, 0.09, 0.52, 0.80)))
        tail = self._hull(((-0.42, 0.12, 0.46, 0.62), (-0.55, 0.19, 0.46, 0.68), (-0.80, 0.21, 0.46, 0.70),
                           (-0.96, 0.17, 0.48, 0.66)))
        self.scene.add("body", "shell", merged([hood, tank, tail]), "body", sharp_angle=50)
        front_arch = [(0.16, 0.44), (0.22, 0.56), (0.34, 0.625), (0.55, 0.65), (0.78, 0.63), (0.94, 0.56), (1.02, 0.46)]
        rear_arch = [(-0.22, 0.46), (-0.28, 0.57), (-0.42, 0.635), (-0.62, 0.655), (-0.84, 0.63), (-0.98, 0.56), (-1.04, 0.48)]
        fenders = [self._mirrored(lambda side, arch=arch: self._plate(arch, side * 0.14, side * 0.60, 0.022, droop=0.035))
                   for arch in (front_arch, rear_arch)]
        self.scene.add("body", "fenders", merged(fenders), "body", sharp_angle=45)
        flares = [self._mirrored(lambda side, arch=arch: tube([(side * 0.605, y - 0.03, z) for z, y in arch],
                                                              [0.02] * len(arch), 7, facing=lambda point: (1.0, 0.0, 0.0)))
                  for arch in (front_arch, rear_arch)]
        self.scene.add("body", "flares", merged(flares), "plastic")
        stripes = self._mirrored(lambda side: self._plate([(0.36, 0.652), (0.50, 0.670), (0.64, 0.671), (0.78, 0.656)],
                                                          side * 0.42, side * 0.49, 0.008, droop=0.012, columns=2))
        self.scene.add("body", "stripes", stripes, "stripe", sharp_angle=40)

    def _build_chassis(self):
        engine = self._hull(((-0.72, 0.10, 0.28, 0.48), (-0.35, 0.13, 0.24, 0.54), (0.05, 0.13, 0.24, 0.54),
                             (0.45, 0.13, 0.26, 0.52), (0.80, 0.10, 0.30, 0.48)))
        boards = self._mirrored(lambda side: self._box((side * 0.235, 0.275, -0.02), (0.105, 0.012, 0.21)))
        ridges = [self._mirrored(lambda side, z=z: self._box((side * 0.235, 0.292, z), (0.095, 0.007, 0.008)))
                  for z in (-0.18, -0.11, -0.04, 0.03, 0.10, 0.17)]
        axles = [self._mirrored(lambda side, z=z: tube([(side * 0.06, 0.38, z), (side * 0.40, 0.365, z)], [0.032, 0.028], 8))
                 for z in (-0.62, 0.62)]
        grille = self._hull(((0.90, 0.13, 0.47, 0.56), (0.985, 0.11, 0.48, 0.55)))
        dash = self._hull(((0.30, 0.09, 0.80, 0.86), (0.40, 0.10, 0.79, 0.90), (0.50, 0.08, 0.76, 0.86)))
        self.scene.add("body", "chassis", merged([engine, boards, *ridges, *axles, grille, dash]), "plastic", sharp_angle=40)
        shocks = []
        for z in (-0.55, 0.55):
            for side in (-1.0, 1.0):
                start, end = Vector((side * 0.16, 0.60, z * 0.9)), Vector((side * 0.34, 0.40, z * 1.08))
                shocks.append(tube([start.lerp(end, step / 24) for step in range(25)],
                                   [0.030 if step % 4 < 2 else 0.020 for step in range(25)], 8))
        self.scene.add("body", "shocks", merged(shocks), "metal")
        seat = self._hull(((-0.56, 0.11, 0.60, 0.82), (-0.50, 0.13, 0.58, 0.84), (-0.43, 0.13, 0.56, 0.72),
                           (-0.25, 0.125, 0.52, 0.665), (-0.05, 0.10, 0.52, 0.67), (0.08, 0.075, 0.54, 0.70)))
        self.scene.add("body", "seat", seat, "seat")

    def _rail(self, points, radius=0.014, steps=5):
        path = [catmull_rom(points, step / steps) for step in range((len(points) - 1) * steps + 1)]
        return tube(path, [radius] * len(path), 7, facing=lambda point: (0.31, 0.83, 0.47))

    def _build_racks(self):
        rails = []
        for z_near, z_far, height in ((0.52, 0.98, 0.80), (-0.58, -1.02, 0.78)):
            for lift, shrink in ((0.0, 0.0), (0.075, 0.0)):
                loop = [(-0.33, height + lift, z_near), (-0.35, height + lift, (z_near + z_far) / 2), (-0.30, height + lift, z_far),
                        (0.0, height + lift, z_far), (0.30, height + lift, z_far), (0.35, height + lift, (z_near + z_far) / 2),
                        (0.33, height + lift, z_near)]
                rails.append(self._rail(loop))
            for share in (0.0, 0.25, 0.5, 0.75):
                z = z_near + (z_far - z_near) * share
                rails.append(self._rail([(-0.33, height, z), (0.33, height, z)], 0.010))
            for x in (-0.33, 0.33):
                for share in (0.05, 0.85):
                    z = z_near + (z_far - z_near) * share
                    rails.append(self._rail([(x * 0.94, height - 0.14, z), (x, height + 0.075, z)], 0.012))
        for x in (-0.13, 0.13):
            rails.append(self._rail([(x, 0.34, 0.92), (x, 0.42, 1.08), (x, 0.60, 1.11), (x, 0.79, 1.00)], 0.020))
        rails.append(self._rail([(-0.13, 0.62, 1.105), (0.13, 0.62, 1.105)], 0.016))
        rails.append(self._rail([(-0.13, 0.46, 1.095), (0.13, 0.46, 1.095)], 0.016))
        for side in (-1.0, 1.0):
            rails.append(self._rail([(side * 0.13, 0.60, 1.105), (side * 0.32, 0.605, 1.09), (side * 0.41, 0.54, 1.06),
                                     (side * 0.36, 0.42, 1.04), (side * 0.13, 0.40, 1.07)], 0.017))
        self.scene.add("body", "racks", merged(rails), "plastic")

    def _build_controls(self):
        bars = [self._rail([(-0.30, 0.95, 0.21), (-0.16, 0.95, 0.27), (0.0, 0.90, 0.33), (0.16, 0.95, 0.27), (0.30, 0.95, 0.21)], 0.013),
                self._rail([(0.0, 0.92, 0.33), (0.0, 0.76, 0.40)], 0.022)]
        bars += [self._rail([(side * 0.18, 0.95, 0.27), (side * 0.23, 1.06, 0.31), (side * 0.27, 1.13, 0.31)], 0.008) for side in (-1.0, 1.0)]
        self.scene.add("body", "bars", merged(bars), "plastic")
        guards = self._mirrored(lambda side: ellipsoid((side * 0.25, 0.945, 0.305), (0.10, 0.045, 0.028), 14, 8))
        mirrors = self._mirrored(lambda side: ellipsoid((side * 0.285, 1.165, 0.31), (0.062, 0.042, 0.020), 14, 8))
        self.scene.add("body", "guards", merged([guards, mirrors]), "plastic")
        glass = self._mirrored(lambda side: ellipsoid((side * 0.285, 1.165, 0.297), (0.050, 0.032, 0.012), 14, 6))
        self.scene.add("body", "mirror_glass", glass, "lamp")
        lamps = self._mirrored(lambda side: ellipsoid((side * 0.24, 0.575, 0.955), (0.085, 0.042, 0.055), 16, 9))
        self.scene.add("body", "lamps", lamps, "lamp")
        indicators = self._mirrored(lambda side: ellipsoid((side * 0.36, 0.47, 1.03), (0.040, 0.028, 0.028), 12, 7))
        tail_lamps = self._mirrored(lambda side: ellipsoid((side * 0.15, 0.60, -0.965), (0.045, 0.025, 0.020), 12, 7))
        self.scene.add("body", "indicators", merged([indicators, tail_lamps]), "indicator")

    def build(self):
        self._build_track()
        self._build_treads()
        self._build_body()
        self._build_chassis()
        self._build_racks()
        self._build_controls()
        OcclusionBaker(0.25, 0.55, {"lamp": 0.0, "indicator": 0.0}).bake(self.scene.pieces["body"])
        OcclusionBaker(0.12, 0.45, {}).bake(self.scene.pieces["track"])
        self.scene.report()
        print("belt length", self.belt_length)


bpy.ops.wm.read_factory_settings(use_empty=True)
SnowScooterBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WINTER_FOLDER, "models", "snow_scooter.blend"), compress=True)
