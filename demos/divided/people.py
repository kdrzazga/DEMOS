import math

import numpy

from lib.animals.dragon import catmull_rom, mottling, normalized, surface_normals, unit_or_fallback
from lib.animals.shark import hermite_profile
from lib.fantasy.anatomy import smoothstep
from lib.fantasy.gpu_mesh import Sway, SwiftFigure
from lib.fantasy.human_head import CountHead, ElderHead, YoungCountHead, bell, mixed
from lib.fantasy.human_limbs import ClothCreases, HumanLimbs
from lib.fantasy.rig import mirrored, side_name
from lib.fantasy.sorcerer import RobeFolds, Sorcerer, SorcererModel
from lib.fantasy.vampire import Vampire, VampireModel


class LayeredFolds(RobeFolds):

    def __init__(self, fold_count, top_depth, bottom_depth, tatter_height, tatter_start, tatter_teeth, ring_count,
                 segment_count):
        super().__init__(fold_count, top_depth, bottom_depth, tatter_height, tatter_start, tatter_teeth, ring_count,
                         segment_count)
        self.minor_share = 0.22
        self.weave_strength = 0.06
        self.surface = None

    def displace(self, grid, centers, widths, heights, around):
        grid, shade = super().displace(grid, centers, widths, heights, around)
        along = numpy.linspace(0.0, 1.0, grid.shape[0])[:, None]
        around = around[None, :]
        depth = self.top_depth + (self.bottom_depth - self.top_depth) * along
        minor = numpy.sin(around * round(self.fold_count * 2.4) + 5.0 * along + 1.5 * numpy.sin(around * 2.0))
        sag = numpy.sin(along * 34.0 + 2.5 * numpy.sin(around * 2.0) + around)
        outward = unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))
        grid = grid + outward * (self.minor_share * depth * minor + 0.0016 * sag)[..., None]
        weave = numpy.sin(along * 900.0) * numpy.sin(around * 60.0)
        self.surface = grid
        return grid, shade * (1.0 - 0.10 * (0.5 - 0.5 * minor)) * (1.0 + self.weave_strength * weave)


class TwistedBark:

    def __init__(self):
        self.relief = 0.0030

    def displace(self, grid, centers, widths, heights, around):
        along = numpy.linspace(0.0, 1.0, len(centers))[:, None]
        around = around[None, :]
        twist = numpy.sin(3.0 * around + 38.0 * along)
        grain = numpy.sin(9.0 * around + 21.0 * along + 2.0 * numpy.sin(along * 60.0))
        height = 0.7 * twist + 0.3 * grain
        outward = unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))
        return grid + outward * (self.relief * height)[..., None], 1.0 - 0.35 * (0.5 - 0.5 * height)


def ring_points(center, across, upward, radius, count):
    around = numpy.linspace(0.0, 2.0 * math.pi, count)[:, None]
    return (numpy.asarray(center) + radius * numpy.sin(around) * numpy.asarray(across)
            + radius * numpy.cos(around) * numpy.asarray(upward))


class WizardModel(HumanLimbs, SorcererModel):

    def build_skeleton(self):
        self.configure_limbs()
        self.configure_wizard()
        return super().build_skeleton()

    def configure_wizard(self):
        self.head = ElderHead((0.0, 1.605, 0.02), 0.95)
        self.jaw = self.head.make_jaw(13.0)
        self.lace = (0.26, 0.20, 0.17)
        self.nail_overhang = 0.005
        self.finger_radii = (0.0092, 0.0060)
        self.knuckle_swell = 0.0018
        self.gold = (0.66, 0.52, 0.30)
        self.gem = (0.72, 0.34, 0.95)
        self.leather = (0.24, 0.15, 0.11)
        self.potion_colors = ((0.35, 0.80, 0.55), (0.85, 0.35, 0.40))
        self.robe_folds = LayeredFolds(16, 0.006, 0.030, 0.11, 0.92, 26, 170, 208)
        self.mantle_folds = LayeredFolds(12, 0.008, 0.020, 0.09, 0.70, 18, 64, 144)
        self.sleeve_folds = LayeredFolds(6, 0.004, 0.012, 0.05, 0.80, 10, 52, 80)
        self.arm_creases = ClothCreases((0.15, 0.95), 0.0035)
        self.band_rows = ((0.795, 0.875), (0.690, 0.712))
        self.band_lift = 0.0028
        self.band_motif_columns = 16
        self.hood_rows = 72
        self.hood_columns = 112
        self.hood_fold_count = 15.0
        self.hood_fold_depth = 0.0035
        self.beard_count = 250
        self.sideburn_count = 50
        self.mustache_count = 46
        self.hair_count = 130
        self.beard_radius = 0.0036
        self.mustache_radius = 0.0027
        self.lock_radius = 0.0038

    def build_face(self):
        head = self.head
        head.build(self.sculptor, self.skin, self.lip, self.dark_crease)
        head.build_eyeballs(self.mesh)
        head.build_brows(self.sculptor, self.generator, self.hair_colors)

    def build_eyes(self):
        self.head.build_irises(self.mesh, self.eye_color)

    def build_trim(self):
        robe = self.robe_folds.surface
        super().build_trim()
        self.use_bones("pelvis", "chest")
        for first, last in self.band_rows:
            self.embroider(robe, first, last)
        for height in numpy.linspace(1.36, 0.62, 9):
            along = (self.robe_points[0][1] - height) / (self.robe_points[0][1] - self.robe_points[-1][1])
            depth = self.robe_surface_depth(along, 0.0) + 0.016
            self.sculptor.tube([(across, height - 14.0 * across ** 2, depth) for across in
                                numpy.linspace(-0.040, 0.040, 7)],
                               ((0.0, 0.0030, 0.0022), (0.5, 0.0042, 0.0030), (1.0, 0.0030, 0.0022)), self.metal,
                               rings=26, segments=12, up_hint=(0.0, 0.0, 1.0), mottle=0.03)
            self.sculptor.ellipsoid((0.0, height, depth + 0.003), (0.0, 0.0, 1.0), 0.005, 0.008, 0.008, self.gold,
                                    rings=12, segments=20, mottle=0.03)

    def embroider(self, robe, first, last):
        rows = slice(int(first * len(robe)), int(last * len(robe)) + 1)
        grid = robe[rows]
        inside = grid * (0.0, 1.0, 0.0)
        normals = unit_or_fallback(surface_normals(grid, inside, True), numpy.array((0.0, 0.0, 1.0)))
        count = len(grid)
        upward = numpy.abs(numpy.linspace(-1.0, 1.0, count))[:, None]
        column = numpy.arange(grid.shape[1])[None, :]
        half = self.band_motif_columns / 2.0
        sideways = numpy.abs((column % self.band_motif_columns) - half) / half
        diamond = numpy.abs(upward + sideways - 0.72) < 0.14
        heart = upward + sideways < 0.30
        border = upward > 0.86
        stitched = (diamond | heart | border).astype(numpy.float64)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.trim) * 0.55, grid.shape), self.trim_stitch, stitched)
        shade = numpy.broadcast_to(mottling(grid * 4.0, 0.12), grid.shape[:2])
        self.mesh.add_grid(grid + normals * self.band_lift, normals, colors * shade[..., None])

    def build_cloth(self):
        super().build_cloth()
        self.build_belt_gear()
        self.build_brooch()

    def belt_point(self, angle, lift=0.0, drop=0.0):
        return numpy.array(((0.200 + lift) * math.sin(angle), self.waist_height - drop,
                            (0.160 + lift) * math.cos(angle)))

    def build_belt_gear(self):
        sculptor = self.sculptor
        self.use_bones("pelvis", "chest")
        angles = numpy.linspace(0.0, 2.0 * math.pi, 361)
        for phase in (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0):
            twist = angles * 34.0 + phase
            centers = numpy.stack(((0.203 + 0.0045 * numpy.sin(twist)) * numpy.sin(angles),
                                   self.waist_height + 0.0045 * numpy.cos(twist),
                                   (0.163 + 0.0045 * numpy.sin(twist)) * numpy.cos(angles)), axis=-1)
            thickness = numpy.full(len(centers), 0.0044)
            sculptor.sweep(centers, thickness, thickness, self.trim, up_hint=(0.0, 1.0, 0.0), segments=8, mottle=0.08)
        front = (0.0, self.waist_height, 0.176)
        for radius, thickness in ((0.030, 0.0042), (0.019, 0.0024)):
            ring = ring_points(front, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), radius, 49)
            sculptor.sweep(ring, numpy.full(49, thickness), numpy.full(49, thickness), self.gold,
                           up_hint=(0.0, 0.0, 1.0), segments=12, mottle=0.03)
        sculptor.ellipsoid(front, (0.0, 0.0, 1.0), 0.009, 0.013, 0.013, self.gem, rings=16, segments=24, mottle=0.0)
        self.build_pouch(1.05)
        for place, color in zip((-0.95, -1.20), self.potion_colors):
            self.build_vial(place, color)
        for side, length in ((1.0, 0.34), (-1.0, 0.27)):
            self.build_sash_end(side, length)

    def build_pouch(self, angle):
        sculptor = self.sculptor
        outward = normalized((math.sin(angle), 0.0, math.cos(angle)))
        center = self.belt_point(angle, 0.022, 0.062)
        sculptor.ellipsoid(center, (0.0, 1.0, 0.0), 0.050, 0.042, 0.026, self.leather, up_hint=tuple(outward),
                           rings=28, segments=36, mottle=0.14)
        sculptor.ellipsoid(center + outward * 0.006 + (0.0, 0.020, 0.0), (0.0, 1.0, 0.0), 0.032, 0.044, 0.026,
                           numpy.asarray(self.leather) * 0.75, up_hint=tuple(outward), rings=22, segments=36,
                           mottle=0.14)
        sculptor.ellipsoid(center + outward * 0.032 + (0.0, 0.006, 0.0), outward, 0.005, 0.007, 0.007, self.gold,
                           rings=10, segments=16, mottle=0.02)

    def build_vial(self, angle, color):
        top = self.belt_point(angle, 0.020, 0.012)
        profile = ((0.0, 0.007, 0.007), (0.18, 0.007, 0.007), (0.36, 0.015, 0.015), (0.85, 0.016, 0.016),
                   (1.0, 0.009, 0.009))
        down = numpy.array((0.0, -1.0, 0.0))
        self.sculptor.tube((top, top + down * 0.04, top + down * 0.08), profile, color, rings=32, segments=24,
                           mottle=0.05)
        self.sculptor.tube((top - down * 0.012, top, top + down * 0.006), ((0.0, 0.0075, 0.0075), (1.0, 0.0065, 0.0065)),
                           self.wood, rings=8, segments=16, mottle=0.12)
        strap = ring_points(top + down * 0.012, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.0085, 25)
        self.sculptor.sweep(strap, numpy.full(25, 0.0022), numpy.full(25, 0.0022), self.leather,
                            up_hint=(0.0, 1.0, 0.0), segments=8, mottle=0.05)

    def build_sash_end(self, side, length):
        along = numpy.linspace(0.0, 1.0, 40)
        height = self.waist_height - 0.02 - length * along
        fraction = (self.robe_points[0][1] - height) / (self.robe_points[0][1] - self.robe_points[-1][1])
        depth = numpy.array([self.robe_surface_depth(place, 0.06) for place in fraction]) + 0.034
        centers = numpy.stack((side * (0.028 + 0.040 * along + 0.004 * numpy.sin(along * 9.0)), height, depth), axis=-1)
        self.sculptor.sweep(centers, 0.013 + 0.007 * along, numpy.full(40, 0.0028), self.trim,
                            up_hint=(0.0, 0.0, 1.0), segments=16, cap_start=True, cap_end=True, mottle=0.07)
        for offset in numpy.linspace(-0.017, 0.017, 9):
            start = centers[-1] + (offset, -0.002, 0.0)
            self.sculptor.tube((start, start + (offset * 0.10, -0.020, 0.002), start + (offset * 0.25, -0.042, 0.0)),
                               ((0.0, 0.0018, 0.0018), (1.0, 0.0010, 0.0010)), self.trim_stitch, rings=8, segments=6,
                               mottle=0.03)

    def build_brooch(self):
        sculptor = self.sculptor
        self.use_bones("chest")
        center = numpy.array((0.0, 1.43, 0.196))
        across, upward = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
        for radius, thickness in ((0.038, 0.0042), (0.026, 0.0026)):
            ring = ring_points(center, across, upward, radius, 49)
            sculptor.sweep(ring, numpy.full(49, thickness), numpy.full(49, thickness), self.metal,
                           up_hint=(0.0, 0.0, 1.0), segments=12, mottle=0.03)
        for corner in ring_points(center, across, upward, 0.032, 9)[:-1]:
            sculptor.ellipsoid(corner, (0.0, 0.0, 1.0), 0.005, 0.0045, 0.0045, self.gem, rings=10, segments=14,
                               mottle=0.0)
        sculptor.ellipsoid(center, (0.0, 0.0, 1.0), 0.012, 0.018, 0.022, self.gem, up_hint=upward, rings=20,
                           segments=28, mottle=0.0)
        for side in (1.0, -1.0):
            path = catmull_rom((center + (side * 0.036, 0.008, 0.0), (side * 0.075, 1.425, 0.196),
                                (side * 0.120, 1.455, 0.176), (side * 0.160, 1.500, 0.130)), 20)
            for number, (link, following) in enumerate(zip(path[:-1], path[1:])):
                sculptor.ellipsoid((link + following) / 2.0, following - link, 0.0055, 0.0040, 0.0022, self.metal,
                                   up_hint=(0.0, 0.0, 1.0) if number % 2 else (0.0, 1.0, 0.2), rings=8, segments=10,
                                   mottle=0.02)

    def build_sleeve(self, side):
        sculptor = self.sculptor
        shoulder, elbow, wrist = (numpy.asarray(point) for point in
                                  (self.shoulders[side], self.elbows[side], self.wrists[side]))
        self.use_bones(side_name("upper_arm", side))
        along = numpy.linspace(0.0, 1.0, 44)
        sculptor.sweep(catmull_rom((shoulder, (shoulder + elbow) / 2.0, elbow), len(along)), 0.072 + 0.006 * along,
                       0.072 + 0.006 * along, self.robe, segments=52, cap_start=True, cap_end=True, mottle=0.04,
                       scales=self.arm_creases)
        sculptor.ellipsoid(elbow, elbow - shoulder, 0.07, 0.08, 0.08, self.robe, rings=26, segments=44, mottle=0.04)
        self.use_bones(side_name("forearm", side))
        cuff = wrist + normalized(wrist - elbow) * 0.015
        path = (elbow, (elbow + cuff) / 2.0, cuff)
        sculptor.tube(path, ((0.0, 0.078, 0.078), (0.6, 0.09, 0.09), (1.0, 0.115, 0.11)), self.robe, cap_start=False,
                      cap_end=False, mottle=0.04, scales=self.sleeve_folds)
        self.embroider_cuff(self.sleeve_folds.surface, elbow, cuff)
        sculptor.tube(path, ((0.0, 0.030, 0.030), (1.0, 0.031, 0.031)), self.mantle, rings=30, segments=32,
                      mottle=0.05)

    def embroider_cuff(self, surface, elbow, cuff):
        grid = surface[int(0.68 * len(surface)):int(0.80 * len(surface)) + 1]
        axis = normalized(cuff - elbow)
        inside = elbow + ((grid - elbow) @ axis)[..., None] * axis
        normals = unit_or_fallback(surface_normals(grid, inside, True), axis)
        row = numpy.arange(len(grid))[:, None]
        column = numpy.arange(grid.shape[1])[None, :]
        stitched = ((row + column) % 5 < 2) | (row == 0) | (row == len(grid) - 1)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.trim), grid.shape), self.trim_stitch,
                       stitched.astype(numpy.float64))
        self.mesh.add_grid(grid + normals * self.band_lift, normals, colors)

    def build_hood(self):
        polar = numpy.linspace(0.0, self.hood_bottom, self.hood_rows)
        azimuth = numpy.linspace(self.hood_opening, 2.0 * math.pi - self.hood_opening, self.hood_columns)
        polar, azimuth = numpy.meshgrid(polar, azimuth, indexing="ij")
        direction = numpy.stack((numpy.sin(polar) * numpy.sin(azimuth), numpy.cos(polar),
                                 numpy.sin(polar) * numpy.cos(azimuth)), axis=-1)
        peak = numpy.clip(direction @ normalized(self.hood_peak), 0.0, None) ** 3
        gathered = smoothstep((polar - 0.7) / 1.3)
        wave = numpy.sin(azimuth * self.hood_fold_count + 2.0 * numpy.sin(polar * 2.3))
        folds = self.hood_fold_depth * gathered * wave
        center = numpy.asarray(self.hood_center)
        grid = (center + direction * numpy.asarray(self.hood_radii) * (1.0 + self.hood_peak_lift * peak)[..., None]
                + direction * folds[..., None])
        normals = unit_or_fallback(surface_normals(grid, center, False), direction)
        shade = (1.0 - 0.22 * gathered * (0.5 - 0.5 * wave)) * mottling(grid * 3.0, 0.06)
        following = smoothstep((grid[..., 1] - self.hood_neck_height) / self.hood_neck_blend)
        for sign, color in ((1.0, self.hood), (-1.0, self.hood_lining)):
            self.mesh.next_weights = following
            self.mesh.add_grid(grid + sign * normals * self.hood_thickness, sign * normals,
                               numpy.asarray(color) * shade[..., None])
        for column in (0, -1):
            edge = grid[2:, column]
            thickness = numpy.full(len(edge), 0.0075)
            braid = 1.0 + 0.35 * numpy.sin(numpy.arange(len(edge)) * 1.9)
            segments = 12
            self.mesh.next_weights = numpy.repeat(following[2:, column], segments + 1)
            self.sculptor.sweep(edge, thickness, thickness, (numpy.asarray(self.trim) * braid[:, None])[:, None, :],
                                up_hint=(0.0, 0.0, 1.0), segments=segments, mottle=0.04)

    def build_staff(self):
        sculptor = self.sculptor
        centers = catmull_rom(self.staff_points, 260)
        along = numpy.linspace(0.0, 1.0, len(centers))
        gnarl = 1.0 + 0.16 * numpy.sin(along * 47.0) * numpy.sin(along * 13.0 + 1.0)
        radii = (0.018 + 0.006 * along) * gnarl
        sculptor.sweep(centers, radii, radii * 0.92, self.wood, segments=32, cap_start=True, mottle=0.14,
                       scales=TwistedBark())
        top = numpy.asarray(self.staff_points[-1])
        crystal = numpy.asarray(self.crystal_center)
        for prong in range(5):
            angle = prong * 2.0 * math.pi / 5.0 + math.pi / 4.0
            outward = numpy.array((math.sin(angle), 0.0, math.cos(angle)))
            path = (top - (0.0, 0.05, 0.0), top + outward * 0.05 + (0.0, 0.06, 0.0),
                    crystal + outward * 0.054 + (0.0, 0.02, 0.0), crystal + outward * 0.022 + (0.0, 0.11, 0.0))
            sculptor.tube(path, ((0.0, 0.013, 0.013), (0.4, 0.0085, 0.0085), (0.7, 0.0075, 0.0075),
                                 (1.0, 0.0012, 0.0012)), self.claw, rings=44, segments=16, cap_end=False, mottle=0.08)
        for knot in (0.30, 0.62, 0.72, 0.86):
            index = int(knot * (len(centers) - 1))
            sculptor.ellipsoid(centers[index], (0.0, 1.0, 0.0), 0.028, radii[index] * 1.35, radii[index] * 1.3,
                               self.wood, rings=22, segments=28, mottle=0.16)
        for collar in (0.90, 0.955):
            index = int(collar * (len(centers) - 1))
            ring = ring_points(centers[index], (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), radii[index] + 0.003, 37)
            sculptor.sweep(ring, numpy.full(37, 0.0045), numpy.full(37, 0.0045), self.metal, up_hint=(0.0, 1.0, 0.0),
                           segments=12, mottle=0.03)
        wrapped = numpy.linspace(0.40, 0.57, 220)
        turns = numpy.linspace(0.0, 2.0 * math.pi * 15.0, len(wrapped))
        axis = numpy.stack([numpy.interp(wrapped, along, centers[:, axis]) for axis in range(3)], axis=-1)
        reach = numpy.interp(wrapped, along, radii) + 0.0015
        helix = axis + reach[:, None] * numpy.stack((numpy.sin(turns), numpy.zeros_like(turns), numpy.cos(turns)),
                                                    axis=-1)
        sculptor.sweep(helix, numpy.full(len(helix), 0.0050), numpy.full(len(helix), 0.0034), self.leather,
                       up_hint=(0.0, 1.0, 0.0), segments=8, cap_start=True, cap_end=True, mottle=0.12)

    def build_crystal(self):
        super().build_crystal()
        base = numpy.asarray(self.crystal_center) - (0.0, 0.055, 0.0)
        for number in range(5):
            angle = 2.0 * math.pi * number / 5.0 + 0.2
            lean = numpy.array((math.sin(angle) * 0.55, 1.0, math.cos(angle) * 0.55))
            length = 0.045 + 0.012 * (number % 3)
            start = base + numpy.array((math.sin(angle), 0.0, math.cos(angle))) * 0.014
            self.sculptor.tube((start, start + lean * length * 0.5, start + lean * length),
                               ((0.0, 0.007, 0.007), (0.6, 0.009, 0.009), (1.0, 0.0, 0.0)), self.crystal_color,
                               rings=12, segments=6, cap_start=False, cap_end=False, mottle=0.0)

    def build_orb(self):
        self.sculptor.ellipsoid(self.orb_center(), (0.0, 1.0, 0.0), 0.024, 0.024, 0.024, self.orb_color, rings=32,
                                segments=40, mottle=0.0)

    def add_strand(self, points, root_radius, stiffness, tip_follows=None):
        generator = self.generator
        count = max(6, int(len(points) * 1.4))
        centers = catmull_rom(points, count)
        progress = numpy.linspace(0.0, 1.0, count)
        curl = 0.006 * progress * numpy.sin(progress * generator.uniform(9.0, 16.0) + generator.uniform(0.0, 6.0))
        centers[:, 0] += curl
        radii = root_radius * numpy.minimum(1.0, 0.55 + progress * 3.0) * (1.0 - 0.88 * progress ** 2)
        color = (numpy.asarray(self.hair_colors[generator.integers(len(self.hair_colors))])
                 * generator.uniform(0.82, 1.10))
        shades = color * (0.72 + 0.28 * smoothstep(progress / 0.35))[:, None]
        along = numpy.repeat(progress, self.hair_segments + 1)
        self.mesh.next_weights = 1.0 - stiffness * along
        self.mesh.next_blend_target = tip_follows
        self.sculptor.sweep(centers, radii, radii, shades[:, None, :], segments=self.hair_segments, mottle=0.0)
        self.hair_along.append(along)
        self.hair_phases.append(numpy.full(len(along), generator.uniform(0.0, 2.0 * math.pi)))

    def grow_from_skin(self, count, region, steps, gravity, radius, stiffness, tip_follows, spread):
        generator = self.generator
        for root, normal in self.head.skin_spots(generator, count, region):
            heading = normal * spread + (0.0, -1.0, 0.0)
            points = self.hair_grower.grown(root - normal * 0.002, heading, int(generator.integers(*steps)), gravity)
            self.add_strand(points, radius, stiffness, tip_follows)

    def build_hair(self):
        self.use_bones("jaw")
        self.grow_from_skin(self.beard_count, lambda across, height, azimuth: (height < 0.040) & (height > -0.008)
                            & (numpy.abs(azimuth) < 1.35), (9, 18), 0.25, self.beard_radius, self.beard_stiffness,
                            "chest", 0.65)
        self.use_bones("head")
        self.grow_from_skin(self.sideburn_count, lambda across, height, azimuth: (height < 0.100) & (height > 0.035)
                            & (numpy.abs(azimuth) > 1.05) & (numpy.abs(azimuth) < 1.55), (7, 14), 0.30,
                            self.beard_radius, self.beard_stiffness, "chest", 0.45)
        self.grow_from_skin(self.mustache_count, lambda across, height, azimuth: (height < 0.0670) & (height > 0.0585)
                            & (numpy.abs(across) > 0.004) & (numpy.abs(across) < 0.028) & (numpy.abs(azimuth) < 1.0),
                            (3, 6), 0.30, self.mustache_radius, 0.0, None, 1.3)
        self.grow_from_skin(self.hair_count, lambda across, height, azimuth: (height < 0.200) & (height > 0.110)
                            & (numpy.abs(azimuth) > 1.05) & (numpy.abs(azimuth) < 1.90), (12, 21), 0.25,
                            self.lock_radius, self.hair_stiffness, "chest", 0.55)


class CountModel(HumanLimbs, VampireModel):

    def choose_colors(self):
        super().choose_colors()
        self.vest = (0.30, 0.03, 0.06)
        self.vest_pattern = (0.52, 0.20, 0.14)
        self.lace = (0.16, 0.14, 0.18)
        self.cape_trim = (0.52, 0.40, 0.18)

    def make_head(self):
        return CountHead((0.0, 1.625, 0.015), 1.06)

    def build_skeleton(self):
        self.configure_limbs()
        self.configure_count()
        return super().build_skeleton()

    def configure_count(self):
        self.head = self.make_head()
        self.jaw = self.head.make_jaw(12.0)
        self.nail_overhang = 0.011
        self.knuckle_flush = (0.52, 0.50, 0.66)
        self.fang_length = 0.017
        self.combed_strands = 340
        self.ear_base = tuple(self.head.world((0.072, 0.118, -0.008)))
        self.ear_tip = (0.166, 1.915, -0.055)
        self.ear_width = 0.034
        self.ear_cup = 0.015
        self.ear_rows = 48
        self.ear_columns = 37
        self.collar_rows = 40
        self.collar_columns = 145
        self.cape_rows = 116
        self.cape_columns = 92
        self.cape_ripple = 0.0035
        self.trim_segments = 10
        self.arm_creases = ClothCreases((0.02, 0.50), 0.0032)
        self.torso_rows = 150
        self.torso_columns = 201
        self.torso_center = 0.0
        self.torso_profile = ((0.90, 0.170, 0.120), (1.00, 0.163, 0.116), (1.11, 0.152, 0.110), (1.20, 0.158, 0.113),
                              (1.32, 0.177, 0.122), (1.40, 0.190, 0.126), (1.49, 0.193, 0.115), (1.52, 0.165, 0.100),
                              (1.545, 0.108, 0.080), (1.565, 0.068, 0.062))
        self.jacket_opening = ((0.90, 0.080), (1.00, 0.058), (1.12, 0.022), (1.18, 0.008), (1.25, 0.016),
                               (1.35, 0.038), (1.45, 0.056), (1.53, 0.062), (1.57, 0.060))
        self.shirt_opening = ((0.90, -0.02), (1.30, -0.01), (1.33, 0.002), (1.45, 0.034), (1.57, 0.050))
        self.lapel_reach = ((1.20, 0.006), (1.30, 0.028), (1.40, 0.046), (1.462, 0.066), (1.470, 0.040),
                            (1.535, 0.032))
        self.vest_bottom = 1.075
        self.jacket_lift = 0.010
        self.vest_lift = 0.004

    def build_body(self):
        head = self.head
        sculptor = self.sculptor
        self.use_bones("head")
        head.build(sculptor, self.skin, self.lip, self.dark_crease)
        head.build_eyeballs(self.mesh)
        head.build_fangs(sculptor, self.fang_length, self.fang)
        head.build_brows(sculptor, self.generator, (self.brow, self.hair))
        head.build_hair_cap(sculptor, self.hair)
        hair, shine = numpy.asarray(self.hair), numpy.asarray(self.hair_shine)
        head.build_combed_hair(sculptor, self.generator, (hair, hair * 0.75, hair + (shine - hair) * 0.45,
                                                          hair + (shine - hair) * 0.2), self.combed_strands)
        self.use_bones("head")
        for side in (1.0, -1.0):
            self.build_ear(side)
        self.build_suit()
        for side in (1.0, -1.0):
            self.build_arm(side)
            self.use_bones(side_name("hand", side))
            self.build_hand(side)
        for side in (1.0, -1.0):
            self.build_leg(side)

    def build_eyes(self):
        self.head.build_irises(self.mesh, self.iris)

    def build_ear(self, side):
        super().build_ear(side)
        base = mirrored(self.ear_base, side)
        reach = mirrored(self.ear_tip, side) - base
        facing = normalized(mirrored(self.ear_facing, side))
        across = normalized(numpy.cross(facing, reach))

        def edge(along, spread):
            width = self.ear_width * (1.0 - along) ** 0.8 * (1.0 + 0.6 * along * (1.0 - along))
            cup = (self.ear_cup * (1.0 - spread ** 2)
                   * numpy.sin(math.pi * numpy.clip(along * 1.15, 0.0, 1.0)) ** 0.6)
            return base + along[:, None] * reach + (width * spread)[:, None] * across - cup[:, None] * facing

        climb = numpy.linspace(0.0, 0.97, 44)
        for spread in (-1.0, 1.0):
            rim = edge(climb, numpy.full(len(climb), spread))
            thickness = 0.0040 * (1.0 - 0.75 * climb)
            self.sculptor.sweep(rim, thickness, thickness, self.skin, up_hint=tuple(facing), segments=12,
                                cap_start=True, cap_end=True, mottle=0.03)
        fold = numpy.linspace(0.06, 0.66, 30)
        ridge = edge(fold, 0.42 * side * numpy.sin(math.pi * (0.25 + 0.6 * fold))) + facing * 0.002
        thickness = 0.0042 * numpy.sin(numpy.linspace(0.25, math.pi - 0.15, len(fold))) ** 0.7
        self.sculptor.sweep(ridge, thickness, thickness * 0.8, self.skin, up_hint=tuple(facing), segments=12,
                            cap_start=True, cap_end=True, mottle=0.03)
        self.sculptor.ellipsoid(base - reach * 0.03 + facing * 0.004, (0.0, 1.0, 0.0), 0.013, 0.009, 0.007, self.skin,
                                rings=16, segments=20, mottle=0.03)

    def double_sheet(self, grid, outer_color, inner_color, thickness, weights=None, blend_target=None,
                     fallback=(0.0, 0.0, -1.0)):
        if weights is not None:
            around = numpy.arctan2(grid[..., 0], self.cape_center_z - grid[..., 2])
            drop = numpy.linspace(0.0, 1.0, len(grid))[:, None]
            ripple = numpy.sin(around * 27.0 + 6.0 * drop + 2.0 * numpy.sin(around * 5.0)) * (0.15 + 0.85 * drop)
            outward = normalized(grid * (1.0, 0.0, 1.0) - (0.0, 0.0, self.cape_center_z))
            grid = grid + outward * (self.cape_ripple * ripple)[..., None]
            shade = (1.0 - 0.14 * (0.5 - 0.5 * ripple))[..., None]
            outer_color, inner_color = outer_color * shade, inner_color * shade
        super().double_sheet(grid, outer_color, inner_color, thickness, weights, blend_target, fallback)
        if weights is None:
            self.edge_trim(grid[-1])
        else:
            self.edge_trim(grid[:, -1], weights[:, -1], blend_target)

    def edge_trim(self, edge, weights=None, blend_target=None):
        thickness = numpy.full(len(edge), 0.0036)
        cord = 1.0 + 0.30 * numpy.sin(numpy.arange(len(edge)) * 2.1)
        if weights is not None:
            self.mesh.next_weights = numpy.repeat(weights, self.trim_segments + 1)
            self.mesh.next_blend_target = blend_target
        self.sculptor.sweep(edge, thickness, thickness, (numpy.asarray(self.cape_trim) * cord[:, None])[:, None, :],
                            segments=self.trim_segments, mottle=0.04)

    def torso_radii(self, heights):
        knots, widths, depths = (numpy.array(column) for column in zip(*self.torso_profile))
        return hermite_profile(knots, widths, heights), hermite_profile(knots, depths, heights)

    def torso_front(self, across, heights, lift):
        width, depth = self.torso_radii(numpy.asarray(heights, dtype=numpy.float64))
        fraction = numpy.clip(1.0 - (across / (width + lift)) ** 2, 0.0, None)
        return self.torso_center + (depth + lift) * numpy.sqrt(fraction) + self.chest_shape(numpy.abs(across), heights)

    @staticmethod
    def chest_shape(distance, heights):
        return 0.007 * bell(distance, heights, (0.080, 1.405), (0.055, 0.060))

    def build_suit(self):
        self.use_bones("pelvis", "chest")
        self.build_torso()
        for side in (1.0, -1.0):
            self.build_lapel(side)
        self.build_buttons()
        self.use_bones("pelvis")
        self.sculptor.ellipsoid((0.0, 0.955, 0.0), (0.0, 1.0, 0.0), 0.060, 0.167, 0.117, self.trousers,
                                up_hint=(0.0, 0.0, 1.0), rings=30, segments=56, mottle=0.04)
        self.use_bones("chest")
        self.build_neckwear()
        self.build_medallion()

    def build_torso(self):
        heights = numpy.linspace(self.torso_profile[-1][0], self.torso_profile[0][0], self.torso_rows)
        spread = numpy.linspace(-1.0, 1.0, self.torso_columns)
        angle = math.pi * (0.5 * spread + 0.5 * spread ** 3)[None, :]
        width, depth = (radii[:, None] for radii in self.torso_radii(heights))
        height = numpy.broadcast_to(heights[:, None], (len(heights), len(spread)))
        distance = numpy.abs(width * numpy.sin(angle))
        behind = numpy.cos(angle) < 0.0
        opening = numpy.interp(heights, *zip(*self.jacket_opening))[:, None]
        shirt_edge = numpy.interp(heights, *zip(*self.shirt_opening))[:, None]
        jacket = numpy.where(behind, 1.0, smoothstep((distance - opening) / 0.005))
        shirt = (1.0 - smoothstep((distance - shirt_edge) / 0.004)) * (1.0 - jacket)
        vest = (1.0 - shirt) * (1.0 - jacket) * smoothstep((height - self.vest_bottom) / 0.006)
        waist = numpy.exp(-((height - 1.14) / 0.08) ** 2)
        wrinkle = numpy.sin(height * 170.0 + 2.5 * numpy.sin(angle * 3.0)) * waist
        lift = (self.jacket_lift * jacket + self.vest_lift * vest + 0.0016 * wrinkle * jacket
                + numpy.where(behind, 0.006 * bell(distance, height, (0.085, 1.42), (0.05, 0.07))
                              - 0.005 * numpy.exp(-(distance / 0.014) ** 2) * smoothstep((height - 0.95) / 0.1), 0.0))
        grid = numpy.stack(((width + lift) * numpy.sin(angle), height,
                            self.torso_center + (depth + lift) * numpy.cos(angle)
                            + numpy.where(behind, 0.0, self.chest_shape(distance, height))), axis=-1)
        inside = grid * (0.0, 1.0, 0.0)
        normals = unit_or_fallback(surface_normals(grid, inside, True), numpy.array((0.0, 1.0, 0.0)))
        damask = smoothstep((numpy.sin(grid[..., 0] * 250.0) * numpy.sin(height * 250.0) + 0.35
                             * numpy.sin(height * 500.0) - 0.15) / 0.3)
        pleats = 1.0 - 0.10 * (0.5 - 0.5 * numpy.sin(grid[..., 0] * 700.0))
        colors = numpy.broadcast_to(numpy.asarray(self.trousers), grid.shape)
        colors = mixed(colors, mixed(numpy.broadcast_to(numpy.asarray(self.vest), grid.shape), self.vest_pattern,
                                     damask), vest)
        colors = mixed(colors, numpy.asarray(self.shirt), shirt) * (1.0 - shirt * (1.0 - pleats))[..., None]
        colors = mixed(colors, self.suit, jacket)
        colors = colors * (1.0 - 0.12 * (0.5 - 0.5 * wrinkle) * jacket)[..., None]
        self.mesh.add_grid(grid, normals, colors * mottling(grid * 2.0, 0.05)[..., None])

    def build_lapel(self, side):
        heights = numpy.linspace(1.535, 1.20, 60)
        inner = numpy.interp(heights, *zip(*self.jacket_opening))[:, None] - 0.003
        reach = numpy.interp(heights, *zip(*self.lapel_reach))[:, None]
        spread = numpy.linspace(0.0, 1.0, 16)[None, :]
        across = inner + reach * spread
        lift = self.jacket_lift + 0.0015 + 0.0042 * numpy.sin(math.pi * (0.12 + 0.80 * spread)) ** 0.6
        depth = self.torso_front(across, heights[:, None], lift)
        grid = numpy.stack((side * across, numpy.broadcast_to(heights[:, None], across.shape), depth), axis=-1)
        normals = unit_or_fallback(surface_normals(grid, grid - (0.0, 0.0, 1.0), False), numpy.array((0.0, 0.0, 1.0)))
        sheen = 1.0 + 0.5 * numpy.sin(math.pi * spread) + 0.08 * numpy.sin(heights[:, None] * 900.0)
        self.mesh.add_grid(grid, normals, numpy.asarray(self.lapel) * sheen[..., None])
        piping = grid[:, -1]
        thickness = numpy.full(len(piping), 0.0013)
        self.sculptor.sweep(piping, thickness, thickness, numpy.asarray(self.lapel) * 1.6, up_hint=(0.0, 0.0, 1.0),
                            segments=8, mottle=0.0)

    def build_buttons(self):
        for height in (1.305, 1.268, 1.231, 1.194, 1.140, 1.105):
            center = numpy.array((0.0, height, float(self.torso_front(0.0, height, self.vest_lift)) + 0.0015))
            self.button(center, (0.0, 0.0, 1.0), 0.0068)
        for side in (1.0, -1.0):
            for height in (1.215, 1.165):
                across = 0.045
                center = numpy.array((side * across, height,
                                      float(self.torso_front(across, height, self.jacket_lift)) + 0.0015))
                self.button(center, normalized((side * 0.25, 0.0, 1.0)), 0.0085)

    def button(self, center, facing, radius):
        facing = normalized(facing)
        self.sculptor.ellipsoid(center, facing, radius * 0.45, radius, radius, self.gold, rings=12, segments=20,
                                mottle=0.03)
        across = normalized(numpy.cross((0.0, 1.0, 0.0), facing))
        rim = ring_points(center + facing * radius * 0.22, across, numpy.cross(facing, across), radius * 0.88, 25)
        self.sculptor.sweep(rim, numpy.full(25, radius * 0.14), numpy.full(25, radius * 0.14), self.gold,
                            up_hint=tuple(facing), segments=8, mottle=0.0)

    def build_neckwear(self):
        around = numpy.linspace(0.42, 2.0 * math.pi - 0.42, 72)
        rise = numpy.linspace(0.0, 1.0, 12)[:, None]
        radius = 0.071 - 0.006 * rise
        grid = numpy.stack((radius * numpy.sin(around), 1.540 + 0.050 * rise + 0.010 * numpy.cos(around) * rise,
                            0.006 + radius * 0.98 * numpy.cos(around)), axis=-1)
        inside = grid * (0.0, 1.0, 0.0) + (0.0, 0.0, 0.006)
        normals = unit_or_fallback(surface_normals(grid, inside, False), numpy.array((0.0, 1.0, 0.0)))
        for sign in (1.0, -1.0):
            self.mesh.add_grid(grid + sign * normals * 0.0012, sign * normals, self.shirt)
        for number, height in enumerate((1.548, 1.558, 1.568)):
            band = ring_points((0.0, height, 0.007), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.069 - 0.002 * number, 73)
            thickness = numpy.full(73, 0.0062)
            self.sculptor.sweep(band, thickness, thickness * 0.8, self.shirt, up_hint=(0.0, 1.0, 0.0), segments=14,
                                mottle=0.05)
        for top, length, half_width, layer in ((1.545, 0.150, 0.047, 0.000), (1.548, 0.105, 0.040, 0.009),
                                               (1.552, 0.062, 0.031, 0.018)):
            self.build_ruffle(top, length, half_width, layer)

    def build_ruffle(self, top, length, half_width, layer):
        along = numpy.linspace(0.0, 1.0, 34)[:, None]
        spread = numpy.linspace(-1.0, 1.0, 73)[None, :]
        across = spread * (0.012 + (half_width - 0.012) * along ** 0.7)
        scallop = 0.007 * along ** 4 * numpy.abs(numpy.sin(spread * 12.0))
        height = top - length * along - scallop + 0.012 * along * spread ** 2
        pleat = numpy.sin(spread * 19.0 + 0.8 * numpy.sin(along * 5.0))
        chest = self.torso_front(numpy.abs(across), numpy.clip(height, 1.30, 1.50), 0.0)
        depth = numpy.maximum(chest, 0.075) + 0.013 + layer + (0.002 + 0.0065 * along) * pleat
        grid = numpy.stack((numpy.broadcast_to(across, depth.shape), height, depth), axis=-1)
        normals = unit_or_fallback(surface_normals(grid, grid - (0.0, 0.0, 1.0), False), numpy.array((0.0, 0.0, 1.0)))
        eyelets = smoothstep((numpy.sin(spread * 36.0) * numpy.sin(along * 30.0) - 0.55) / 0.2) * smoothstep(
            (along - 0.55) / 0.2)
        shade = (0.84 + 0.16 * pleat) * (1.0 - 0.30 * eyelets)
        self.mesh.add_grid(grid, normals, numpy.asarray(self.shirt) * shade[..., None])
        hem = numpy.full(grid.shape[1], 0.0014)
        self.sculptor.sweep(grid[-1], hem, hem, self.shirt, up_hint=(0.0, 0.0, 1.0), segments=8, mottle=0.0)

    def build_medallion(self):
        sculptor = self.sculptor
        center = numpy.array((0.0, 1.512, float(self.torso_front(0.0, 1.50, 0.0)) + 0.044))
        across, upward = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
        sculptor.ellipsoid(center - (0.0, 0.0, 0.003), (0.0, 0.0, 1.0), 0.005, 0.019, 0.019, self.gold, rings=14,
                           segments=36, mottle=0.05)
        for radius, thickness in ((0.0190, 0.0026), (0.0135, 0.0015)):
            ring = ring_points(center, across, upward, radius, 49)
            sculptor.sweep(ring, numpy.full(49, thickness), numpy.full(49, thickness), self.gold,
                           up_hint=(0.0, 0.0, 1.0), segments=12, mottle=0.03)
        for bead in ring_points(center, across, upward, 0.0235, 17)[:-1]:
            sculptor.ellipsoid(bead, (0.0, 0.0, 1.0), 0.0026, 0.0026, 0.0026, self.gold, rings=8, segments=12,
                               mottle=0.0)
        sculptor.ellipsoid(center + (0.0, 0.0, 0.002), (0.0, 0.0, 1.0), 0.007, 0.0110, 0.0125, self.ruby,
                           up_hint=upward, rings=20, segments=28, mottle=0.0)

    def build_arm(self, side):
        sculptor = self.sculptor
        shoulder, elbow, wrist = (numpy.asarray(point, dtype=numpy.float64) for point in
                                  (self.shoulders[side], self.elbows[side], self.wrists[side]))
        self.use_bones(side_name("upper_arm", side), side_name("forearm", side))
        along = numpy.linspace(0.0, 1.0, 112)
        radii = hermite_profile((0.0, 0.18, 0.5, 0.75, 1.0), (0.067, 0.066, 0.057, 0.053, 0.049), along)
        centers = catmull_rom((shoulder, (shoulder + elbow) / 2.0, elbow, (elbow + wrist) / 2.0, wrist), len(along))
        sculptor.sweep(centers, radii, radii, self.suit, up_hint=(0.0, 0.0, 1.0), segments=56, cap_start=True,
                       mottle=0.05, scales=self.arm_creases)
        sculptor.ellipsoid(elbow, elbow - shoulder, 0.052, 0.055, 0.055, self.suit, rings=22, segments=36, mottle=0.05)
        self.use_bones(side_name("forearm", side))
        heading = normalized(wrist - elbow)
        sculptor.tube((wrist - heading * 0.045, wrist - heading * 0.02, wrist + heading * 0.004),
                      ((0.0, 0.0535, 0.0535), (1.0, 0.0530, 0.0530)), self.lapel, rings=14, segments=48,
                      up_hint=(0.0, 0.0, 1.0), cap_start=False, cap_end=False, mottle=0.04)
        for inner in (0.0, 0.006):
            sculptor.tube((wrist - heading * 0.02, wrist, wrist + heading * (0.020 - inner)),
                          ((0.0, 0.0440 - inner, 0.0440 - inner), (1.0, 0.0425 - inner, 0.0425 - inner)), self.shirt,
                          rings=12, segments=44, up_hint=(0.0, 0.0, 1.0), cap_start=False, cap_end=False, mottle=0.03)
        outward = normalized((side, 0.0, -0.35))
        outward = normalized(outward - heading * (outward @ heading))
        for step in (0.006, 0.020, 0.034):
            self.button(wrist - heading * step + outward * 0.0535, outward, 0.0050)


class VioletCountModel(CountModel):

    def choose_colors(self):
        super().choose_colors()
        self.cape_outside = (0.17, 0.05, 0.26)
        self.cape_lining = (0.56, 0.26, 0.82)
        self.ruby = (0.58, 0.16, 0.86)
        self.vest = (0.22, 0.08, 0.34)
        self.vest_pattern = (0.52, 0.34, 0.70)
        self.cape_trim = (0.62, 0.58, 0.70)
        self.gold = (0.70, 0.68, 0.76)

    def make_head(self):
        return YoungCountHead((0.0, 1.625, 0.015), 1.06)


class Wizard(SwiftFigure, Sorcerer):

    def __init__(self, height):
        self.settled = False
        super().__init__(height, WizardModel())
        self.eye_glow = 0.75
        self.accelerate()
        self.cloth_sway = Sway(self.cloth_skin, self.cloth_swings())
        self.beard_sway = Sway(self.hair_skin, self.hair_swings())

    def cloth_swings(self):
        rest = self.model.cloth[0]
        amount = self.cloth_flutter * self.model.cloth_looseness
        return ((0, amount, rest[:, 1] * 6.0 + rest[:, 0] * 4.0),
                (2, 0.6 * amount, rest[:, 1] * 5.0 + rest[:, 2] * 3.0 + math.pi / 2.0))

    def hair_swings(self):
        along = self.model.hair_along
        offset = self.model.hair_phases - 2.0 * math.pi * self.hair_waves_along * along
        amount = self.hair_sway * along ** 1.5
        return (0, amount, offset), (2, 0.6 * amount, offset + math.pi / 2.0)

    def pose(self):
        if self.acting or not self.settled:
            super().pose()
            self.settled = not self.acting
            return
        flutter = self.seconds * self.flutter_per_second * 2.0 * math.pi
        breeze = self.seconds * self.breeze_per_second * 2.0 * math.pi
        openness = self.speech.openness(self.seconds) if self.talking else 0.0
        jaw = self.model.skeleton.index["jaw"]
        self.matrices = self.model.skeleton.matrices({"jaw": (self.model.jaw.max_degrees * openness, 0.0, 0.0)},
                                                     (0.0, 0.0, 0.0))
        self.cloth_skin.positions[:] = self.cloth_sway.swing((flutter, 1.3 * flutter))
        self.cloth_skin.changed_positions = (0, len(self.cloth_skin.positions))
        beard = self.beard_sway.swing((breeze, breeze))
        self.hair_skin.positions[:] = beard
        self.hair_skin.turn_bone(self.matrices, jaw, beard)
        self.hair_skin.changed_positions = (0, len(beard))
        self.body_skin.turn_bone(self.matrices, jaw, self.body_skin.rest_positions)


class Count(SwiftFigure, Vampire):

    def __init__(self, height, model=None):
        super().__init__(height, model or CountModel())
        self.accelerate()
