import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

WINTER_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(WINTER_FOLDER, "..", "..")))

from lib.modelling.piece_scene import PieceScene
from lib.modelling.shapes import OcclusionBaker, Shape, bell, ellipsoid, loft, merged, tube


class GingerbreadHutBuilder:
    def __init__(self):
        self.random_generator = random.Random(24)
        self.half_width = 2.2
        self.half_depth = 1.9
        self.wall_height = 2.9
        self.peak_height = 5.2
        self.roof_overhang = 0.42
        self.eave_overhang = 0.62
        self.front_z = self.half_depth
        self.ball_slots = ("red", "yellow", "green", "blue", "orange")
        self.jelly_slots = ("red", "yellow", "green", "orange")
        self.scene = PieceScene({"ginger": (0.66, 0.39, 0.17), "sugar": (0.97, 0.95, 0.95), "icing": (0.96, 0.96, 0.98),
                                 "pink": (0.97, 0.62, 0.68), "red": (0.85, 0.10, 0.12), "yellow": (0.97, 0.78, 0.12),
                                 "green": (0.18, 0.62, 0.20), "blue": (0.12, 0.36, 0.82), "orange": (0.97, 0.45, 0.12),
                                 "glow": (1.0, 0.86, 0.42), "cookie": (0.74, 0.42, 0.20)})

    def _sprinkle(self, shape, scale, threshold, strength):
        for index, point in enumerate(shape.points):
            dust = noise.noise(point * scale) + 0.5 * noise.noise(point * scale * 2.7)
            shape.weights[index] = max(0.0, min(1.0, (dust - threshold) * strength))
            shape.shades[index] *= 1.0 + 0.16 * noise.noise(point * 3.1)

    def _build_walls(self):
        shape = Shape()
        across, deep = 14, 10
        rings = []
        levels = [self.wall_height * step / 9 for step in range(10)]
        levels += [self.wall_height + (self.peak_height - self.wall_height) * step / 8 for step in range(1, 9)]
        for height in levels:
            above = max(0.0, (height - self.wall_height) / (self.peak_height - self.wall_height))
            half = self.half_width * (1.0 - above) + 0.02
            ring = [(half * (2.0 * step / across - 1.0), self.front_z) for step in range(across)]
            ring += [(half, self.front_z * (1.0 - 2.0 * step / deep)) for step in range(deep)]
            ring += [(half * (1.0 - 2.0 * step / across), -self.front_z) for step in range(across)]
            ring += [(-half, self.front_z * (2.0 * step / deep - 1.0)) for step in range(deep)]
            rings.append([shape.add_point((x, height, z)) for x, z in ring])
        shape.join_rings(rings)
        shape.close_ends(rings)
        self._sprinkle(shape, 0.9, 0.18, 1.6)
        for index, point in enumerate(shape.points):
            shape.weights[index] = min(0.85, shape.weights[index] + 0.7 * bell(point.y, 0.35))
        self.scene.add("hut", "walls", shape, "ginger", "sugar", sharp_angle=40)

    def _slab(self, place, along_steps, deep_steps):
        shape = Shape()
        layers = [[[shape.add_point(place(row / along_steps, column / deep_steps, layer)) for column in range(deep_steps + 1)]
                   for row in range(along_steps + 1)] for layer in (0.0, 1.0)]
        for layer in layers:
            for row in range(along_steps):
                for column in range(deep_steps):
                    shape.faces.append((layer[row][column], layer[row][column + 1],
                                        layer[row + 1][column + 1], layer[row + 1][column]))
        border = ([(0, column) for column in range(deep_steps)] + [(row, deep_steps) for row in range(along_steps)]
                  + [(along_steps, column) for column in range(deep_steps, 0, -1)] + [(row, 0) for row in range(along_steps, 0, -1)])
        for (row, column), (next_row, next_column) in zip(border, border[1:] + border[:1]):
            shape.faces.append((layers[0][row][column], layers[0][next_row][next_column],
                                layers[1][next_row][next_column], layers[1][row][column]))
        return shape

    def _roof_point(self, sign, along, z, lift):
        slope = Vector((self.half_width, self.wall_height - self.peak_height, 0.0)).normalized()
        length = Vector((self.half_width, self.wall_height - self.peak_height, 0.0)).length + self.eave_overhang
        normal = Vector((-slope.y, slope.x, 0.0))
        point = Vector((0.0, self.peak_height + 0.02, z)) + slope * length * along + normal * lift
        return Vector((sign * point.x, point.y, point.z))

    def _build_roof(self):
        reach = self.half_depth + self.roof_overhang
        boards, icing = [], []
        for sign in (-1.0, 1.0):
            boards.append(self._slab(lambda along, deep, layer: self._roof_point(sign, along, reach * (2.0 * deep - 1.0),
                                                                                 0.16 * layer), 8, 8))

            def iced(along, deep, layer):
                z = (reach - 0.05) * (2.0 * deep - 1.0)
                drip = 0.03 + 0.055 * (0.5 + 0.5 * math.sin(z * 6.5 + sign)) + 0.03 * noise.noise(Vector((z * 2.0, sign, 0.0)))
                bump = 0.05 * noise.noise(Vector((along * 5.0, z * 1.6, sign)))
                edge = max(abs(2.0 * deep - 1.0), 2.0 * along - 1.0)
                point = self._roof_point(sign, along * (0.95 + drip), z, 0.15 + (0.14 + bump) * layer * (1.0 - 0.45 * max(0.0, edge) ** 10))
                return point
            icing.append(self._slab(iced, 14, 26))
        board = merged(boards)
        self._sprinkle(board, 1.4, 0.35, 1.4)
        self.scene.add("hut", "roof", board, "ginger", "sugar", sharp_angle=40)
        self.scene.add("hut", "roof_icing", merged(icing), "icing", sharp_angle=70)

    def _build_candies(self):
        balls = {slot: [] for slot in self.ball_slots}
        jellies = {slot: [] for slot in self.jelly_slots}
        reach = self.half_depth + self.roof_overhang
        count = 11
        for side, sign in enumerate((-1.0, 1.0)):
            for index in range(count):
                along = (index + 0.55) / count
                for row, z in enumerate((reach - 0.14, 0.14 - reach)):
                    slot = self.ball_slots[(index + side * 2 + row) % 5]
                    size = 0.165 * self.random_generator.uniform(0.90, 1.12)
                    balls[slot].append(ellipsoid(self._roof_point(sign, along, z, 0.33), (size, size * 0.92, size), 9, 6))
            for index in range(9):
                along = (index + 0.6) / 9.6
                top = self._roof_point(sign, along, self.front_z + 0.13, -0.04)
                slot = self.jelly_slots[(index + side) % 4]
                length = 0.27 * self.random_generator.uniform(0.92, 1.08)
                jellies[slot].append(self._capsule(top - Vector((0.0, length * 0.85, 0.0)), 0.098, length))
        for index in range(9):
            z = (reach - 0.55) * (index / 4.0 - 1.0)
            balls[self.ball_slots[index * 2 % 5]].append(ellipsoid((0.0, self.peak_height + 0.36, z), (0.17, 0.16, 0.17), 9, 6))
        balls["orange"].append(ellipsoid((0.0, self.peak_height + 0.34, reach - 0.14), (0.20, 0.19, 0.19), 10, 7))
        balls["green"].append(ellipsoid((3.05, 0.42, 1.85), (0.36, 0.34, 0.36), 14, 9))
        for index in range(26):
            around = self.random_generator.uniform(0.0, math.tau)
            x, z = 3.1 * math.sin(around), self.front_z + 0.25 + 1.0 * abs(math.cos(around))
            if abs(x) > 0.8:
                balls[self.ball_slots[index % 5]].append(ellipsoid((x, 0.20, z), (0.065, 0.06, 0.065), 6, 4))
        for slot in self.ball_slots:
            shapes = balls[slot] + jellies.get(slot, [])
            candy = merged(shapes)
            for index, point in enumerate(candy.points):
                candy.weights[index] = max(0.0, min(0.45, 1.3 * noise.noise(point * 7.0) - 0.15))
            self.scene.add("hut", "candies_" + slot, candy, slot, "sugar")
        self.scene.add("hut", "top_ball", ellipsoid((0.0, self.peak_height + 0.78, reach - 0.18), (0.30, 0.29, 0.30), 16, 11), "icing")

    def _capsule(self, center, radius, half_length):
        shape = ellipsoid((0.0, 0.0, 0.0), (radius, radius, radius * 0.8), 9, 7)
        for point in shape.points:
            point.y += math.copysign(half_length - radius, point.y) if abs(point.y) > 1e-4 else 0.0
            point += Vector(center)
        return shape

    def _build_columns(self):
        columns = []
        for x in (-self.half_width, self.half_width):
            for z in (-self.front_z, self.front_z):
                seed = Vector((x * 3.0, 0.0, z * 3.0))

                def lumpy(around, height, progress):
                    lump = noise.noise(Vector((math.sin(around), height * 1.7, math.cos(around))) + seed)
                    fine = noise.noise(Vector((math.sin(around) * 2.0, height * 4.5, math.cos(around) * 2.0)) + seed)
                    return 0.09 * lump + 0.045 * fine, 1.0 + 0.22 * lump
                column = loft([(-0.10, 0.36, 0.36, 0.0), (0.25, 0.34, 0.34, 0.0), (1.4, 0.30, 0.30, 0.0),
                               (2.4, 0.31, 0.31, 0.0), (2.82, 0.30, 0.30, 0.0)], 14, 16, lumpy)
                for point in column.points:
                    point.x += x
                    point.z += z
                columns.append(column)
        self.scene.add("hut", "columns", merged(columns), "pink", "icing")

    def _arch(self, center_x, base_y, half_width, straight, steps=14):
        points = [(center_x - half_width, base_y), (center_x - half_width, base_y + straight)]
        points += [(center_x - half_width * math.cos(math.pi * step / steps), base_y + straight + half_width * math.sin(math.pi * step / steps))
                   for step in range(1, steps)]
        return points + [(center_x + half_width, base_y + straight), (center_x + half_width, base_y)]

    def _plate(self, outline, back_z, front_z):
        shape = Shape()
        rings = [[shape.add_point((x, y, z)) for x, y in outline] for z in (back_z, front_z)]
        shape.join_rings(rings)
        shape.close_ends(rings)
        return shape

    def _evenly_spaced(self, path, count):
        path = [Vector(point) for point in path]
        lengths = [0.0]
        for start, end in zip(path, path[1:]):
            lengths.append(lengths[-1] + (end - start).length)
        spaced = []
        span = 0
        for step in range(count):
            wanted = lengths[-1] * step / (count - 1)
            while span < len(path) - 2 and lengths[span + 1] < wanted:
                span += 1
            share = (wanted - lengths[span]) / max(1e-9, lengths[span + 1] - lengths[span])
            spaced.append(path[span].lerp(path[span + 1], share))
        return spaced

    def _striped_tube(self, path, radius, stripes, sides=8):
        stops = []
        for index in range(stripes * 2):
            stops += [(index + 0.06, index % 2), (index + 0.94, index % 2)]
        dense = self._evenly_spaced(path, 160)
        points = [dense[min(159, round(159 * stop / (stripes * 2)))] for stop, _ in stops]
        shape = tube(points, [radius] * len(points), sides)
        for ring, (_, painted) in enumerate(stops):
            for side in range(sides):
                shape.weights[ring * sides + side] = float(painted)
        return shape

    def _build_door(self):
        outline = self._arch(0.0, 0.10, 0.52, 0.92)
        wall = self.front_z
        self.scene.add("hut", "door", self._plate(outline, wall - 0.05, wall + 0.10), "red", sharp_angle=40)
        border = [Vector((x, y, wall + 0.10)) for x, y in self._arch(0.0, 0.05, 0.62, 0.97)]
        self.scene.add("hut", "door_arch", self._striped_tube(border, 0.115, 13), "icing", "red")
        center = Vector((0.0, 1.10, wall + 0.14))
        ring = [center + Vector((math.sin(math.tau * step / 22), math.cos(math.tau * step / 22), 0.0)) * 0.235 for step in range(22)]
        wreath = tube(ring, [0.085 * (1.0 + 0.22 * math.sin(step * 2.6)) for step in range(22)], 7, 0.8, closed=True)
        self.scene.add("hut", "wreath", wreath, "green")
        berries = [ellipsoid(center + Vector((math.sin(turn), math.cos(turn), 0.0)) * 0.24 + Vector((0.0, 0.0, 0.07)), (0.032,) * 3, 6, 4)
                   for turn in [math.tau * step / 7 for step in range(7)]]
        berries.append(ellipsoid((0.32, 0.55, wall + 0.14), (0.07, 0.07, 0.05), 8, 6))
        self.scene.add("hut", "berries", merged(berries), "yellow")
        mat = ellipsoid((0.0, 0.12, wall + 0.62), (1.05, 0.17, 0.72), 26, 8,
                        lambda direction: (1.0 + 0.10 * noise.noise(direction * 2.0), 1.0))
        self.scene.add("hut", "door_mat", mat, "pink")

    def _build_windows(self):
        panes, frames, bars = [], [], []
        wall = self.front_z
        for x in (-1.18, 1.18):
            panes.append(self._plate(self._arch(x, 1.92, 0.34, 0.26), wall - 0.05, wall + 0.05))
            arch = [Vector((px, py, wall + 0.06)) for px, py in self._arch(x, 1.88, 0.40, 0.29)]
            frames.append(self._striped_tube(arch + [arch[0] + Vector((0.01, 0.0, 0.0))], 0.075, 11, 7))
            bars.append(tube([(x, 1.92, wall + 0.07), (x, 2.50, wall + 0.07)], [0.030, 0.030], 6))
            bars.append(tube([(x - 0.32, 2.20, wall + 0.07), (x + 0.32, 2.20, wall + 0.07)], [0.030, 0.030], 6))
            bars.append(tube([(x + 0.40 * (step / 6.0 - 1.0), 1.87 + 0.035 * (-1.0) ** step, wall + 0.14) for step in range(13)],
                             [0.032] * 13, 6))
        self.scene.add("hut", "window_panes", merged(panes), "glow", sharp_angle=40)
        self.scene.add("hut", "window_frames", merged(frames), "icing", "red")
        self.scene.add("hut", "window_bars", merged(bars), "green")

    def _text(self, line, center, height):
        curve = bpy.data.curves.new("text", "FONT")
        curve.body = line
        curve.align_x, curve.align_y = "CENTER", "CENTER"
        curve.size = height
        curve.extrude = 0.02
        curve.offset = 0.012
        curve.resolution_u = 2
        lettering = bpy.data.objects.new("text", curve)
        bpy.context.scene.collection.objects.link(lettering)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(lettering.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        shape = Shape()
        for vertex in mesh.vertices:
            shape.add_point(Vector(center) + vertex.co)
        shape.faces = [tuple(polygon.vertices) for polygon in mesh.polygons]
        bpy.data.objects.remove(lettering)
        return shape

    def _build_signs(self):
        wall = self.front_z
        plate = [(-0.92, 3.62), (-0.92, 3.26), (-0.80, 3.16), (-0.52, 3.12), (-0.38, 2.96), (0.0, 2.88), (0.38, 2.96),
                 (0.52, 3.12), (0.80, 3.16), (0.92, 3.26), (0.92, 3.62)]
        board = [(1.10, 0.34), (2.00, 0.34), (2.00, 1.02), (1.10, 1.02)]
        welcome = [(-1.72, 0.66), (-0.88, 0.66), (-0.88, 0.88), (-1.72, 0.88)]
        self.scene.add("hut", "sign_plates", merged([self._plate(plate, wall - 0.05, wall + 0.09),
                                                    self._plate(board, wall + 0.30, wall + 0.40)]), "red", sharp_angle=30)
        rims = [tube([(x, y, wall + 0.08) for x, y in plate], [0.05] * len(plate), 6, closed=True),
                tube([(x, y, wall + 0.38) for x, y in board], [0.05] * 4, 6, closed=True),
                self._plate(welcome, wall + 0.52, wall + 0.60)]
        self.scene.add("hut", "sign_rims", merged(rims), "green")
        legs = [tube([(x, 0.0, wall + 0.42), (x, 0.36, wall + 0.36)], [0.05, 0.05], 6) for x in (1.25, 1.85)]
        self.scene.add("hut", "sign_legs", merged(legs), "red")
        texts = [self._text("Komoda and", (0.0, 3.44, wall + 0.10), 0.30), self._text("Amiga +", (0.0, 3.13, wall + 0.10), 0.27),
                 self._text("FREE", (1.55, 0.84, wall + 0.41), 0.26), self._text("Samples", (1.55, 0.54, wall + 0.41), 0.21),
                 self._text("WELCOME", (-1.30, 0.77, wall + 0.61), 0.15)]
        self.scene.add("hut", "sign_texts", merged(texts), "icing", sharp_angle=30)

    def _build_canes(self):
        canes = []
        for x in (-self.half_width - 0.05, self.half_width + 0.05):
            z = self.front_z + 0.42
            path = [Vector((x + 0.17, 0.0, z)), Vector((x + 0.17, 1.12, z))]
            path += [Vector((x + 0.17 * math.cos(math.pi * step / 8), 1.12 + 0.19 * math.sin(math.pi * step / 8), z)) for step in range(1, 9)]
            path.append(Vector((x - 0.17, 0.98, z)))
            canes.append(self._striped_tube(path, 0.085, 9))
        self.scene.add("hut", "canes", merged(canes), "icing", "red")

    def _build_cookie_men(self):
        dough, icing, caps = [], [], []
        for x, z in ((-1.30, self.front_z + 0.44), (-2.35, self.front_z + 1.15)):
            place = Vector((x, 0.0, z))
            limbs = [((0.0, 0.62, 0.0), (0.20, 0.25, 0.08)), ((0.0, 1.02, 0.0), (0.20, 0.20, 0.085)),
                     ((-0.24, 0.72, 0.0), (0.15, 0.085, 0.07)), ((0.24, 0.72, 0.0), (0.15, 0.085, 0.07)),
                     ((-0.11, 0.33, 0.0), (0.10, 0.20, 0.075)), ((0.11, 0.33, 0.0), (0.10, 0.20, 0.075))]
            dough += [ellipsoid(place + Vector(center), radii, 12, 8) for center, radii in limbs]
            dots = [(-0.07, 1.06), (0.07, 1.06), (0.0, 0.70), (0.0, 0.56)] + [(0.09 * math.sin(turn), 1.00 - 0.09 * math.cos(turn))
                                                                             for turn in (-0.9, -0.45, 0.0, 0.45, 0.9)]
            icing += [ellipsoid(place + Vector((dot_x, dot_y, 0.08)), (0.022, 0.022, 0.018), 6, 4) for dot_x, dot_y in dots]
            caps.append(ellipsoid(place + Vector((0.02, 1.21, 0.0)), (0.17, 0.10, 0.10), 12, 7))
            icing.append(tube([place + Vector((side, 1.145, 0.05)) for side in (-0.17, -0.08, 0.0, 0.08, 0.17)], [0.045] * 5, 7))
        self.scene.add("hut", "cookie_men", merged(dough), "cookie")
        self.scene.add("hut", "cookie_icing", merged(icing), "icing")
        self.scene.add("hut", "cookie_caps", merged(caps), "red")

    def _build_gifts(self):
        for name, x, z, size, box_slot, ribbon_slot in (("first", -3.55, 1.62, 0.27, "icing", "red"), ("second", -2.95, 1.50, 0.29, "red", "yellow"),
                                                        ("third", -4.20, 1.40, 0.26, "green", "red")):
            z += self.front_z
            corners = [(x - size, 0.02), (x + size, 0.02), (x + size, 0.02 + size * 1.7), (x - size, 0.02 + size * 1.7)]
            self.scene.add("hut", name + "_gift", self._plate(corners, z - size, z + size), box_slot, sharp_angle=40)
            top = 0.02 + size * 1.7
            wide = size * 0.24
            bands = [self._plate([(x - wide, 0.02), (x + wide, 0.02), (x + wide, top + 0.02), (x - wide, top + 0.02)], z - size - 0.02, z + size + 0.02),
                     self._plate([(x - size - 0.02, 0.02), (x + size + 0.02, 0.02), (x + size + 0.02, top + 0.02), (x - size - 0.02, top + 0.02)], z - wide, z + wide)]
            bands += [ellipsoid((x + sign * size * 0.42, top + 0.09, z), (size * 0.42, 0.10, 0.09), 9, 6) for sign in (-1.0, 1.0)]
            self.scene.add("hut", name + "_ribbon", merged(bands), ribbon_slot, sharp_angle=40)

    def _build_snow_base(self):
        base = ellipsoid((-0.45, -0.86, 0.75), (5.4, 1.0, 4.6), 40, 12,
                         lambda direction: (1.0 + 0.10 * noise.noise(direction * 2.5), 1.0))
        self.scene.add("hut", "snow_base", base, "icing")

    def build(self):
        self._build_walls()
        self._build_roof()
        self._build_candies()
        self._build_columns()
        self._build_door()
        self._build_windows()
        self._build_signs()
        self._build_canes()
        self._build_cookie_men()
        self._build_gifts()
        self._build_snow_base()
        OcclusionBaker(0.9, 0.6, {"glow": 0.0}).bake(self.scene.pieces["hut"])
        self.scene.report()


bpy.ops.wm.read_factory_settings(use_empty=True)
GingerbreadHutBuilder().build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WINTER_FOLDER, "models", "gingerbread_hut.blend"), compress=True)
