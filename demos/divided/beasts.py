import math

import numpy

from lib.animals.dragon import catmull_rom, mottling, normalized, surface_normals, unit_or_fallback
from lib.animals.shark import hermite_profile
from lib.fantasy.anatomy import smoothstep
from lib.fantasy.gpu_mesh import Sway, SwiftFigure
from lib.fantasy.human_head import bell, box_blurred, mixed
from lib.fantasy.rig import mirrored, mirrored_all, side_name
from lib.fantasy.sculpting import Blob, BlobSkin, FineSculptor, Undercoat, surface_hit, tuft_cloud
from lib.fantasy.sorcerer import RobeFolds
from lib.fantasy.troll import StoneLumps, Troll, TrollModel
from lib.fantasy.vampire import PointedEars
from lib.fantasy.werewolf import Werewolf, WerewolfModel


class HowlerModel(WerewolfModel):

    def build_skeleton(self):
        self.configure_howler()
        return super().build_skeleton()

    def configure_howler(self):
        self.leather = (0.17, 0.10, 0.07)
        self.brass = (0.58, 0.44, 0.20)
        self.scar = (0.46, 0.27, 0.27)
        self.pad = (0.10, 0.08, 0.09)
        self.thread = (0.62, 0.56, 0.40)
        self.torso_relief.ring_count = 140
        self.torso_relief.segment_count = 160
        self.ear_rows = 44
        self.ear_columns = 33
        self.coat_rows = 112
        self.coat_columns = 193
        self.coat_ripple = 0.0035
        self.sleeve_folds = RobeFolds(7, 0.004, 0.012, 0.07, 0.75, 9, 52, 96)
        self.trouser_folds = RobeFolds(8, 0.003, 0.010, 0.09, 0.7, 11, 56, 84)
        self.patches = ((0.9, 0.92, 0.22, 0.075, (0.24, 0.17, 0.12)), (-1.5, 1.12, 0.20, 0.060, (0.12, 0.22, 0.26)),
                        (-0.4, 0.66, 0.17, 0.070, (0.27, 0.23, 0.13)), (2.0, 0.80, 0.16, 0.065, (0.20, 0.12, 0.13)))
        self.fur_radius_share = 0.50
        self.chest_fur = 520
        self.mane_fur = 1500
        self.arm_fur = 620
        self.thigh_fur = 260
        self.shin_fur = 620
        self.ruff_fur = 1500
        self.face_fur = 1100
        self.collar_fur = 420
        self.head_stations = ((-0.108, 1.800, 0.004, 0.004), (-0.098, 1.800, 0.034, 0.032), (-0.070, 1.802, 0.064, 0.060),
                              (-0.030, 1.804, 0.083, 0.076), (0.010, 1.803, 0.087, 0.079), (0.050, 1.799, 0.080, 0.068),
                              (0.085, 1.792, 0.065, 0.054), (0.120, 1.783, 0.048, 0.043), (0.170, 1.773, 0.040, 0.035),
                              (0.220, 1.765, 0.035, 0.030), (0.250, 1.760, 0.030, 0.026), (0.266, 1.758, 0.019, 0.017),
                              (0.271, 1.758, 0.003, 0.003))
        self.head_rows = 150
        self.head_columns = 121
        self.eye_spot = (0.090, 0.98)
        self.eyeball_radius = 0.0145
        self.eyeball_depth = 0.0025

    def built(self, builder, group=("pelvis",)):
        if not isinstance(self.sculptor, FineSculptor):
            self.sculptor = FineSculptor(self.mesh, 1.5, (self.fur_mid, self.fur_dark, self.muzzle),
                                         Undercoat(0.0022, 0.30))
        return super().built(builder, group)

    def grow_fur(self, chunk, count, flow, length, radius, droop, keep=None):
        generator = self.generator
        positions, normals = self.surface_since(chunk)
        normals = normalized(normals)
        candidates = numpy.arange(len(positions)) if keep is None else numpy.nonzero(keep(positions, normals))[0]
        if len(candidates) == 0:
            return
        chosen = generator.choice(candidates, size=count)
        normals = normals[chosen]
        lift = generator.uniform(0.25, 0.65, (count, 1))
        directions = normalized(normals * lift + numpy.asarray(flow) + generator.normal(0.0, 0.20, (count, 3)))
        roots = positions[chosen] - normals * 0.003
        clumps = 0.5 + 0.5 * numpy.sin(roots[:, 0] * 45.0 + 2.0 * numpy.sin(roots[:, 1] * 38.0) + roots[:, 2] * 31.0)
        shade = numpy.clip(0.65 * clumps + generator.uniform(0.0, 0.45, count), 0.0, 1.0)[:, None]
        dark, middle, light = (numpy.asarray(color) for color in (self.fur_dark, self.fur_mid, self.fur_light))
        tuft_cloud(self.mesh, roots, normals, directions, generator.uniform(*length, count),
                   generator.uniform(*radius, count) * self.fur_radius_share, numpy.full(count, droop),
                   dark + (middle - dark) * shade, middle + (light - middle) * shade, rings=5)

    def double_sheet(self, grid, outer_color, inner_color, thickness, weights=None, blend_target=None,
                     fallback=(0.0, 0.0, -1.0)):
        if len(grid) == self.coat_rows:
            around = numpy.arctan2(grid[..., 0], self.cape_center_z - grid[..., 2])
            height = grid[..., 1]
            drop = numpy.linspace(0.0, 1.0, len(grid))[:, None]
            ripple = numpy.sin(around * 29.0 + 7.0 * drop + 2.0 * numpy.sin(around * 5.0))
            outward = normalized(grid * (1.0, 0.0, 1.0) - (0.0, 0.0, self.cape_center_z))
            grid = grid + outward * (self.coat_ripple * (0.2 + 0.8 * drop) * ripple)[..., None]
            weave = 1.0 + 0.07 * numpy.sin(height * 520.0) * numpy.sin(around * 95.0)
            outer_color = self.patched(outer_color, around, height) * (weave * (0.90 + 0.10 * ripple))[..., None]
        super().double_sheet(grid, outer_color, inner_color, thickness, weights, blend_target, fallback)

    def patched(self, colors, around, height):
        for center, level, half_angle, half_height, color in self.patches:
            across = numpy.abs(around - center) / half_angle
            upward = numpy.abs(height - level) / half_height
            edge = numpy.maximum(across, upward)
            colors = mixed(colors, color, 1.0 - smoothstep((edge - 0.94) / 0.08))
            dashes = numpy.sin(around * 110.0) * numpy.sin(height * 330.0) > -0.05
            colors = mixed(colors, self.thread, 0.8 * numpy.exp(-((edge - 0.90) / 0.045) ** 2) * dashes)
        return colors

    def build_coat_collar(self):
        chunk = len(self.mesh.positions)
        super().build_coat_collar()
        self.grow_fur(chunk, self.collar_fur, (0.0, 0.1, -0.2), (0.035, 0.065), (0.008, 0.013), 0.5,
                      lambda points, normals: points[:, 1] > 1.635)

    def build_torso(self):
        chunk = len(self.mesh.positions)
        super().build_torso()
        body = self.surface_since(chunk)[0]
        self.use_bones("pelvis", "chest")
        self.build_scars(body)
        self.build_baldric(body)
        self.build_rope_belt()

    def build_scars(self, body):
        for number in range(3):
            points = []
            for along in numpy.linspace(0.0, 1.0, 9):
                angle = 0.10 + 0.115 * number + 0.42 * along
                height = 1.475 - 0.16 * along + 0.012 * number
                direction = numpy.array((math.sin(angle), 0.0, math.cos(angle)))
                points.append(surface_hit(body, (0.0, height, 0.0), direction, 0.997) + direction * 0.0005)
            centers = catmull_rom(points, 44)
            thickness = 0.0045 * numpy.sin(numpy.linspace(0.1, math.pi - 0.1, 44)) ** 0.7
            jagged = 1.0 + 0.25 * numpy.sin(numpy.arange(44) * 1.7)
            self.sculptor.sweep(centers, thickness * jagged, thickness * 0.6, self.scar, up_hint=(0.0, 0.0, 1.0),
                                segments=10, cap_start=True, cap_end=True, mottle=0.15)

    def build_baldric(self, body):
        points = []
        for along in numpy.linspace(0.0, 1.0, 15):
            angle = -0.95 + 1.75 * along
            height = 1.530 - 0.49 * along
            direction = numpy.array((math.sin(angle), 0.0, math.cos(angle)))
            points.append(surface_hit(body, (0.0, height, 0.0), direction, 0.985) + direction * 0.007)
        centers = catmull_rom(points, 90)
        outward = normalized(centers * (1.0, 0.0, 1.0))
        tangents = normalized(numpy.gradient(centers, axis=0))
        across = normalized(numpy.cross(outward, tangents))
        spread = numpy.linspace(-1.0, 1.0, 13)
        bulge = 0.0035 * (1.0 - spread ** 4)
        grid = (centers[:, None, :] + across[:, None, :] * (0.021 * spread)[None, :, None]
                + outward[:, None, :] * bulge[None, :, None])
        normals = unit_or_fallback(surface_normals(grid, grid - outward[:, None, :], False), outward[:, None, :])
        stitches = (numpy.abs(numpy.abs(spread)[None, :] - 0.75) < 0.1) & (numpy.arange(90)[:, None] % 4 < 2)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.leather), grid.shape), self.thread,
                       0.7 * stitches.astype(numpy.float64))
        self.mesh.add_grid(grid, normals, colors * mottling(grid * 4.0, 0.20)[..., None])
        for place in range(8, 88, 10):
            self.sculptor.ellipsoid(centers[place] + outward[place] * 0.004, tuple(outward[place]), 0.0045, 0.0065,
                                    0.0065, self.brass, rings=8, segments=10, mottle=0.05)

    def build_rope_belt(self):
        angles = numpy.linspace(0.0, 2.0 * math.pi, 241)
        for phase in (0.0, math.pi):
            twist = angles * 38.0 + phase
            centers = numpy.stack(((0.182 + 0.006 * numpy.sin(twist)) * numpy.sin(angles),
                                   0.985 + 0.006 * numpy.cos(twist),
                                   -0.010 + (0.126 + 0.006 * numpy.sin(twist)) * numpy.cos(angles)), axis=-1)
            thickness = numpy.full(len(centers), 0.0068)
            self.sculptor.sweep(centers, thickness, thickness, self.thread, up_hint=(0.0, 1.0, 0.0), segments=8,
                                mottle=0.18)

    def head_surface(self):
        depths, middles, widths, heights = (numpy.array(column) for column in zip(*self.head_stations))
        progress = numpy.linspace(0.0, 1.0, self.head_rows)
        depth = depths[0] + (depths[-1] - depths[0]) * (0.75 * progress + 0.25 * (0.5 - 0.5 * numpy.cos(
            math.pi * progress)))
        middle, width, height = (hermite_profile(depths, values, depth)[:, None] for values in
                                 (middles, widths, heights))
        width, height = numpy.maximum(width, 0.002), numpy.maximum(height, 0.002)
        angle = numpy.linspace(-math.pi, math.pi, self.head_columns)[None, :]
        turn = numpy.abs(angle)
        depth = depth[:, None]
        eye_depth, eye_angle = self.eye_spot
        relief = (0.0095 * bell(depth, turn, (eye_depth - 0.016, eye_angle - 0.36), (0.022, 0.24))
                  - 0.0110 * bell(depth, turn, (eye_depth + 0.002, eye_angle), (0.017, 0.24))
                  + 0.0070 * bell(depth, turn, (eye_depth - 0.004, eye_angle + 0.48), (0.026, 0.22))
                  + 0.0120 * bell(depth, turn, (0.000, 1.95), (0.040, 0.45))
                  - 0.0045 * bell(depth, turn, (0.075, 0.0), (0.040, 0.16))
                  - 0.0022 * bell(depth, turn, (0.250, 0.0), (0.030, 0.10))
                  + 0.0050 * bell(depth, turn, (0.232, 1.60), (0.024, 0.45))
                  - 0.0035 * bell(depth, turn, (0.165, 1.25), (0.030, 0.25)))
        snarl = numpy.sin(depth * 2.0 * math.pi / 0.0125 + 1.5 * turn) * bell(depth, turn, (0.160, 0.55), (0.034, 0.42))
        relief = relief + 0.0016 * snarl
        reach = numpy.clip(height / 0.02, 0.0, 1.0)
        grid = numpy.stack(((width + relief * reach) * numpy.sin(angle),
                            middle + (height + relief * reach) * numpy.cos(angle),
                            numpy.broadcast_to(depth, relief.shape)), axis=-1)
        inside = numpy.stack((numpy.zeros_like(relief), numpy.broadcast_to(middle, relief.shape), grid[..., 2]),
                             axis=-1)
        normals = unit_or_fallback(surface_normals(grid, inside, True), numpy.array((0.0, 0.0, 1.0)))
        return grid, normals, relief, depth, turn, snarl

    def head_colors(self, grid, relief, depth, turn, snarl):
        fur = mixed(numpy.broadcast_to(numpy.asarray(self.fur_mid), grid.shape), self.muzzle,
                    smoothstep((depth - 0.09) / 0.06) * numpy.ones_like(turn))
        fur = mixed(fur, self.fur_dark, 0.65 * numpy.exp(-(turn / 0.35) ** 2) * smoothstep((0.24 - depth) / 0.1))
        fur = mixed(fur, self.fur_light, 0.40 * smoothstep((turn - 1.7) / 0.6))
        fur = mixed(fur, self.fur_dark, 0.85 * bell(depth, turn, self.eye_spot, (0.020, 0.30)))
        cavity = numpy.clip((box_blurred(relief, 5) - relief) / 0.003, -0.3, 1.0)
        streaks = 1.0 + 0.10 * numpy.sin(turn * 47.0 + depth * 90.0) - 0.12 * (0.5 - 0.5 * snarl)
        return fur * ((1.0 - 0.35 * cavity) * streaks * mottling(grid * 1.6, 0.10))[..., None]

    def eye_frame(self, side):
        grid, normals, _, _, _, _ = self.head_surface()
        row = int(numpy.abs(grid[:, 0, 2] - self.eye_spot[0]).argmin())
        column = int(round((self.eye_spot[1] / math.pi + 1.0) / 2.0 * (self.head_columns - 1)))
        point, normal = mirrored(grid[row, column], side), mirrored(normals[row, column], side)
        gaze = normalized(normal * 0.45 + (0.0, -0.05, 0.85))
        slant = numpy.array((side, 0.42, -0.10))
        slant = normalized(slant - gaze * (slant @ gaze))
        upward = numpy.cross(gaze, slant) * side
        return point - normal * self.eyeball_depth, gaze, slant, upward

    def build_head(self):
        sculptor = self.sculptor
        self.use_bones("head")
        chunk = len(self.mesh.positions)
        grid, normals, relief, depth, turn, snarl = self.head_surface()
        self.mesh.add_grid(grid, normals, self.head_colors(grid, relief, depth, turn, snarl))
        self.grow_fur(chunk, self.ruff_fur, (0.0, -0.35, -1.0), (0.035, 0.075), (0.007, 0.012), 0.30,
                      lambda points, normals: points[:, 2] < 0.035)
        eyes = [self.eye_frame(side)[0] for side in (1.0, -1.0)]

        def bare_face(points, normals):
            clear = numpy.all([numpy.linalg.norm(points - eye, axis=1) > 0.021 for eye in eyes], axis=0)
            return clear & (points[:, 2] > 0.03) & (points[:, 2] < 0.225) & (normals[:, 1] > -0.7)

        self.grow_fur(chunk, self.face_fur, (0.0, -0.05, -1.0), (0.010, 0.022), (0.0035, 0.0060), 0.10, bare_face)
        for side in (1.0, -1.0):
            chunk = len(self.mesh.positions)
            self.build_ear(side)
            self.grow_fur(chunk, 170, (side * 0.3, 0.9, 0.1), (0.018, 0.034), (0.004, 0.007), 0.0,
                          lambda points, normals: points[:, 1] < 1.955)
            self.build_eye_socket(side)
            self.build_whiskers(side)
        self.build_nose()
        self.build_mouth()

    def build_eye_socket(self, side):
        sculptor = self.sculptor
        center, gaze, slant, upward = self.eye_frame(side)
        radius = self.eyeball_radius
        sculptor.ellipsoid(center + gaze * radius * 0.985, gaze, 0.0010, 0.0024, 0.0078, self.nose,
                           up_hint=tuple(upward), rings=8, segments=12, mottle=0.0)
        around = numpy.linspace(0.0, 2.0 * math.pi, 57)
        across, rise = 0.0133 * numpy.cos(around), numpy.sin(around)
        rise = numpy.where(rise > 0.0, 0.0072, 0.0062) * numpy.sign(rise) * numpy.abs(rise) ** 1.2
        lift = numpy.sqrt(numpy.clip((radius + 0.0012) ** 2 - across ** 2 - rise ** 2, 0.0, None))
        rim = center + across[:, None] * slant + rise[:, None] * upward + lift[:, None] * gaze
        thickness = numpy.full(len(rim), 0.0024)
        sculptor.sweep(rim, thickness, thickness, self.lip, up_hint=tuple(gaze), segments=10, mottle=0.0)
        sculptor.ellipsoid(center + upward * 0.0125 + gaze * 0.0095 + slant * 0.002, slant, 0.026, 0.0062, 0.0075,
                           self.fur_dark, up_hint=tuple(gaze), rings=18, segments=16, mottle=0.12)

    def build_eyes(self):
        for side in (1.0, -1.0):
            center, gaze, _, upward = self.eye_frame(side)
            self.sculptor.ellipsoid(center, gaze, self.eyeball_radius, self.eyeball_radius, self.eyeball_radius,
                                    self.eye_color, up_hint=tuple(upward), mottle=0.0)

    def build_nose(self):
        sculptor = self.sculptor
        sculptor.ellipsoid((0.0, 1.772, 0.263), (0.0, 0.25, 1.0), 0.019, 0.023, 0.016, self.nose,
                           up_hint=(0.0, 1.0, 0.0), rings=20, segments=26, mottle=0.12)
        sculptor.tube(((0.0, 1.764, 0.281), (0.0, 1.750, 0.277), (0.0, 1.738, 0.268)),
                      ((0.0, 0.0028, 0.0028), (1.0, 0.0018, 0.0018)), self.lip, rings=10, segments=8, mottle=0.0)
        for side in (1.0, -1.0):
            sculptor.ellipsoid(mirrored((0.014, 1.768, 0.268), side), mirrored((0.6, 0.0, 1.0), side), 0.012, 0.0095,
                               0.0090, self.nose, rings=14, segments=16, mottle=0.12)
            sculptor.ellipsoid(mirrored((0.0125, 1.768, 0.2785), side), mirrored((0.5, -0.1, 1.0), side), 0.0035,
                               0.0052, 0.0042, (0.008, 0.006, 0.008), rings=8, segments=12, mottle=0.0)

    def build_whiskers(self, side):
        generator = self.generator
        for row in range(3):
            for place in range(5):
                root = mirrored((0.0355 - 0.0012 * place, 1.752 + 0.008 * row, 0.205 + 0.009 * place), side)
                reach = generator.uniform(0.055, 0.095)
                heading = normalized((side, 0.25 * (row - 1) + generator.normal(0.0, 0.08), -0.35 + 0.12 * place))
                centers = catmull_rom((root, root + heading * reach * 0.5, root + heading * reach - (0.0, 0.012, 0.0)),
                                      10)
                thickness = numpy.linspace(0.0009, 0.0002, 10)
                self.sculptor.sweep(centers, thickness, thickness, self.fur_light, segments=5, mottle=0.0)

    def build_mouth(self):
        super().build_mouth()
        sculptor = self.sculptor
        for bone, turn, shift in (("head", -1.0, 0.002), ("jaw", 1.0, -0.010)):
            self.use_bones(bone)
            for angle in numpy.linspace(-0.85, 0.85, 6):
                depth = 0.236 + 0.018 * math.cos(angle)
                base = (0.017 * math.sin(angle), self.jaw.mouth_line_height(depth) + shift, depth)
                sculptor.spike(base, (0.0, turn, 0.12), 0.0125, 0.0032, self.teeth)
        self.use_bones("jaw")
        sculptor.tube(((0.0, 1.7355, 0.07), (0.0, 1.7360, 0.14), (0.0, 1.7340, 0.205)),
                      ((0.0, 0.0012, 0.0012), (1.0, 0.0008, 0.0008)), self.mouth_inside, rings=14, segments=8,
                      mottle=0.0)
        self.use_bones("head", "jaw")

    def build_hand(self, side):
        chunk = len(self.mesh.positions)
        super().build_hand(side)
        self.grow_fur(chunk, 260, (0.0, -1.0, 0.0), (0.014, 0.028), (0.0035, 0.0060), 0.1,
                      lambda points, normals: (points[:, 1] > self.wrists[side][1] - 0.125)
                      & (normals[:, 0] * side > 0.1))
        size = self.hand_size
        direction = normalized(self.hand_directions[side])
        palm = numpy.asarray(self.palm_normals[side], dtype=numpy.float64)
        palm = normalized(palm - direction * (palm @ direction))
        across = numpy.cross(direction, palm)
        center = numpy.asarray(self.wrists[side]) + direction * 0.04 * size + palm * 0.017 * size
        self.sculptor.ellipsoid(center - direction * 0.012, tuple(direction), 0.026, 0.030, 0.010, self.pad,
                                up_hint=tuple(palm), rings=14, segments=16, mottle=0.25)
        for offset in (-0.027, -0.009, 0.009, 0.027):
            self.sculptor.ellipsoid(center + (direction * 0.030 + across * offset) * size, tuple(direction), 0.013, 0.011,
                                    0.009, self.pad, up_hint=tuple(palm), rings=10, segments=12, mottle=0.25)

    def build_leg(self, side):
        chunk = len(self.mesh.positions)
        super().build_leg(side)
        toe_height = self.ankles[1] + 0.02
        self.grow_fur(chunk, 320, (0.0, -0.25, 1.0), (0.016, 0.032), (0.004, 0.007), 0.35,
                      lambda points, normals: (points[:, 1] < toe_height) & (points[:, 2] < 0.27)
                      & (normals[:, 1] > 0.05))


class RuggedStone(StoneLumps):

    def __init__(self, size, relief, vertices_per_lump):
        super().__init__(size, relief)
        self.vertices_per_lump = vertices_per_lump
        self.crack_depth = 0.0045
        self.crack_darkening = 0.42
        self.pore_depth = 0.0016

    def displace(self, grid, centers, widths, heights, around):
        grid, shade = super().displace(grid, centers, widths, heights, around)
        x, y, z = grid[..., 0], grid[..., 1], grid[..., 2]
        bends = 1.4 * numpy.sin(y * 31.0 + z * 17.0) + 0.8 * numpy.sin(x * 47.0 - z * 29.0)
        veins = numpy.sin(x * 38.0 + y * 21.0 - z * 26.0 + bends)
        cracks = numpy.exp(-(veins / 0.10) ** 2) * smoothstep((numpy.sin(x * 13.0 - y * 17.0 + z * 11.0) + 0.1) / 0.5)
        pores = numpy.sin(x * 310.0 + bends) * numpy.sin(y * 290.0) * numpy.sin(z * 330.0 - bends)
        girth = numpy.clip((widths + heights) / 0.12, 0.0, 1.0)[:, None]
        outward = unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))
        grid = grid - outward * ((self.crack_depth * cracks + self.pore_depth * pores) * girth)[..., None]
        return grid, shade * (1.0 - self.crack_darkening * cracks * girth) * (1.0 - 0.08 * pores)


class BridgeTrollModel(PointedEars, TrollModel):

    def build_skeleton(self):
        self.configure_bridge_troll()
        return super().build_skeleton()

    def configure_bridge_troll(self):
        self.ear_inside = (0.60, 0.44, 0.38)
        self.gum = (0.40, 0.18, 0.17)
        self.sclera = (0.80, 0.72, 0.46)
        self.moss_dark = (0.10, 0.17, 0.06)
        self.moss_light = (0.36, 0.46, 0.17)
        self.mud = (0.20, 0.15, 0.10)
        self.hide = (0.30, 0.20, 0.13)
        self.hide_trim = (0.46, 0.35, 0.22)
        self.rope = (0.56, 0.46, 0.30)
        self.bone = (0.80, 0.75, 0.60)
        self.iron = (0.33, 0.30, 0.29)
        self.body_lumps = RuggedStone(0.075, 0.32, 5)
        self.limb_lumps = RuggedStone(0.050, 0.28, 4)
        self.fine_lumps = RuggedStone(0.030, 0.22, 4)
        self.torso_lumps = RuggedStone(0.045, 0.20, 4)
        self.torso_relief.texture = self.torso_lumps
        self.head_middle = (0.0, 1.165, 0.235)
        self.head_rows = 150
        self.head_columns = 181
        self.wart_count = 34
        self.eye_place = (0.050, 1.238, 0.3400)
        self.eyeball_radius = 0.0160
        self.ear_base = (0.108, 1.225, 0.185)
        self.ear_tip = (0.285, 1.375, 0.060)
        self.ear_facing = (0.35, 0.05, 1.0)
        self.ear_width = 0.050
        self.ear_cup = 0.020
        self.ear_thickness = 0.006
        self.ear_rows = 46
        self.ear_columns = 33
        self.head_hair_count = 210
        self.wild_hair_count = 34
        self.arm_hair_count = 24
        self.hip_hair_count = 40
        self.hair_root_radius = 0.0062
        self.hair_tip_radius = 0.0010
        self.moss_tufts = 1300

    def built(self, builder, group=("pelvis",)):
        if not isinstance(self.sculptor, FineSculptor):
            self.sculptor = FineSculptor(self.mesh, 1.35, (self.skin,), Undercoat(0.0020, 0.22))
        return super().built(builder, group)

    def body_so_far(self):
        return numpy.concatenate(self.mesh.positions).astype(numpy.float64)

    def build_torso(self):
        super().build_torso()
        self.torso_count = self.mesh.vertex_count

    def build_body(self):
        super().build_body()
        body = self.body_so_far()[:self.torso_count]
        self.build_moss()
        self.use_bones("chest")
        self.build_necklace(body)
        self.use_bones("pelvis")
        self.build_loincloth(body)
        for side in (1.0, -1.0):
            self.build_bindings(side)

    def tint_patches(self, part):
        positions, normals, colors, _ = part
        stone = colors[:self.stone_count].copy()
        super().tint_patches((positions[:self.stone_count], None, stone, None))
        x, y, z = positions[:self.stone_count].T
        growth = numpy.sin(x * 19.0 + 2.0 * numpy.sin(z * 13.0)) * numpy.sin(z * 23.0 + y * 11.0 + 1.0)
        moss = smoothstep((normals[:self.stone_count, 1] - 0.25) / 0.5) * smoothstep((growth + 0.35) / 0.6)
        moss = moss * smoothstep((y - 0.45) / 0.3) * (1.0 - smoothstep((z - 0.22) / 0.08))
        lichen = smoothstep((numpy.sin(x * 61.0 + y * 17.0) * numpy.sin(y * 53.0 - z * 31.0) * numpy.sin(z * 47.0 + 2.0)
                             - 0.42) / 0.12)
        stone = mixed(stone, self.moss_dark, 0.70 * moss)
        stone = mixed(stone, (0.66, 0.66, 0.44), 0.45 * lichen * (1.0 - moss))
        stone = mixed(stone, self.mud, 0.75 * smoothstep((0.16 - y) / 0.14))
        colors[:self.stone_count] = numpy.clip(stone, 0.0, 1.0)

    def build_moss(self):
        self.stone_count = self.mesh.vertex_count
        generator = self.generator
        count = self.moss_tufts
        for names, tufts, keep in (
                (("chest",), count, lambda points: (points[:, 1] > 0.80) & (points[:, 2] < 0.08)
                 & (numpy.abs(points[:, 0]) < 0.21)),
                (("head",), count // 5, lambda points: (points[:, 1] > 1.29) & (points[:, 2] < 0.26)
                 & (numpy.abs(points[:, 0]) < 0.10))):
            positions = self.body_so_far()[:self.stone_count]
            normals = normalized(numpy.concatenate(self.mesh.normals).astype(numpy.float64)[:self.stone_count])
            growth = numpy.sin(positions[:, 0] * 19.0 + 2.0 * numpy.sin(positions[:, 2] * 13.0)) * numpy.sin(
                positions[:, 2] * 23.0 + positions[:, 1] * 11.0 + 1.0)
            candidates = numpy.flatnonzero(keep(positions) & (normals[:, 1] > 0.45) & (growth > -0.1))
            if len(candidates) == 0:
                continue
            chosen = generator.choice(candidates, tufts)
            directions = normalized(normals[chosen] + generator.normal(0.0, 0.45, (tufts, 3)))
            shade = generator.uniform(0.0, 1.0, (tufts, 1))
            dark, light = numpy.asarray(self.moss_dark), numpy.asarray(self.moss_light)
            self.use_bones(*names)
            tuft_cloud(self.mesh, positions[chosen] - normals[chosen] * 0.002, normals[chosen], directions,
                       generator.uniform(0.010, 0.026, tufts), generator.uniform(0.0025, 0.0050, tufts),
                       generator.uniform(0.0, 0.6, tufts), dark * (0.7 + 0.5 * shade),
                       dark + (light - dark) * (0.4 + 0.6 * shade), rings=4)

    def head_blobs(self):
        middle = [Blob(self.head_center, (0.120, 0.120, 0.142), (0.0, 0.35, 1.0)),
                  Blob((0.0, 1.150, 0.315), (0.100, 0.076, 0.100), (0.0, -0.25, 1.0)),
                  Blob((0.0, 1.283, 0.318), (0.100, 0.034, 0.036)),
                  Blob((0.0, 1.236, 0.366), (0.024, 0.026, 0.044), (0.0, -0.6, 1.0)),
                  Blob((0.0, 1.196, 0.412), (0.036, 0.033, 0.037)),
                  Blob((0.0, 1.132, 0.392), (0.068, 0.019, 0.024)),
                  Blob((0.0, 1.082, 0.386), (0.066, 0.019, 0.026)),
                  Blob((0.0, 1.052, 0.352), (0.064, 0.046, 0.052), (0.0, -0.5, 1.0)),
                  Blob((0.0, 1.140, 0.140), (0.095, 0.095, 0.090))]
        paired = [Blob((0.052, 1.274, 0.338), (0.048, 0.021, 0.026), (0.25, 0.0, 1.0)),
                  Blob((0.034, 1.186, 0.398), (0.020, 0.019, 0.026), (0.2, 0.0, 1.0)),
                  Blob((0.050, 1.214, 0.341), (0.030, 0.010, 0.016), (0.3, 0.0, 1.0)),
                  Blob((0.086, 1.203, 0.315), (0.028, 0.027, 0.046), (0.4, -0.1, 1.0)),
                  Blob((0.084, 1.112, 0.292), (0.036, 0.046, 0.062), (0.2, -0.3, 1.0)),
                  Blob((0.090, 1.090, 0.220), (0.036, 0.046, 0.056))]
        return middle + paired + [blob.mirrored() for blob in paired]

    def head_hollows(self):
        paired = [Blob((0.050, 1.238, 0.376), (0.0225, 0.0135, 0.030), (0.12, 0.0, 1.0)),
                  Blob((0.021, 1.176, 0.436), (0.0095, 0.0075, 0.016), (0.0, 0.5, 1.0))]
        return paired + [blob.mirrored() for blob in paired] + [Blob((0.0, 1.107, 0.410), (0.060, 0.0085, 0.036))]

    def build_head(self):
        self.use_bones("head", "jaw")
        skin = BlobSkin(self.head_middle, self.head_blobs(), self.head_hollows())
        polar = math.pi * (0.62 * numpy.linspace(0.0, 1.0, self.head_rows) + 0.38 * numpy.linspace(
            0.0, 1.0, self.head_rows) ** 2)[:, None]
        around = numpy.linspace(0.0, 2.0 * math.pi, self.head_columns)[None, :]
        directions = numpy.stack((numpy.sin(polar) * numpy.sin(around), numpy.sin(polar) * numpy.cos(around),
                                  numpy.cos(polar) * numpy.ones_like(around)), axis=-1)
        reach = skin.reach(directions)
        smooth = skin.center + directions * reach[..., None]
        hollows = skin.hollowness(smooth)
        exposed = smoothstep((hollows.min(axis=0) - 0.003) / 0.010)
        lumps = self.fine_lumps.lumpiness(smooth)
        warts = self.wart_field(directions)
        wrinkles = numpy.sin(smooth[..., 1] * 2.0 * math.pi / 0.016 + 14.0 * numpy.abs(smooth[..., 0])) * bell(
            smooth[..., 0], smooth[..., 1], (0.0, 1.315), (0.085, 0.030)) * (smooth[..., 2] > 0.22)
        relief = exposed * (0.0065 * lumps + 0.0080 * warts + 0.0028 * wrinkles)
        grid = smooth + directions * relief[..., None]
        normals = unit_or_fallback(surface_normals(grid, skin.center, True), directions)
        surface = reach + relief
        cavity = (numpy.clip((box_blurred(surface, 3) - surface) / 0.004, -0.3, 1.0) * 0.35
                  + numpy.clip((box_blurred(surface, 8) - surface) / 0.012, -0.3, 1.0) * 0.25)
        shade = (1.0 - 0.28 * (1.0 - lumps) * exposed) * (1.0 - cavity) * mottling(grid * 1.5, 0.08)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.skin), grid.shape), (0.70, 0.50, 0.42),
                       0.45 * bell(smooth[..., 0], smooth[..., 1], (0.0, 1.192), (0.040, 0.026)) * (
                               smooth[..., 2] > 0.38))
        colors = mixed(colors, (0.50, 0.44, 0.30), 0.55 * warts) * shade[..., None]
        for hollow, color in zip(hollows, (self.dark_crease, self.dark_crease) * 2 + (self.mouth_cavity,)):
            colors = mixed(colors, color, 1.0 - smoothstep((hollow - 0.0004) / 0.004))
        self.mesh.add_grid(grid, normals, colors)
        for side in (1.0, -1.0):
            self.use_bones("head")
            self.build_ear(side)
            self.build_ear_ring(side)
            self.build_eyeball(side)
        self.build_dentures()
        self.use_bones("head", "jaw")

    def wart_field(self, directions):
        generator = self.generator
        field = numpy.zeros(directions.shape[:2])
        for center in normalized(generator.normal(0.0, 1.0, (self.wart_count, 3)) + (0.0, 0.0, 0.55)):
            width = generator.uniform(0.020, 0.048)
            closeness = numpy.clip(directions @ center, -1.0, 1.0)
            field = numpy.maximum(field, numpy.exp(-(numpy.arccos(closeness) / width) ** 2)
                                  * generator.uniform(0.5, 1.0))
        return field

    def eye_center(self, side):
        return mirrored(self.eye_place, side)

    def build_eyeball(self, side):
        sculptor = self.sculptor
        center, radius = self.eye_center(side), self.eyeball_radius
        gaze = normalized((side * 0.06, -0.05, 1.0))
        sculptor.ellipsoid(center, gaze, radius, radius, radius, self.sclera, up_hint=(0.0, 1.0, 0.0), mottle=0.12)
        sculptor.ellipsoid(center + gaze * (radius + 0.0014), gaze, 0.0010, 0.0032, 0.0040, (0.02, 0.01, 0.01),
                           up_hint=(0.0, 1.0, 0.0), rings=8, segments=12, mottle=0.0)

    def build_eyes(self):
        for side in (1.0, -1.0):
            gaze = normalized((side * 0.06, -0.05, 1.0))
            center = self.eye_center(side) + gaze * (self.eyeball_radius - 0.0010)
            self.sculptor.ellipsoid(center, gaze, 0.0026, 0.0082, 0.0082, self.eye_color, up_hint=(0.0, 1.0, 0.0),
                                    rings=12, segments=18, mottle=0.0)

    def build_ear_ring(self, side):
        center = mirrored((0.150, 1.205, 0.170), side)
        around = numpy.linspace(0.0, 2.0 * math.pi, 41)
        ring = center + 0.024 * numpy.stack((numpy.sin(around) * 0.35 * side, numpy.cos(around), numpy.sin(around)),
                                            axis=-1)
        thickness = numpy.full(len(ring), 0.0040)
        self.sculptor.sweep(ring, thickness, thickness, self.iron, up_hint=(1.0, 0.0, 0.0), segments=12, mottle=0.12)

    def build_dentures(self):
        sculptor = self.sculptor
        generator = self.generator
        for bone, turn, height, angles in (("head", -1.0, 1.118, numpy.linspace(-0.95, 0.95, 8)),
                                           ("jaw", 1.0, 1.096, numpy.linspace(-0.85, 0.85, 7))):
            self.use_bones(bone)
            for angle in angles:
                base = (0.056 * math.sin(angle), height, 0.350 + 0.047 * math.cos(angle))
                sculptor.spike(base, (generator.normal(0.0, 0.12), turn, 0.10), generator.uniform(0.013, 0.021),
                               generator.uniform(0.0055, 0.0080), self.teeth)
        self.use_bones("jaw")
        for side in (1.0, -1.0):
            base = mirrored((0.050, 1.090, 0.394), side)
            sculptor.spike(base, mirrored((0.22, 1.0, 0.22), side), 0.066, 0.0115, self.teeth,
                           curl=(side * 0.06, 0.0, 0.10), rings=20, segments=18)
            sculptor.ellipsoid(base, (0.0, 1.0, 0.0), 0.008, 0.0145, 0.0145, self.gum, rings=10, segments=16)

    def build_necklace(self, body):
        torso = body[(numpy.abs(body[:, 0]) < 0.32) & (body[:, 1] < 1.12)]
        points = []
        for angle in numpy.linspace(-1.25, 1.25, 21):
            sag = 0.93 - 0.115 * math.cos(angle * 1.25)
            origin = numpy.array((0.0, sag, -0.02))
            direction = numpy.array((math.sin(angle), 0.0, math.cos(angle)))
            points.append(surface_hit(torso, origin, direction, 0.985) + direction * 0.010)
        cord = catmull_rom(points, 120)
        thickness = numpy.full(len(cord), 0.0045)
        self.sculptor.sweep(cord, thickness, thickness, self.hide, up_hint=(0.0, 1.0, 0.1), segments=8, mottle=0.15)
        for number, place in enumerate(range(6, 118, 9)):
            point = cord[place]
            outward = normalized(point * (1.0, 0.0, 1.0) + (0.0, 0.0, 0.05))
            if number == 6:
                self.build_skull(point + outward * 0.022 - (0.0, 0.030, 0.0), outward)
            elif number % 2:
                self.sculptor.spike(point + outward * 0.006, outward * 0.15 - (0.0, 1.0, 0.0), 0.062, 0.0100,
                                    self.bone, curl=tuple(outward * 0.10), rings=14, segments=14)
            else:
                self.sculptor.ellipsoid(point + outward * 0.004, (0.0, 1.0, 0.0), 0.012, 0.012, 0.012, self.iron,
                                        rings=10, segments=12, mottle=0.15)

    def build_skull(self, center, outward):
        sculptor = self.sculptor
        across = normalized(numpy.cross((0.0, 1.0, 0.0), outward))
        sculptor.ellipsoid(center, outward, 0.030, 0.025, 0.027, self.bone, up_hint=(0.0, 1.0, 0.0), rings=18,
                           segments=22, mottle=0.10)
        sculptor.ellipsoid(center + outward * 0.012 - (0.0, 0.022, 0.0), outward, 0.017, 0.015, 0.013, self.bone,
                           up_hint=(0.0, 1.0, 0.0), rings=14, segments=18, mottle=0.10)
        for sign in (1.0, -1.0):
            sculptor.ellipsoid(center + outward * 0.0245 + across * sign * 0.0100 - (0.0, 0.002, 0.0), outward, 0.005,
                               0.0070, 0.0065, self.dark_crease, rings=8, segments=12, mottle=0.0)
        sculptor.ellipsoid(center + outward * 0.028 - (0.0, 0.013, 0.0), outward, 0.003, 0.0028, 0.0045,
                           self.dark_crease, rings=6, segments=10, mottle=0.0)

    def build_loincloth(self, body):
        torso = body[(numpy.abs(body[:, 0]) < 0.30) & (body[:, 1] > 0.40) & (body[:, 1] < 0.75)]
        points = []
        for angle in numpy.linspace(0.0, 2.0 * math.pi, 41)[:-1]:
            direction = numpy.array((math.sin(angle), 0.0, math.cos(angle)))
            origin = (0.0, 0.565 + 0.02 * math.cos(angle), -0.195)
            points.append(surface_hit(torso, origin, direction, 0.975) + direction * 0.008)
        points.append(points[0])
        belt = catmull_rom(points, 321)
        turns = numpy.linspace(0.0, 2.0 * math.pi * 44.0, len(belt))
        outward = normalized((belt - (0.0, 0.0, -0.195)) * (1.0, 0.0, 1.0))
        for phase in (0.0, math.pi):
            twist = (0.0075 * numpy.cos(turns + phase)[:, None] * numpy.array((0.0, 1.0, 0.0))
                     + 0.0075 * numpy.sin(turns + phase)[:, None] * outward)
            thickness = numpy.full(len(belt), 0.0088)
            self.sculptor.sweep(belt + twist, thickness, thickness, self.rope, up_hint=(0.0, 1.0, 0.0), segments=8,
                                mottle=0.20)
        front = belt[numpy.abs(belt[:, 0]) + 10.0 * (belt[:, 2] < -0.195) < 0.12]
        back = belt[numpy.abs(belt[:, 0]) + 10.0 * (belt[:, 2] > -0.195) < 0.15]
        self.build_flap(float(front[:, 2].max()) + 0.004, 0.565, 0.115, 0.335, 1.0)
        self.build_flap(float(back[:, 2].min()) - 0.004, 0.545, 0.150, 0.325, -1.0)

    def build_flap(self, depth, top, half_width, length, facing):
        along = numpy.linspace(0.0, 1.0, 60)[:, None]
        spread = numpy.linspace(-1.0, 1.0, 71)[None, :]
        tatter = 0.055 * numpy.abs(numpy.sin(spread * 11.0 + 1.3 * numpy.sin(spread * 5.0))) ** 0.7
        height = top - (length - tatter) * along
        folds = numpy.sin(spread * 9.0 + 1.2 * numpy.sin(along * 4.0)) * (0.004 + 0.011 * along)
        across = spread * half_width * (1.0 + 0.10 * along)
        surface = depth + facing * (folds + 0.012 - 0.020 * spread ** 2)
        grid = numpy.stack((across, height, surface), axis=-1)
        toward = numpy.array((0.0, 0.0, facing))
        normals = unit_or_fallback(surface_normals(grid, grid - toward, False), toward)
        spots = smoothstep((numpy.sin(across * 75.0 + 1.0) * numpy.sin(height * 68.0) - 0.35) / 0.25)
        border = smoothstep((numpy.abs(spread) - 0.88) / 0.05)
        stitched = numpy.exp(-((numpy.abs(spread) - 0.80) / 0.02) ** 2) * (numpy.sin(height * 380.0) > 0.0)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.hide), grid.shape), numpy.asarray(self.hide) * 0.45,
                       0.8 * spots)
        colors = mixed(mixed(colors, self.hide_trim, border * numpy.ones_like(along)), self.bone, 0.7 * stitched)
        colors = colors * (mottling(grid * 3.0, 0.18) * (0.88 + 0.12 * numpy.sign(folds)))[..., None]
        for sign in (1.0, -1.0):
            self.mesh.add_grid(grid + sign * normals * 0.0025, sign * normals, colors * (1.0 if sign > 0.0 else 0.6))

    def build_bindings(self, side):
        for bone, path, first, last, turns, radii in (
                ("forearm", self.forearm_points, 0.56, 0.86, 9.0, (0.092, 0.072)),
                ("shin", self.shin_points, 0.66, 0.90, 7.0, (0.083, 0.075))):
            self.use_bones(side_name(bone, side))
            along = numpy.linspace(first, last, 260)
            curve = catmull_rom(mirrored_all(path, side), 101)
            centers = numpy.stack([numpy.interp(along, numpy.linspace(0.0, 1.0, 101), curve[:, axis])
                                   for axis in range(3)], axis=-1)
            tangents = normalized(numpy.gradient(centers, axis=0))
            across = normalized(numpy.cross(tangents, (1.0, 0.0, 0.0)))
            upward = numpy.cross(across, tangents)
            angle = numpy.linspace(0.0, 2.0 * math.pi * turns, len(along))[:, None]
            reach = numpy.linspace(*radii, len(along))[:, None]
            wrap = centers + reach * (numpy.cos(angle) * across + numpy.sin(angle) * upward)
            self.sculptor.sweep(wrap, numpy.full(len(wrap), 0.0100), numpy.full(len(wrap), 0.0062), self.hide_trim,
                                up_hint=tuple(tangents[130]), segments=10, cap_start=True, cap_end=True, mottle=0.22)

    def add_strand(self, points, radius_scale=1.0, root_follows=False):
        generator = self.generator
        count = max(6, int(len(points) * 1.25))
        progress = numpy.linspace(0.0, 1.0, count)
        radii = (self.hair_root_radius + (self.hair_tip_radius - self.hair_root_radius) * progress ** 1.5) * radius_scale
        color = (numpy.asarray(self.hair_colors[generator.integers(len(self.hair_colors))])
                 * generator.uniform(0.75, 1.10))
        shades = (color * (0.65 + 0.35 * smoothstep(progress / 0.4))[:, None])[:, None, :]
        along = numpy.repeat(progress, self.hair_segments + 1)
        if root_follows:
            self.mesh.next_weights = 1.0 - self.head_hair_stiffness * along
        self.sculptor.sweep(catmull_rom(points, count), radii, radii, shades, segments=self.hair_segments, mottle=0.0)
        self.hair_along.append(along)
        self.hair_phases.append(numpy.full(len(along), generator.uniform(0.0, 2.0 * math.pi)))


class Howler(SwiftFigure, Werewolf):

    def __init__(self, height):
        super().__init__(height, HowlerModel())
        self.accelerate()


class BridgeTroll(SwiftFigure, Troll):

    def __init__(self, height):
        self.wind = None
        super().__init__(height, BridgeTrollModel())
        self.accelerate()
        along = self.model.hair_along
        offset = self.model.hair_phases - 2.0 * math.pi * self.hair_waves_along * along
        amount = self.hair_sway * along ** 1.5
        self.wind = Sway(self.hair_skin, ((0, amount, offset), (2, 0.6 * amount, offset + math.pi / 2.0)))

    def pose(self):
        if self.wind is None:
            super().pose()
            return
        angles, self.advance = self.choreography.pose_at(self.act_seconds) if self.acting else ({}, 0.0)
        if self.talking:
            angles["jaw"] = (self.model.jaw.max_degrees * self.speech.openness(self.seconds), 0.0, 0.0)
        matrices = self.model.skeleton.matrices(angles, (0.0, 0.0, self.advance))
        breeze = self.seconds * self.breeze_per_second * 2.0 * math.pi
        self.body_skin.deform(matrices)
        self.eye_skin.deform(matrices)
        self.hair_skin.deform_arranged(matrices, self.wind.swing((breeze, breeze)))
        self.ground = self.body_skin.lowest() if self.acting else self.model.bottom
