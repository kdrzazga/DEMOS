import math
from concurrent.futures import ThreadPoolExecutor

import numpy
from OpenGL.GL import *

from lib.animals.dragon import Sculptor, catmull_rom, mottling, normalized, surface_normals, unit_or_fallback
from lib.animals.shark import hermite_profile
from lib.fantasy.anatomy import HairGrower, MuscleRelief, Speech, smoothstep
from lib.fantasy.fireballs import Fireballs, ThrowingTarget
from lib.fantasy.gpu_mesh import Sway, SwiftFigure
from lib.fantasy.human_head import mixed
from lib.fantasy.human_limbs import HumanLimbs
from lib.fantasy.physique import ArmRelief, BaggyFolds, HairLock, PazureHead, TorsoDetail
from lib.fantasy.rig import Choreography, LabeledMesh, Skin, biped_skeleton, jaw_bone, mirrored, side_name, sided
from lib.fantasy.sculpting import tuft_cloud


class FireballThrow(Choreography):

    def __init__(self, standing_pose, stride):
        self.releases = []
        self.throwing_sides = (1.0, -1.0, 1.0)
        super().__init__(standing_pose, stride)

    def windup(self, side):
        other = -side
        pose = {"chest": (0.0, 30.0 * side, 0.0), "head": (0.0, -30.0 * side, 0.0),
                side_name("fire_charge", side): (1.0, 0.0, 0.0)}
        sided(pose, "upper_arm", side, -120.0, 30.0)
        sided(pose, "forearm", side, -90.0)
        sided(pose, "upper_arm", other, -70.0)
        sided(pose, "forearm", other, -20.0)
        sided(pose, "thigh", other, -22.0)
        sided(pose, "shin", other, 25.0)
        sided(pose, "foot", other, -3.0)
        sided(pose, "thigh", side, 12.0)
        sided(pose, "shin", side, 15.0)
        sided(pose, "foot", side, -8.0)
        return pose

    def throw(self, side):
        other = -side
        pose = {"chest": (10.0, -25.0 * side, 0.0), "head": (-5.0, 25.0 * side, 0.0)}
        sided(pose, "upper_arm", side, -85.0, 8.0)
        sided(pose, "forearm", side, -5.0)
        sided(pose, "upper_arm", other, 15.0)
        sided(pose, "forearm", other, -40.0)
        sided(pose, "thigh", other, -32.0)
        sided(pose, "shin", other, 38.0)
        sided(pose, "foot", other, -6.0)
        sided(pose, "thigh", side, 20.0)
        sided(pose, "shin", side, 12.0)
        sided(pose, "foot", side, -12.0)
        return pose

    def strike(self, position):
        self.add(0.4, self.stand(), position)
        for side in self.throwing_sides:
            self.add(0.5, self.windup(side), position)
            self.add(0.25, self.windup(side), position)
            self.add(0.13, self.throw(side), position + self.punch_lunge)
            self.releases.append((self.keyframes[-1][0], side))
            self.add(0.3, self.throw(side), position + self.punch_lunge)
        self.add(0.6, self.stand(), position)
        self.add(0.8, self.stand(), position)
        self.add(1.0, self.crouch(), position)
        self.add(0.5, self.crouch(), position)


class PazureModel(HumanLimbs):

    def __init__(self, seed=13):
        self.generator = numpy.random.default_rng(seed)
        self.configure_limbs()
        self.skin = (0.60, 0.41, 0.30)
        self.lip = (0.48, 0.30, 0.25)
        self.nipple = (0.40, 0.23, 0.18)
        self.dark_crease = (0.12, 0.07, 0.06)
        self.iris = (0.26, 0.15, 0.08)
        self.nail = (0.66, 0.50, 0.42)
        self.knuckle_flush = (0.52, 0.31, 0.23)
        self.hair_colors = ((0.17, 0.11, 0.07), (0.12, 0.08, 0.05), (0.22, 0.15, 0.10), (0.09, 0.06, 0.05))
        self.trousers = (0.20, 0.17, 0.13)
        self.seam_thread = (0.36, 0.30, 0.21)
        self.belt = (0.12, 0.08, 0.06)
        self.belt_thread = (0.34, 0.25, 0.17)
        self.buckle = (0.55, 0.52, 0.48)
        self.boot = (0.08, 0.065, 0.06)
        self.sole = (0.045, 0.04, 0.038)
        self.lace = (0.22, 0.19, 0.16)
        self.torso_points = ((0.0, 0.90, 0.0), (0.0, 1.12, 0.01), (0.0, 1.32, 0.01), (0.0, 1.47, -0.01),
                             (0.0, 1.53, -0.02))
        self.torso_profile = ((0.0, 0.15, 0.11), (0.25, 0.14, 0.105), (0.55, 0.18, 0.12), (0.8, 0.21, 0.125),
                              (0.93, 0.20, 0.11), (1.0, 0.10, 0.08))
        self.torso_relief = MuscleRelief(anchor=(0.0, 0.90, 0.0), axis=(0.0, 1.0, 0.0), anchor_height=0.90,
                                         lateral_scale=0.84, vertical_scale=0.85, texture=TorsoDetail())
        self.torso_relief.ab_thickness = 0.004
        self.torso_relief.pec_thickness = 0.028
        self.torso_relief.pec_shelf = 0.4
        self.torso_relief.oblique_thickness = 0.006
        self.torso_relief.serratus_thickness = 0.004
        self.torso_relief.navel_depth = 1e-6
        self.torso_relief.groin_depth = 0.004
        self.torso_relief.crease_darkening = 0.14
        self.torso_relief.groove_darkening = 0.05
        self.nipple_place = (0.098, 1.318)
        self.chest_hair_shade = 0.30
        self.chest_hair_count = 1100
        self.trail_hair_count = 220
        self.forearm_hair_count = 380
        self.shoulder = (0.22, 1.44, -0.01)
        self.elbow = (0.29, 1.15, -0.03)
        self.wrist = (0.32, 0.90, 0.04)
        self.hand_direction = (0.0, -1.0, 0.1)
        self.arm_profile = ((0.0, 0.056, 0.056), (0.12, 0.056, 0.056), (0.30, 0.049, 0.050), (0.46, 0.043, 0.043),
                            (0.54, 0.042, 0.043), (0.65, 0.046, 0.045), (0.82, 0.036, 0.034), (0.95, 0.0265, 0.0235),
                            (1.0, 0.0260, 0.0220))
        self.arm_rings = 124
        self.arm_segments = 96
        self.wrists = {side: mirrored(self.wrist, side) for side in (1.0, -1.0)}
        self.hand_directions = {side: self.hand_direction for side in (1.0, -1.0)}
        self.palm_normals = {side: (-side, 0.0, 0.0) for side in (1.0, -1.0)}
        self.finger_curls = {side: 25.0 for side in (1.0, -1.0)}
        self.finger_spreads = {side: 0.35 for side in (1.0, -1.0)}
        self.thumb_sides = {side: -side for side in (1.0, -1.0)}
        self.hip = (0.10, 0.93, 0.0)
        self.knee = (0.105, 0.50, 0.02)
        self.ankle = (0.10, 0.11, 0.0)
        self.toe = (0.10, 0.03, 0.18)
        self.leg_offsets = (0.0, 0.012, 0.025, 0.019, 0.015)
        self.leg_profile = ((0.0, 0.090, 0.090), (0.25, 0.100, 0.098), (0.52, 0.104, 0.102), (0.76, 0.101, 0.099),
                            (0.93, 0.095, 0.093), (1.0, 0.080, 0.078))
        self.leg_rings = 136
        self.leg_segments = 116
        self.hips_points = ((0.0, 1.045, 0.0), (0.0, 0.95, -0.005), (0.0, 0.86, 0.0))
        self.hips_profile = ((0.0, 0.160, 0.121), (0.5, 0.177, 0.132), (1.0, 0.174, 0.128))
        self.hips_leg_start = 1.0
        self.hips_leg_fade = 0.20
        self.hips_leg_share = 0.45
        self.hips_leg_seam = 0.10
        self.waist_height = 1.02
        self.covered_height = 0.95
        self.belt_radii = (0.1655, 0.1265)
        self.belt_half_height = 0.0195
        self.head = PazureHead((0.0, 1.595, 0.014), 0.95)
        self.jaw = self.head.make_jaw(14.0)
        self.ear_place = (0.0715, 0.100, -0.010)
        self.ear_size = (0.0185, 0.0315)
        self.beard_count = 420
        self.mustache_count = 90
        self.scalp_hair_count = 460
        self.scalp_lock = HairLock(self.generator, 4, 0.0065, 0.0035, 3)
        self.beard_lock = HairLock(self.generator, 4, 0.0045, 0.0020, 3)
        self.mustache_lock = HairLock(self.generator, 4, 0.0028, 0.0010, 3)
        self.hair_colliders = [((0.0, 1.70, 0.01), 0.095), ((0.0, 1.635, 0.04), 0.068), ((0.0, 1.56, -0.01), 0.07)]
        self.beard_grower = HairGrower(self.generator, self.hair_colliders, 0.018, 0.25, (0.0, -1.0, 0.1))
        self.scalp_grower = HairGrower(self.generator, self.hair_colliders, 0.025, 0.35, (0.0, -1.0, -0.2))
        self.stride = 0.5
        self.standing_pose = {}
        self.skeleton = self.build_skeleton()
        self.mesh = LabeledMesh()
        self.sculptor = Sculptor(self.mesh)
        self.body, self.body_bones = self.built(self.build_body)
        self.shade_chest_hair(self.body)
        self.clothes, self.clothes_bones = self.built(self.build_clothes)
        self.attach_hips_to_legs()
        self.hair_along = []
        self.hair_phases = []
        self.hair, self.hair_bones = self.built(self.build_hair, ("head",))
        self.hair_along = numpy.concatenate(self.hair_along).astype(numpy.float32)
        self.hair_phases = numpy.concatenate(self.hair_phases).astype(numpy.float32)
        heights = numpy.concatenate([part[0][:, 1] for part in (self.body, self.clothes, self.hair)])
        self.bottom = float(heights.min())
        self.total_height = float(heights.max()) - self.bottom

    def build_skeleton(self):
        radii = {"pelvis": 0.17, "chest": 0.17, "head": 0.09, "upper_arm": 0.05, "forearm": 0.05, "hand": 0.04,
                 "thigh": 0.06, "shin": 0.06, "foot": 0.05, "waist_blend": 0.12, "neck_blend": 0.05,
                 "shoulder_blend": 0.07, "elbow_blend": 0.05, "wrist_blend": 0.025, "hip_blend": 0.08,
                 "knee_blend": 0.10, "ankle_blend": 0.03}
        wrist = numpy.asarray(self.wrist)
        return biped_skeleton(((0.0, 1.10, 0.0), (0.0, 0.85, 0.0)),
                              ((0.0, 1.10, 0.0), (0.0, 1.30, 0.0), (0.0, 1.50, -0.02)),
                              ((0.0, 1.52, -0.02), (0.0, 1.62, 0.0), (0.0, 1.72, 0.02)),
                              (self.shoulder, self.elbow), (self.elbow, self.wrist),
                              (self.wrist, tuple(wrist + normalized(self.hand_direction) * 0.17)),
                              (self.hip, self.knee), (self.knee, self.ankle), (self.ankle, self.toe),
                              radii, (jaw_bone(self.jaw, 0.03),))

    def use_bones(self, *names):
        self.mesh.bone_group = names

    def built(self, builder, group=("pelvis",)):
        self.mesh = LabeledMesh()
        self.mesh.bone_group = group
        self.sculptor.mesh = self.mesh
        builder()
        arrays = self.mesh.arrays()
        return arrays, self.mesh.bone_labels(self.skeleton, arrays[0])

    def chest_hair_density(self, positions):
        x, y, z = positions[:, 0], positions[:, 1], positions[:, 2]
        chest = ((1.0 - smoothstep((numpy.abs(x) - 0.06) / 0.08)) * smoothstep((y - 1.2) / 0.06)
                 * (1.0 - smoothstep((y - 1.43) / 0.04)) * (z > 0.06))
        trail = (1.0 - smoothstep(numpy.abs(x) / 0.025)) * smoothstep((y - 1.02) / 0.04) * (y < 1.25) * (z > 0.06)
        return chest, trail

    def shade_chest_hair(self, part):
        positions, _, colors, _ = part
        x, y = positions[:, 0], positions[:, 1]
        chest, trail = self.chest_hair_density(positions)
        fuzz = 0.6 + 0.4 * numpy.abs(numpy.sin(x * 211.0 + y * 97.0) * numpy.sin(y * 173.0 - x * 61.0))
        darkening = numpy.clip(numpy.maximum(chest, 0.7 * trail) * fuzz, 0.0, 1.0) * self.chest_hair_shade
        darkening[self.torso_count:] = 0.0
        colors *= (1.0 - darkening)[:, None].astype(numpy.float32)

    def build_body(self):
        self.use_bones("pelvis", "chest")
        self.sculptor.tube(self.torso_points, self.torso_profile, self.skin, up_hint=(0.0, 0.0, 1.0), mottle=0.04,
                           scales=self.torso_relief)
        self.torso_count = self.mesh.vertex_count
        self.cut_covered_skin()
        self.build_nipples()
        self.build_chest_hair()
        self.build_shoulders()
        self.build_head()
        for side in (1.0, -1.0):
            self.use_bones(side_name("upper_arm", side), side_name("forearm", side))
            self.build_arm(side)
            self.use_bones(side_name("hand", side))
            self.build_hand(side)

    def cut_covered_skin(self):
        heights = numpy.concatenate(self.mesh.positions)[:, 1]
        triangles = numpy.concatenate(self.mesh.indices).reshape(-1, 3)
        visible = heights[triangles].max(axis=1) > self.covered_height
        self.mesh.indices = [triangles[visible].reshape(-1)]

    def torso_surface(self):
        positions = numpy.concatenate(self.mesh.positions)[:self.torso_count].astype(numpy.float64)
        normals = numpy.concatenate(self.mesh.normals)[:self.torso_count].astype(numpy.float64)
        return positions, normalized(normals)

    def build_nipples(self):
        positions, normals = self.torso_surface()
        colors = numpy.concatenate([part.reshape(-1, 3) for part in self.mesh.colors])[:self.torso_count]
        for side in (1.0, -1.0):
            across, height = side * self.nipple_place[0], self.nipple_place[1]
            offset = numpy.hypot(positions[:, 0] - across, positions[:, 1] - height)
            offset = numpy.where(positions[:, 2] > 0.0, offset, 1.0)
            areola = 0.85 * (1.0 - smoothstep((offset - 0.0095) / 0.0045))
            colors = mixed(colors, self.nipple, areola)
            nearest = int(offset.argmin())
            self.sculptor.ellipsoid(positions[nearest] + normals[nearest] * 0.0005, normals[nearest], 0.0035, 0.0036,
                                    0.0036, self.nipple, rings=12, segments=18, mottle=0.06)
        chunks = numpy.cumsum([len(part) for part in self.mesh.colors])
        torso_chunks = int(numpy.searchsorted(chunks, self.torso_count)) + 1
        self.mesh.colors[:torso_chunks] = numpy.split(colors.astype(numpy.float32), chunks[:torso_chunks - 1])

    def hair_shades(self, count):
        choice = self.generator.integers(len(self.hair_colors), size=count)
        return numpy.asarray(self.hair_colors)[choice] * self.generator.uniform(0.8, 1.2, (count, 1))

    def build_chest_hair(self):
        generator = self.generator
        positions, normals = self.torso_surface()
        for density, count, length in zip(self.chest_hair_density(positions),
                                          (self.chest_hair_count, self.trail_hair_count),
                                          ((0.012, 0.024), (0.010, 0.017))):
            chosen = generator.choice(len(positions), count, p=density / density.sum())
            roots, outward = positions[chosen], normals[chosen]
            swirl = numpy.stack((-numpy.sign(roots[:, 0]) * 0.35, numpy.full(count, -0.7), numpy.zeros(count)), axis=-1)
            directions = normalized(outward * 0.45 + swirl + generator.normal(0.0, 0.45, (count, 3)))
            shades = self.hair_shades(count)
            tuft_cloud(self.mesh, roots - outward * 0.001, outward, directions, generator.uniform(*length, count),
                       generator.uniform(0.0004, 0.0008, count), generator.uniform(0.0, 0.7, count), shades * 0.8,
                       shades * 1.2, rings=5)

    def build_shoulders(self):
        sculptor = self.sculptor
        for side in (1.0, -1.0):
            self.use_bones(side_name("upper_arm", side))
            sculptor.ellipsoid(mirrored((0.216, 1.432, -0.01), side), (side * 0.45, -1.0, 0.05), 0.088, 0.064, 0.060,
                               self.skin, up_hint=(0.0, 0.0, 1.0), rings=32, segments=48, mottle=0.04)
            self.use_bones("chest")
            sculptor.ellipsoid(mirrored((0.088, 1.492, -0.032), side), (side, -0.4, 0.0), 0.108, 0.036, 0.036, self.skin,
                               rings=32, segments=40, mottle=0.04)

    def build_head(self):
        head = self.head
        head.build(self.sculptor, self.skin, self.lip, self.dark_crease)
        head.build_eyeballs(self.mesh)
        head.build_irises(self.mesh, self.iris)
        head.build_brows(self.sculptor, self.generator, self.hair_colors)
        self.use_bones("head")
        for side in (1.0, -1.0):
            self.build_ear(side)

    def build_ear(self, side):
        reach = numpy.linspace(0.0, 1.0, 30)[:, None]
        around = numpy.linspace(0.0, 2.0 * math.pi, 73)[None, :]
        half_width, half_height = self.ear_size
        upward, backward = numpy.sin(around), numpy.cos(around)
        narrowing = 1.0 - 0.34 * smoothstep(-upward) + 0.08 * smoothstep(upward)
        attached = smoothstep((backward + 0.75) / 0.45)
        helix = numpy.exp(-((reach - 0.90) / 0.085) ** 2) * (0.25 + 0.75 * attached) * (
                1.0 - 0.75 * smoothstep((-upward - 0.55) / 0.3))
        antihelix = numpy.exp(-((reach - 0.58) / 0.11) ** 2) * smoothstep((backward + 0.35) / 0.6)
        concha = numpy.exp(-(reach / 0.36) ** 2)
        tragus = numpy.exp(-((reach - 0.48) / 0.14) ** 2) * numpy.exp(-(((around - math.pi) / 0.35) ** 2))
        lift = 0.0050 * helix + 0.0036 * antihelix + 0.0045 * tragus - 0.0075 * concha
        back = numpy.array((side * 0.42, 0.10, -0.90))
        back = back / numpy.linalg.norm(back)
        outward = normalized(numpy.cross(back, (0.0, 1.0, 0.0)) * -side)
        rise = numpy.cross(outward, back) * side
        rise = rise * numpy.sign(rise[1])
        center = self.head.world((side * self.ear_place[0], *self.ear_place[1:])) + back * half_width * 0.62
        flat = (center + (reach * backward * half_width * narrowing)[..., None] * back
                + (reach * upward * half_height)[..., None] * rise)
        fold = numpy.clip(concha * 1.1 + 0.5 * numpy.exp(-((reach - 0.75) / 0.06) ** 2) * attached, 0.0, 1.0)
        for sheet, facing, shade in ((flat + lift[..., None] * outward, outward, 1.0 - 0.55 * fold),
                                     (flat - (0.0045 * (1.0 - reach ** 4) + 0.0)[..., None] * outward
                                      + (lift * reach ** 6)[..., None] * outward, -outward, numpy.ones(flat.shape[:2]))):
            normals = unit_or_fallback(surface_normals(sheet, sheet - facing, True), facing)
            colors = mixed(numpy.broadcast_to(numpy.asarray(self.skin), sheet.shape), self.head.flush_color, 0.35)
            self.mesh.add_grid(sheet, normals, colors * shade[..., None])

    def build_arm(self, side):
        sculptor = self.sculptor
        generator = self.generator
        shoulder, elbow, wrist = (mirrored(point, side) for point in (self.shoulder, self.elbow, self.wrist))
        along = numpy.linspace(0.0, 1.0, self.arm_rings)
        knots, widths, depths = (numpy.array(column) for column in zip(*self.arm_profile))
        centers = catmull_rom((shoulder, (shoulder + elbow) / 2.0, elbow, (elbow + wrist) / 2.0, wrist), len(along))
        relief = ArmRelief(side, sculptor.dome_rings)
        chunk = len(self.mesh.normals)
        sculptor.sweep(centers, hermite_profile(knots, widths, along), hermite_profile(knots, depths, along), self.skin,
                       up_hint=(0.0, 0.0, 1.0), segments=self.arm_segments, cap_start=True, cap_end=True, mottle=0.04,
                       scales=relief)
        surface = relief.surface.reshape(-1, 3)
        normals = numpy.asarray(self.mesh.normals[chunk], dtype=numpy.float64).reshape(-1, 3)
        progress = numpy.repeat(relief.progress(len(relief.surface)), relief.surface.shape[1])
        density = (smoothstep((progress - 0.56) / 0.12) * smoothstep((0.97 - progress) / 0.05)
                   * smoothstep((normals[:, 0] * side + 0.35) / 0.7))
        count = self.forearm_hair_count
        chosen = generator.choice(len(surface), count, p=density / density.sum())
        outward = normals[chosen]
        directions = normalized(outward * 0.35 + normalized(wrist - elbow) + (0.0, 0.0, -0.3)
                                + generator.normal(0.0, 0.25, (count, 3)))
        shades = self.hair_shades(count)
        tuft_cloud(self.mesh, surface[chosen] - outward * 0.0008, outward, directions,
                   generator.uniform(0.008, 0.015, count), generator.uniform(0.0001, 0.0004, count),
                   generator.uniform(0.0, 0.3, count), shades, shades * 1.3, rings=4)

    def build_clothes(self):
        self.use_bones("pelvis")
        self.build_hips()
        self.build_belt()
        for side in (1.0, -1.0):
            self.use_bones(side_name("thigh", side), side_name("shin", side))
            self.build_trouser_leg(side)
            self.use_bones(side_name("shin", side), side_name("foot", side))
            self.build_shoe(mirrored(self.ankle, side))

    def stitch(self, folds, fractions, angles, lift=0.0008, radius=0.0009):
        path = folds.path(fractions, angles, lift)
        apart = numpy.linalg.norm(numpy.diff(path, axis=0), axis=1) > 1e-5
        path = path[numpy.concatenate(((True,), apart))]
        dashes = (numpy.arange(len(path)) % 4 < 2)[:, None, None]
        colors = numpy.where(dashes, numpy.asarray(self.seam_thread), numpy.asarray(self.trousers) * 0.7)
        thickness = numpy.full(len(path), radius)
        self.sculptor.sweep(path, thickness, thickness, colors, segments=5, mottle=0.0)

    def patch(self, folds, fractions, angles, thickness):
        rows = numpy.unique(folds.rows(numpy.linspace(*fractions, 40)))
        columns = folds.columns(numpy.linspace(*angles, 36))
        columns = columns[numpy.concatenate(((True,), numpy.diff(columns) != 0))]
        grid = folds.surface[rows][:, columns]
        outward = unit_or_fallback(grid - folds.surface[rows][:, :-1].mean(axis=1)[:, None, :], numpy.zeros(3))
        down = numpy.abs(numpy.linspace(-1.0, 1.0, len(rows)))[:, None]
        across = numpy.abs(numpy.linspace(-1.0, 1.0, len(columns)))[None, :]
        edge = numpy.maximum(down, across)
        lift = thickness * (1.0 - edge ** 12) - 0.001 * edge ** 12
        grid = grid + outward * lift[..., None]
        normals = unit_or_fallback(surface_normals(grid, grid - outward, False), outward)
        stitches = numpy.exp(-((edge - 0.86) / 0.035) ** 2)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.trousers) * 1.08, grid.shape), self.seam_thread,
                       0.7 * stitches)
        self.mesh.add_grid(grid, normals, colors * mottling(grid * 3.0, 0.08)[..., None])

    def build_hips(self):
        folds = BaggyFolds(1.0, 0.0035, ((0.75, 0.30, 0.0040, 26.0),), 0.0)
        self.sculptor.tube(self.hips_points, self.hips_profile, self.trousers, rings=90, segments=176,
                           up_hint=(0.0, 0.0, 1.0), cap_start=False, mottle=0.06, scales=folds)
        folds.surface = folds.surface[:90]
        for shift in (0.0, 0.05):
            self.stitch(folds, numpy.linspace(0.16, 0.80, 90),
                        0.17 + shift * 0.6 - 0.17 * smoothstep((numpy.linspace(0.0, 1.0, 90) - 0.6) / 0.4))
        for side in (1.0, -1.0):
            slant = numpy.linspace(0.0, 1.0, 70)
            for shift in (0.0, 0.05):
                self.stitch(folds, 0.17 + 0.42 * slant, side * (0.72 + shift + 0.62 * slant ** 1.6))
            self.patch(folds, (0.26, 0.74), (side * 2.20, side * 2.86), 0.0032)
        self.hips_count = self.mesh.vertex_count

    def attach_hips_to_legs(self):
        labels, overrides, _ = self.clothes_bones
        positions = self.clothes[0][:self.hips_count].astype(numpy.float64)
        lateral = positions[:, 0]
        right, left = self.skeleton.index["thigh_r"], self.skeleton.index["thigh_l"]
        labels[:self.hips_count] = numpy.where(lateral >= 0.0, right, left)
        overrides[:self.hips_count] = (
                self.hips_leg_share * smoothstep((self.hips_leg_start - positions[:, 1]) / self.hips_leg_fade)
                * smoothstep(numpy.abs(lateral) / self.hips_leg_seam))

    def belt_point(self, angle, lift, height):
        width, depth = self.belt_radii
        return numpy.stack(numpy.broadcast_arrays((width + lift) * numpy.sin(angle), self.waist_height + height,
                                                  (depth + lift) * numpy.cos(angle)), axis=-1)

    def build_belt(self):
        sculptor = self.sculptor
        angles = numpy.linspace(0.0, 2.0 * math.pi, 289)[None, :]
        section = numpy.linspace(0.0, 2.0 * math.pi, 29)[:, None]
        rounded = numpy.sign(numpy.sin(section)) * numpy.abs(numpy.sin(section)) ** 0.35
        thickness = 0.0032 * numpy.sign(numpy.cos(section)) * numpy.abs(numpy.cos(section)) ** 0.35
        grid = self.belt_point(angles, thickness, self.belt_half_height * rounded)
        inside = self.belt_point(angles, 0.0, 0.0)
        normals = unit_or_fallback(surface_normals(grid, inside, False), normalized(inside * (1.0, 0.0, 1.0)))
        stitched = (numpy.abs(numpy.abs(rounded) - 0.80) < 0.09) & (thickness > 0.0) & (
                numpy.arange(289)[None, :] % 3 < 2)
        colors = mixed(numpy.broadcast_to(numpy.asarray(self.belt), grid.shape), self.belt_thread,
                       0.75 * stitched.astype(numpy.float64))
        self.mesh.add_grid(grid, normals, colors * mottling(grid * 5.0, 0.16)[..., None])
        for angle in (0.62, 1.55, 2.55, -0.62, -1.55, -2.55):
            loop = [self.belt_point(angle, lift, height) for lift, height in
                    ((-0.002, 0.029), (0.0052, 0.024), (0.0058, 0.0), (0.0052, -0.024), (-0.002, -0.029))]
            outward = tuple(normalized(loop[2] * (1.0, 0.0, 1.0)))
            sculptor.tube(loop, ((0.0, 0.0065, 0.0017), (1.0, 0.0065, 0.0017)), self.trousers, rings=20, segments=14,
                          up_hint=outward, mottle=0.08)
        self.build_buckle()

    def build_buckle(self):
        sculptor = self.sculptor
        around = numpy.linspace(0.0, 2.0 * math.pi, 81)
        sine, cosine = numpy.sin(around), numpy.cos(around)
        across = 0.031 * numpy.sign(sine) * numpy.abs(sine) ** 0.35
        height = 0.0245 * numpy.sign(cosine) * numpy.abs(cosine) ** 0.35
        width, depth = self.belt_radii
        front = depth * numpy.sqrt(1.0 - (across / width) ** 2) + 0.0072
        frame = numpy.stack((across, self.waist_height + height, front), axis=-1)
        thickness = numpy.full(len(frame), 0.0036)
        sculptor.sweep(frame, thickness, thickness, self.buckle, up_hint=(0.0, 0.0, 1.0), segments=14, mottle=0.05)
        middle = depth + 0.0072
        sculptor.tube(((-0.030, self.waist_height, middle - 0.001), (0.0, self.waist_height, middle + 0.002),
                       (0.033, self.waist_height, middle + 0.0015)), ((0.0, 0.0026, 0.0026), (1.0, 0.0020, 0.0020)),
                      self.buckle, rings=20, segments=12, up_hint=(0.0, 0.0, 1.0), mottle=0.05)
        for place in range(4):
            angle = 0.27 + 0.085 * place
            point = self.belt_point(angle, 0.0030, 0.0)
            sculptor.ellipsoid(point, normalized(point * (1.0, 0.0, 1.0)), 0.0008, 0.0024, 0.0024, self.dark_crease,
                               rings=6, segments=14, mottle=0.0)

    def build_trouser_leg(self, side):
        sculptor = self.sculptor
        hip, knee, ankle = (mirrored(point, side) for point in (self.hip, self.knee, self.ankle))
        path = (hip + (0.0, 0.03, 0.0), (hip + knee) / 2.0, knee, (knee + ankle) / 2.0, ankle + (0.0, 0.025, 0.0))
        path = [point + (side * offset, 0.0, 0.0) for point, offset in zip(path, self.leg_offsets)]
        along = numpy.linspace(0.0, 1.0, self.leg_rings)
        knots, widths, depths = (numpy.array(column) for column in zip(*self.leg_profile))
        folds = BaggyFolds(side, 0.0055, ((0.08, 0.09, 0.0035, 60.0), (0.52, 0.10, 0.0055, 74.0),
                                          (0.90, 0.10, 0.0085, 96.0)), 0.0030)
        sculptor.sweep(catmull_rom(path, len(along)), hermite_profile(knots, widths, along),
                       hermite_profile(knots, depths, along), self.trousers, up_hint=(0.0, 0.0, 1.0),
                       segments=self.leg_segments, mottle=0.06, scales=folds)
        for shift in (-0.045, 0.045):
            self.stitch(folds, along, numpy.full(len(along), math.pi / 2.0 + shift))
        hem = folds.surface[-1]
        thickness = numpy.full(len(hem), 0.0042)
        sculptor.sweep(hem, thickness, thickness, numpy.asarray(self.trousers) * 0.85, up_hint=(0.0, 1.0, 0.0),
                       segments=12, mottle=0.08)

    def add_lock(self, lock, points, radius, weight=None):
        color = numpy.asarray(self.hair_colors[self.generator.integers(len(self.hair_colors))])
        count = lock.hairs * 2 * len(points) * lock.sides
        if weight is not None:
            self.mesh.next_weights = numpy.full(count, weight)
        self.hair_along.append(lock.build(self.mesh, points, radius, color))
        self.hair_phases.append(numpy.full(count, self.generator.uniform(0.0, 2.0 * math.pi)))

    def spots(self, count, region):
        roots, normals = zip(*self.head.skin_spots(self.generator, count, region))
        return numpy.array(roots), normalized(numpy.array(normals))

    def build_hair(self):
        generator, head = self.generator, self.head
        head.build_hair_cap(self.sculptor, numpy.asarray(self.hair_colors[1]))
        self.hair_along.append(numpy.zeros(self.mesh.vertex_count))
        self.hair_phases.append(numpy.zeros(self.mesh.vertex_count))
        self.build_beard()
        self.use_bones("head")
        roots, normals = self.spots(self.scalp_hair_count,
                                    lambda across, height, azimuth: head.scalp_rise(height) > 0.001)
        for root, normal in zip(roots, normals):
            heading = normal + (0.0, 0.45, 0.0) + generator.normal(0.0, 0.3, 3)
            self.add_lock(self.scalp_lock, self.scalp_grower.grown(root, heading, int(generator.integers(3, 7)), 0.08),
                          0.0019)

    def build_beard(self):
        generator, head = self.generator, self.head
        self.use_bones("jaw")
        roots, normals = self.spots(self.beard_count, lambda across, height, azimuth:
                                    (head.beard_mask(across, height, azimuth) > 0.5)
                                    & (head.mustache_mask(across, height) < 0.1))
        for root, normal, share in zip(roots, normals, head.jaw_share(roots)):
            points = self.beard_grower.grown(root, normal * 0.65 + (0.0, -0.6, 0.0), int(generator.integers(2, 5)), 0.2)
            self.add_lock(self.beard_lock, points, 0.0015, share)
        self.use_bones("head")
        roots, normals = self.spots(self.mustache_count, lambda across, height, azimuth:
                                    (head.mustache_mask(across, height) > 0.4) & (numpy.abs(azimuth) < 1.0))
        for root in roots:
            side = 1.0 if root[0] > 0.0 else -1.0
            points = self.beard_grower.grown(root, (side * 0.9, -0.8, 0.35), 2, 0.25)
            self.add_lock(self.mustache_lock, root + (points - root) * 0.55, 0.0011)


class Pazure(SwiftFigure):

    def __init__(self, height, model=None):
        self.model = model or PazureModel()
        self.height = height
        self.position = (0.0, 0.0, 0.0)
        self.yaw = 0.0
        self.acting = True
        self.talking = False
        self.speech = Speech(seed=12)
        self.hair_sway = 0.006
        self.hair_waves_along = 0.6
        self.breeze_per_second = 0.4
        self.skin_specular = (0.22, 0.18, 0.15, 1.0)
        self.skin_shininess = 24.0
        self.seconds = 0.0
        self.act_seconds = 0.0
        self.advance = 0.0
        model = self.model
        self.ground = model.bottom
        self.choreography = FireballThrow(model.standing_pose, model.stride)
        self.palm_offset = 0.06
        self.target = ThrowingTarget((0.0, 1.35, 3.6), 0.24)
        self.fireballs = Fireballs(self.target)
        self.fire_light_attenuation = (0.5, 0.0, 6.0)
        self.aim_scatter = 0.07
        self.charges = {1.0: 0.0, -1.0: 0.0}
        self.matrices = model.skeleton.matrices({}, (0.0, 0.0, 0.0))
        self.body_skin = Skin(model.body, *model.body_bones, model.skeleton)
        self.clothes_skin = Skin(model.clothes, *model.clothes_bones, model.skeleton)
        self.hair_skin = Skin(model.hair, *model.hair_bones, model.skeleton)
        self.accelerate()
        self.skinning = ThreadPoolExecutor(2)
        self.wind = self.make_wind()
        self.pose()

    def restart(self):
        self.seconds = 0.0
        self.act_seconds = 0.0
        self.fireballs.clear()
        self.target.clear_scorch()
        self.pose()

    def update(self, seconds):
        self.seconds += seconds
        before = self.act_seconds % self.choreography.duration
        if self.acting:
            self.act_seconds += seconds
        after = self.act_seconds % self.choreography.duration
        self.pose()
        if after < before:
            self.target.clear_scorch()
        if self.acting:
            for release, side in self.choreography.releases:
                crossed = before < release <= after if after >= before else (release > before or release <= after)
                if crossed:
                    self.release_fireball(side)
        self.fireballs.update(seconds)

    def palm_point(self, side):
        model = self.model
        palm = numpy.asarray(model.wrist) + normalized(model.hand_direction) * self.palm_offset
        matrix = self.matrices[model.skeleton.index[side_name("hand", side)]]
        point = matrix[:3, :3] @ numpy.asarray(mirrored(tuple(palm), side)) + matrix[:3, 3]
        return point - (0.0, self.ground, 0.0)

    def release_fireball(self, side):
        origin = self.palm_point(side)
        aim = self.target.center + self.fireballs.generator.normal(0.0, self.aim_scatter, 3) * (1.0, 1.0, 0.0)
        self.fireballs.throw(origin, aim - origin)

    def held_fire(self):
        return [(self.palm_point(side), charge) for side, charge in self.charges.items()]

    def pose(self):
        angles, self.advance = self.choreography.pose_at(self.act_seconds) if self.acting else ({}, 0.0)
        for side in self.charges:
            charge = angles.pop(side_name("fire_charge", side), (0.0, 0.0, 0.0))[0]
            self.charges[side] = min(max(charge, 0.0), 1.0)
        if self.talking:
            angles["jaw"] = (self.model.jaw.max_degrees * self.speech.openness(self.seconds), 0.0, 0.0)
        matrices = self.model.skeleton.matrices(angles, (0.0, 0.0, self.advance))
        self.matrices = matrices
        body = self.skinning.submit(self.body_skin.deform, matrices)
        clothes = self.skinning.submit(self.clothes_skin.deform, matrices)
        breeze = self.seconds * self.breeze_per_second * 2.0 * math.pi
        self.hair_skin.deform_arranged(matrices, self.wind.swing((breeze, breeze)))
        body.result()
        clothes.result()
        self.ground = self.clothes_skin.lowest() if self.acting else self.model.bottom

    def make_wind(self):
        along = self.model.hair_along
        offset = self.model.hair_phases - 2.0 * math.pi * self.hair_waves_along * along
        amount = self.hair_sway * along ** 1.5
        return Sway(self.hair_skin, ((0, amount, offset), (2, 0.6 * amount, offset + math.pi / 2.0)))

    def scale(self):
        return self.height / self.model.total_height

    def focus(self):
        forward = self.advance * self.scale()
        return self.position[0] + forward * math.sin(self.yaw), self.position[2] + forward * math.cos(self.yaw)

    def render(self):
        scale = self.scale()
        glPushMatrix()
        glTranslatef(*self.position)
        glRotatef(math.degrees(self.yaw), 0.0, 1.0, 0.0)
        glScalef(scale, scale, scale)
        glPushAttrib(GL_LIGHTING_BIT | GL_ENABLE_BIT)
        held = self.held_fire()
        self.fireballs.place_light(GL_LIGHT3, held, self.fire_light_attenuation)
        glEnable(GL_NORMALIZE)
        glDisable(GL_CULL_FACE)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, self.skin_specular)
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, self.skin_shininess)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glPushMatrix()
        glTranslatef(0.0, -self.ground, 0.0)
        self.draw(*self.body_skin.arrays())
        self.draw(*self.clothes_skin.arrays())
        self.draw(*self.hair_skin.arrays())
        glPopMatrix()
        self.target.render()
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        self.fireballs.render(held)
        glPopAttrib()
        glPopMatrix()
