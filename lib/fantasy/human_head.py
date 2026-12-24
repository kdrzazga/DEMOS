import math

import numpy

from lib.animals.dragon import catmull_rom, mottling, normalized, surface_normals, unit_or_fallback
from lib.animals.shark import hermite_profile
from lib.fantasy.anatomy import Jaw, smoothstep


def bell(across, upward, center, spread):
    return numpy.exp(-((across - center[0]) / spread[0]) ** 2 - ((upward - center[1]) / spread[1]) ** 2)


def groove_along(across, upward, points, width):
    nearest = numpy.full(numpy.broadcast(across, upward).shape, numpy.inf)
    for start, end in zip(points[:-1], points[1:]):
        span_across, span_upward = end[0] - start[0], end[1] - start[1]
        fraction = numpy.clip(((across - start[0]) * span_across + (upward - start[1]) * span_upward)
                              / (span_across ** 2 + span_upward ** 2), 0.0, 1.0)
        nearest = numpy.minimum(nearest, numpy.hypot(across - start[0] - fraction * span_across,
                                                     upward - start[1] - fraction * span_upward))
    return numpy.exp(-(nearest / width) ** 2)


def box_blurred(values, reach):
    padded = numpy.pad(values, ((reach, reach), (0, 0)), mode="edge")
    rows = sum(padded[shift:shift + len(values)] for shift in range(2 * reach + 1)) / (2 * reach + 1)
    ring = rows[:, :-1]
    ring = sum(numpy.roll(ring, shift, axis=1) for shift in range(-reach, reach + 1)) / (2 * reach + 1)
    return numpy.concatenate((ring, ring[:, :1]), axis=1)


def mixed(first, second, amount):
    amount = numpy.asarray(amount)[..., None]
    return first + (numpy.asarray(second) - first) * amount


class HumanHead:

    def __init__(self, origin, scale):
        self.origin = numpy.asarray(origin, dtype=numpy.float64)
        self.scale = scale
        self.columns = 193
        self.front_density = 0.42
        self.crown_rows = 30
        self.row_step = 0.0013
        self.neck_rows = 26
        self.crown_height = 0.24
        self.cap_height = 0.15
        self.cap_power = 2.5
        self.neck_top = -0.025
        self.neck_bottom = -0.115
        self.front_profile = ((-0.115, 0.050), (-0.09, 0.045), (-0.06, 0.042), (-0.03, 0.050), (-0.012, 0.068),
                              (0.002, 0.083), (0.015, 0.089), (0.032, 0.086), (0.05, 0.090), (0.07, 0.090),
                              (0.09, 0.089), (0.12, 0.091), (0.135, 0.096), (0.15, 0.096), (0.24, 0.094))
        self.back_profile = ((-0.115, 0.072), (-0.06, 0.060), (-0.03, 0.060), (0.02, 0.062), (0.05, 0.069),
                             (0.09, 0.085), (0.13, 0.098), (0.16, 0.101), (0.24, 0.100))
        self.width_profile = ((-0.115, 0.076), (-0.09, 0.060), (-0.06, 0.053), (-0.03, 0.052), (-0.012, 0.053),
                              (0.012, 0.055), (0.03, 0.058), (0.05, 0.061), (0.08, 0.067), (0.11, 0.073),
                              (0.135, 0.076), (0.16, 0.079), (0.24, 0.079))
        self.front_falloff = 0.4
        self.mouth_height = 0.05
        self.mouth_half_width = 0.025
        self.upper_lip_height = 0.0078
        self.lower_lip_height = 0.0098
        self.lip_fullness = (0.0040, 0.0052)
        self.eye_place = (0.0318, 0.119)
        self.eyeball_radius = 0.0132
        self.eye_depth_behind_face = 0.004
        self.eye_opening = (0.0122, 0.0046, 0.0036)
        self.eye_tilt = 0.12
        self.lid_thickness = 0.0020
        self.iris_radius = 0.0062
        self.pupil_radius = 0.0026
        self.socket_depth = 0.010
        self.brow_ridge = 0.005
        self.nose_ridge = ((0.066, 0.0), (0.0705, 0.007), (0.075, 0.021), (0.081, 0.0265), (0.087, 0.0245),
                           (0.097, 0.0185), (0.108, 0.0125), (0.118, 0.0065), (0.128, 0.003), (0.138, 0.0))
        self.nose_widths = ((0.066, 0.0085), (0.075, 0.0095), (0.083, 0.0090), (0.095, 0.0072), (0.11, 0.0066),
                            (0.125, 0.0085), (0.138, 0.012))
        self.nose_hook = 0.0
        self.nostril_flare = 0.0085
        self.cheekbone = 0.005
        self.cheek_hollow = 0.004
        self.chin_ball = 0.005
        self.chin_cleft = 0.0
        self.larynx = 0.004
        self.wrinkles = 0.0
        self.brow_curve = ((0.010, 0.1375), (0.022, 0.1415), (0.036, 0.1435), (0.050, 0.1385))
        self.brow_hairs = 110
        self.brow_hair_length = 0.011
        self.brow_thickness = 0.0032
        self.brow_lift = 0.35
        self.teeth_count = 10
        self.tooth_color = (0.86, 0.82, 0.70)
        self.gum_color = (0.45, 0.12, 0.14)
        self.sclera_color = (0.90, 0.87, 0.82)
        self.flush_color = (0.78, 0.45, 0.45)
        self.flush = 0.25
        self.hairline = ((0.0, 0.176), (0.45, 0.190), (0.80, 0.180), (1.10, 0.150), (1.35, 0.125), (1.55, 0.095),
                         (1.75, 0.105), (2.10, 0.055), (2.60, 0.020), (3.1416, 0.012))
        self.widow_peak = 0.0
        self.hair_cap_thickness = 0.010
        self.configure()
        self.skin = numpy.zeros(3)
        self.lip = numpy.zeros(3)
        self.dark = numpy.zeros(3)
        self.azimuth = numpy.zeros(0)
        self.heights = numpy.zeros(0)
        self.seam_row = 0
        self.neck_row = 0
        self.local = numpy.zeros((0, 0, 3))
        self.normals = numpy.zeros((0, 0, 3))
        self.relief = numpy.zeros((0, 0))
        self.eye_depth = 0.0
        self.sample()
        self.sculpt()

    def configure(self):
        pass

    def world(self, points):
        return self.origin + self.scale * numpy.asarray(points, dtype=numpy.float64)

    def make_jaw(self, max_degrees):
        return Jaw(hinge=self.world((0.0, 0.075, 0.0)), lip_front=self.world((0.0, self.mouth_height, 0.092)),
                   half_width=0.07 * self.scale, chin=self.world((0.0, 0.01, 0.088)), max_degrees=max_degrees)

    def sample(self):
        spread = numpy.linspace(-1.0, 1.0, self.columns)
        self.azimuth = math.pi * (self.front_density * spread + (1.0 - self.front_density) * spread ** 3)
        shrink = numpy.linspace(0.0, 0.93, self.crown_rows, endpoint=False)
        crown = self.cap_height + (self.crown_height - self.cap_height) * (1.0 - shrink ** self.cap_power)
        start = self.cap_height + (self.crown_height - self.cap_height) * (1.0 - 0.93 ** self.cap_power)
        face = numpy.linspace(start, self.mouth_height, round((start - self.mouth_height) / self.row_step))
        lower = numpy.linspace(self.mouth_height, self.neck_top,
                               round((self.mouth_height - self.neck_top) / self.row_step))[1:]
        neck = numpy.linspace(self.neck_top, self.neck_bottom, self.neck_rows)[1:]
        self.seam_row = len(crown) + len(face) - 1
        self.neck_row = self.seam_row + len(lower)
        self.heights = numpy.concatenate((crown, face, lower, neck))

    def profile_at(self, profile, heights):
        knots, values = (numpy.array(column) for column in zip(*profile))
        return hermite_profile(knots, values, numpy.asarray(heights, dtype=numpy.float64))

    def cap_factor(self, heights):
        rise = numpy.clip((heights - self.cap_height) / (self.crown_height - self.cap_height), 0.0, 1.0)
        return (1.0 - rise ** self.cap_power) ** (1.0 / self.cap_power)

    def roundness(self, heights):
        return 2.0 + 0.35 * smoothstep((heights - 0.02) / 0.07)

    def plain_front(self, across, height):
        height = numpy.atleast_1d(numpy.asarray(height, dtype=numpy.float64))
        factor = self.cap_factor(height)
        width = self.profile_at(self.width_profile, height) * factor
        front = self.profile_at(self.front_profile, height) * factor
        power = self.roundness(height)
        return front * numpy.clip(1.0 - (numpy.abs(across) / width) ** power, 0.0, None) ** (1.0 / power)

    def plain_surface(self):
        height = self.heights[:, None]
        factor = self.cap_factor(height)
        width = self.profile_at(self.width_profile, self.heights)[:, None] * factor
        front = self.profile_at(self.front_profile, self.heights)[:, None] * factor
        back = self.profile_at(self.back_profile, self.heights)[:, None] * factor
        sine, cosine = numpy.sin(self.azimuth)[None, :], numpy.cos(self.azimuth)[None, :]
        power = 2.0 / self.roundness(height)
        across = width * numpy.sign(sine) * numpy.abs(sine) ** power
        depth = numpy.where(cosine > 0.0, front, back) * numpy.sign(cosine) * numpy.abs(cosine) ** power
        return across, numpy.broadcast_to(height, across.shape), depth

    def lip_shapes(self, distance, height):
        fraction = numpy.clip(1.0 - (distance / self.mouth_half_width) ** 2, 0.0, 1.0)
        cupid = 1.0 - 0.20 * numpy.exp(-(distance / 0.0032) ** 2)
        upper_height = numpy.maximum(self.upper_lip_height * fraction ** 0.7 * cupid, 1e-4)
        lower_height = numpy.maximum(self.lower_lip_height * fraction ** 0.6, 1e-4)
        above = (height - self.mouth_height) / upper_height
        below = (self.mouth_height - height) / lower_height
        inside_upper = (above >= 0.0) & (above < 1.0) & (fraction > 0.0)
        inside_lower = (below > 0.0) & (below < 1.0) & (fraction > 0.0)
        bulge_upper = numpy.where(inside_upper, numpy.sin(math.pi * numpy.clip(above, 0.0, 1.0) ** 0.7), 0.0)
        bulge_lower = numpy.where(inside_lower, numpy.sin(math.pi * numpy.clip(below, 0.0, 1.0) ** 0.8), 0.0)
        bulge = (self.lip_fullness[0] * bulge_upper + self.lip_fullness[1] * bulge_lower) * fraction ** 0.4
        color = numpy.where(inside_upper, smoothstep((1.0 - above) / 0.25), 0.0)
        color = numpy.where(inside_lower, smoothstep((1.0 - below) / 0.3), color)
        return bulge, color * smoothstep(fraction / 0.15)

    def nose(self, distance, height):
        ridge = numpy.interp(height, *zip(*self.nose_ridge))
        ridge = ridge + self.nose_hook * numpy.exp(-((height - 0.104) / 0.009) ** 2)
        width = numpy.interp(height, *zip(*self.nose_widths))
        bridge = ridge * numpy.exp(-(distance / width) ** 2.4)
        wing = self.nostril_flare * bell(distance, height, (0.0128, 0.0765), (0.0048, 0.0058))
        nostril = bell(distance, height, (0.0066, 0.0712), (0.0032, 0.0021))
        return numpy.maximum(bridge, wing) + 0.35 * numpy.minimum(bridge, wing) - 0.007 * nostril, nostril

    def aging(self, distance, height):
        forehead = (numpy.sin((height - 0.150) * 2.0 * math.pi / 0.0095 + 1.2 * numpy.sin(distance * 90.0))
                    * bell(distance, height, (0.0, 0.166), (0.045, 0.016)))
        crow_feet = sum(groove_along(distance, height, ((0.047, 0.118), (0.061, end)), 0.0012)
                        for end in (0.128, 0.120, 0.111))
        frown = groove_along(distance, height, ((0.0055, 0.129), (0.0065, 0.143)), 0.0013)
        bags = groove_along(distance, height, ((0.021, 0.110), (0.031, 0.1055), (0.043, 0.109)), 0.0017)
        cheek = groove_along(distance, height, ((0.040, 0.092), (0.047, 0.070), (0.045, 0.048)), 0.0020)
        return self.wrinkles * (0.0007 * forehead - 0.0009 * crow_feet - 0.0014 * frown - 0.0015 * bags
                                - 0.0012 * cheek)

    def eye_offsets(self, distance, height):
        across = distance - self.eye_place[0]
        return across, height - self.eye_place[1] - self.eye_tilt * across

    def lid_edges(self, across):
        half_width, upper, lower = self.eye_opening
        reach = numpy.clip(numpy.abs(across) / half_width, 0.0, 1.0)
        return upper * (1.0 - reach ** 2.3), -lower * (1.0 - reach ** 2.0)

    def sculpt(self):
        across, height, depth = self.plain_surface()
        distance = numpy.abs(across)
        front = smoothstep(numpy.cos(self.azimuth)[None, :] / self.front_falloff)
        lips, lip_color = self.lip_shapes(distance, height)
        nose, nostril = self.nose(distance, height)
        relief = nose + lips + self.aging(distance, height)
        relief = relief + self.brow_ridge * bell(distance, height, (0.029, 0.134), (0.019, 0.0065))
        relief = relief + 0.5 * self.brow_ridge * bell(distance, height, (0.0, 0.132), (0.010, 0.008))
        relief = relief - self.socket_depth * bell(distance, height, self.eye_place, (0.018, 0.0115))
        relief = relief - 0.006 * bell(distance, height, (0.0195, 0.1185), (0.0055, 0.0075))
        relief = relief + self.cheekbone * bell(distance, height, (0.049, 0.099), (0.016, 0.011))
        relief = relief - self.cheek_hollow * bell(distance, height, (0.043, 0.066), (0.013, 0.018))
        relief = relief - (0.0012 + 0.0016 * self.wrinkles) * groove_along(
            distance, height, ((0.0165, 0.080), (0.025, 0.066), (0.031, 0.050)), 0.0030)
        relief = relief - 0.0016 * bell(distance, height, (0.0, 0.0625), (0.0030, 0.0050))
        relief = relief + 0.0011 * bell(distance, height, (0.0055, 0.0615), (0.0022, 0.0055))
        relief = relief - 0.0035 * bell(distance, height, (0.0, 0.033), (0.015, 0.0045))
        relief = relief - 0.0020 * bell(distance, height, (self.mouth_half_width + 0.001, self.mouth_height),
                                        (0.0035, 0.0040))
        relief = relief + self.chin_ball * bell(distance, height, (0.0, 0.016), (0.014, 0.010))
        relief = relief - self.chin_cleft * bell(distance, height, (0.0, 0.014), (0.0022, 0.0075))
        relief = relief + self.larynx * bell(distance, height, (0.0, -0.052), (0.008, 0.012))
        relief = relief + 0.0030 * groove_along(distance, height, ((0.040, -0.030), (0.012, -0.108)), 0.0065)
        relief = relief * front
        self.eye_depth = (float(self.plain_front(*self.eye_place)[0]) - self.eye_depth_behind_face
                          - self.eyeball_radius)
        opened = numpy.zeros(depth.shape, dtype=bool)
        eye_across, eye_upward = self.eye_offsets(distance, height)
        radius_squared = eye_across ** 2 + (height - self.eye_place[1]) ** 2
        lid_radius = self.eyeball_radius + self.lid_thickness
        lid = self.eye_depth + numpy.sqrt(numpy.clip(lid_radius ** 2 - radius_squared, 0.0, None))
        crease = 0.0016 * numpy.exp(-((eye_upward - self.lid_edges(eye_across)[0] - 0.0042) / 0.0011) ** 2)
        near_eye = (radius_squared < lid_radius ** 2) & (front > 0.0)
        surface = numpy.where(near_eye, numpy.maximum(depth + relief, lid - crease), depth + relief)
        upper, lower = self.lid_edges(eye_across)
        opened |= near_eye & (numpy.abs(eye_across) < self.eye_opening[0]) & (eye_upward < upper) & (
                eye_upward > lower)
        eyeball = self.eye_depth + numpy.sqrt(numpy.clip(self.eyeball_radius ** 2 - radius_squared, 0.0, None))
        surface = numpy.where(opened, eyeball - 0.005, surface)
        self.relief = surface - depth
        self.local = numpy.stack((across, height, surface), axis=-1)
        inside = numpy.stack((numpy.zeros_like(across), height, numpy.zeros_like(across)), axis=-1)
        normals = surface_normals(self.local, inside, True)
        self.normals = unit_or_fallback(normals, numpy.array((0.0, 1.0, 0.0)))
        self.masks = {"lip": lip_color, "nostril": nostril * front, "opened": opened, "front": front}

    def painted(self):
        across, height = self.local[..., 0], self.local[..., 1]
        distance = numpy.abs(across)
        front = self.masks["front"]
        colors = numpy.asarray(self.skin) * mottling(self.world(self.local) * 1.7, 0.035)[..., None]
        flush = (bell(distance, height, (0.040, 0.085), (0.020, 0.016))
                 + bell(distance, height, (0.0, 0.080), (0.011, 0.010))
                 + 0.6 * bell(distance, height, (0.0, 0.014), (0.012, 0.010))) * front
        colors = mixed(colors, self.flush_color, numpy.clip(flush, 0.0, 1.0) * self.flush)
        shadow = bell(distance, height, (self.eye_place[0], self.eye_place[1] - 0.002), (0.017, 0.011)) * front
        colors = colors * (1.0 - (0.18 + 0.14 * self.wrinkles) * shadow)[..., None]
        colors = mixed(colors, self.lip, self.masks["lip"] * front)
        cavity = box_blurred(self.relief, 4) - self.relief
        broad = box_blurred(self.relief, 9) - self.relief
        occlusion = numpy.clip(cavity / 0.0025, -0.25, 1.0) * 0.30 + numpy.clip(broad / 0.006, -0.2, 1.0) * 0.22
        colors = colors * (1.0 - occlusion * front)[..., None]
        colors = mixed(colors, self.dark, numpy.clip(self.masks["nostril"] * 1.2, 0.0, 1.0))
        return numpy.where(self.masks["opened"][..., None], numpy.asarray(self.dark), numpy.clip(colors, 0.0, 1.0))

    def mouth_mask(self, across):
        return smoothstep((self.mouth_half_width - numpy.abs(across)) / (0.45 * self.mouth_half_width))

    def jaw_weights(self, rows, below):
        across, height, depth = numpy.moveaxis(self.local[rows], -1, 0)
        cheek = smoothstep((self.mouth_height - height) / 0.03 + 0.5)
        ahead = smoothstep((depth - 0.005) / 0.045)
        opening = self.mouth_mask(across) * (depth > 0.0)
        if below:
            return (cheek + (1.0 - cheek) * opening) * ahead * smoothstep((height - self.neck_top) / 0.035)
        return cheek * ahead * (1.0 - opening)

    def lip_lining(self, below):
        seam = self.local[self.seam_row]
        opening = self.mouth_mask(seam[:, 0]) * (seam[:, 2] > 0.0)
        turn = -1.0 if below else 1.0
        rows = [seam + opening[:, None] * numpy.array((0.0, turn * rise, -depth))
                for depth, rise in ((0.0, 0.0), (0.0025, 0.0004), (0.006, 0.0016), (0.010, 0.0040))]
        lining = numpy.stack(rows)
        normals = numpy.broadcast_to(normalized((0.0, -turn, 0.45)), lining.shape)
        fade = numpy.linspace(0.75, 0.30, len(rows))[:, None, None]
        colors = numpy.broadcast_to(numpy.asarray(self.lip) * fade, lining.shape)
        weights = self.jaw_weights(slice(self.seam_row, self.seam_row + 1), below)
        return lining, normals, colors, numpy.repeat(weights, len(rows), axis=0)

    def add_rows(self, mesh, colors, rows, group, weights=None):
        mesh.bone_group = group
        mesh.next_weights = weights
        mesh.add_grid(self.world(self.local[rows]), self.normals[rows], colors[rows])

    def build(self, sculptor, skin, lip, dark):
        mesh = sculptor.mesh
        self.skin, self.lip, self.dark = skin, lip, dark
        colors = self.painted()
        still = int(numpy.searchsorted(-self.heights[:self.seam_row], -(self.mouth_height + 0.016)))
        upper, lower = slice(still, self.seam_row + 1), slice(self.seam_row, self.neck_row + 1)
        neck = slice(self.neck_row, len(self.heights))
        self.add_rows(mesh, colors, slice(0, still + 1), ("head",))
        self.add_rows(mesh, colors, upper, ("jaw",), self.jaw_weights(upper, False))
        self.add_rows(mesh, colors, lower, ("jaw",), self.jaw_weights(lower, True))
        fall = (self.heights[neck] - self.neck_bottom) / (self.neck_top - self.neck_bottom)
        self.add_rows(mesh, colors, neck, ("head",),
                      numpy.broadcast_to(smoothstep(fall)[:, None], (len(fall), self.columns)))
        for below in (False, True):
            grid, normals, lining_colors, weights = self.lip_lining(below)
            mesh.bone_group = ("jaw",)
            mesh.next_weights = weights
            mesh.add_grid(self.world(grid), normals, lining_colors)
        self.build_mouth(sculptor)
        for side in (1.0, -1.0):
            self.build_lids(sculptor, side)
        mesh.bone_group = ("head",)

    def seam_depth(self, across):
        seam = self.local[self.seam_row]
        ahead = seam[:, 2] > 0.0
        return numpy.interp(across, seam[ahead, 0], seam[ahead, 2])

    def build_mouth(self, sculptor):
        mesh = sculptor.mesh
        mouth_front = float(self.seam_depth(0.0))
        polar, around = numpy.meshgrid(numpy.linspace(0.0, math.pi, 16), numpy.linspace(0.0, 2.0 * math.pi, 29),
                                       indexing="ij")
        direction = numpy.stack((numpy.sin(polar) * numpy.sin(around), numpy.cos(polar),
                                 numpy.sin(polar) * numpy.cos(around)), axis=-1)
        cavity = numpy.array((0.0, self.mouth_height, mouth_front - 0.042)) + direction * (0.027, 0.015, 0.026)
        mesh.bone_group = ("jaw",)
        mesh.next_weights = smoothstep((self.mouth_height - cavity[..., 1]) / 0.024 + 0.5)
        mesh.add_grid(self.world(cavity), direction, numpy.asarray(self.gum_color) * 0.35)
        for below, bone in ((False, "head"), (True, "jaw")):
            mesh.bone_group = (bone,)
            self.build_teeth(sculptor, mouth_front, below)
        mesh.bone_group = ("jaw",)
        sculptor.ellipsoid(self.world((0.0, self.mouth_height - 0.008, mouth_front - 0.030)), (0.0, 0.05, 1.0),
                           0.018 * self.scale, 0.013 * self.scale, 0.004 * self.scale, (0.62, 0.24, 0.26),
                           up_hint=(0.0, 1.0, 0.0), mottle=0.06)

    def dental_arc(self, mouth_front, angle, inset):
        return numpy.array(((0.0215 - inset) * math.sin(angle), 0.0,
                            mouth_front - 0.034 + (0.027 - inset) * math.cos(angle)))

    def build_teeth(self, sculptor, mouth_front, below):
        turn = -1.0 if below else 1.0
        gum = [self.world(self.dental_arc(mouth_front, angle, 0.0005)
                          + (0.0, self.mouth_height + turn * 0.0085, 0.0))
               for angle in numpy.linspace(-1.25, 1.25, 30)]
        thickness = numpy.full(len(gum), 0.0030 * self.scale)
        sculptor.sweep(gum, thickness, thickness, self.gum_color, up_hint=(0.0, 1.0, 0.0), segments=10, mottle=0.04)
        for angle in numpy.linspace(-1.1, 1.1, self.teeth_count):
            size = 0.9 if below else 1.0 + 0.12 * math.cos(angle * 2.0)
            center = self.dental_arc(mouth_front, angle, 0.0) + (0.0, self.mouth_height + turn * 0.0045, 0.0)
            sculptor.ellipsoid(self.world(center), (0.0, 1.0, 0.0), 0.0052 * size * self.scale, 0.0026 * self.scale,
                               0.0017 * self.scale, self.tooth_color,
                               up_hint=(math.sin(angle), 0.0, math.cos(angle)), rings=9, segments=12, mottle=0.03)

    def build_fangs(self, sculptor, length, color):
        mesh = sculptor.mesh
        for side in (1.0, -1.0):
            across = side * 0.0125
            mesh.bone_group = ("head",)
            base = self.world((across, self.mouth_height + 0.003, self.seam_depth(across) - 0.001))
            sculptor.spike(base, (0.0, -1.0, 0.16), length * self.scale, 0.0029 * self.scale, color,
                           curl=(0.0, 0.0, 0.06), rings=14, segments=14)
            mesh.bone_group = ("jaw",)
            across = side * 0.0155
            base = self.world((across, self.mouth_height - 0.005, self.seam_depth(across) - 0.007))
            sculptor.spike(base, (0.0, 1.0, 0.0), 0.5 * length * self.scale, 0.0022 * self.scale, color, rings=10,
                           segments=12)

    def eye_center(self, side):
        return numpy.array((side * self.eye_place[0], self.eye_place[1], self.eye_depth))

    def on_eyeball(self, side, across, upward, radius):
        upward = upward + self.eye_tilt * across
        depth = numpy.sqrt(numpy.clip(radius ** 2 - across ** 2 - upward ** 2, 0.0, None))
        offset = numpy.stack((side * across, upward, depth), axis=-1)
        return self.world(self.eye_center(side) + offset)

    def build_lids(self, sculptor, side):
        sculptor.mesh.bone_group = ("head",)
        across = numpy.linspace(-self.eye_opening[0], self.eye_opening[0], 40)
        upper, lower = self.lid_edges(across)
        fade = numpy.sin(numpy.linspace(0.12, math.pi - 0.12, len(across))) ** 0.5
        for edge, thickness, color in ((upper, 0.00115, numpy.asarray(self.dark) * 1.1),
                                       (lower, 0.00095, numpy.asarray(self.skin) * 0.62)):
            centers = self.on_eyeball(side, across, edge, self.eyeball_radius + 0.0011)
            radii = thickness * fade * self.scale
            sculptor.sweep(centers, radii, radii, color, up_hint=(0.0, 0.0, 1.0), segments=8, cap_start=True,
                           cap_end=True, mottle=0.0)
        for place in numpy.linspace(-0.85, 0.92, 22) * self.eye_opening[0]:
            root = self.on_eyeball(side, place, self.lid_edges(place)[0], self.eyeball_radius + 0.0014)
            lean = place / self.eye_opening[0]
            tip = root + self.scale * numpy.array((side * 0.0030 * lean, 0.0022, 0.0040))
            middle = (root + tip) / 2.0 - (0.0, 0.0010 * self.scale, 0.0)
            centers = catmull_rom((root, middle, tip), 6)
            radii = numpy.linspace(0.00032, 0.00006, 6) * self.scale
            sculptor.sweep(centers, radii, radii, self.dark, up_hint=(1.0, 0.0, 0.0), segments=4, mottle=0.0)
        inner = self.on_eyeball(side, -0.92 * self.eye_opening[0], 0.0, self.eyeball_radius - 0.0002)
        sculptor.ellipsoid(inner, (0.0, 1.0, 0.0), 0.0016 * self.scale, 0.0014 * self.scale, 0.0014 * self.scale,
                           self.flush_color, rings=8, segments=10, mottle=0.0)

    def eyeball_patch(self, mesh, side, reach_from, reach_to, radius, rows, color_at):
        gaze = normalized((side * 0.04, -0.03, 1.0))
        sideways = normalized(numpy.cross((0.0, 1.0, 0.0), gaze))
        upward = numpy.cross(gaze, sideways)
        polar, around = numpy.meshgrid(numpy.linspace(reach_from, reach_to, rows),
                                       numpy.linspace(0.0, 2.0 * math.pi, 49), indexing="ij")
        direction = (numpy.cos(polar)[..., None] * gaze
                     + (numpy.sin(polar) * numpy.sin(around))[..., None] * sideways
                     + (numpy.sin(polar) * numpy.cos(around))[..., None] * upward)
        mesh.add_grid(self.world(self.eye_center(side) + radius * direction), direction, color_at(polar, around))

    def iris_angle(self):
        return math.asin(self.iris_radius / self.eyeball_radius)

    def pupil_angle(self):
        return math.asin(self.pupil_radius / self.eyeball_radius)

    def build_eyeballs(self, mesh):
        iris, pupil = self.iris_angle(), self.pupil_angle()
        white = numpy.asarray(self.sclera_color)

        def sclera(polar, around):
            veins = numpy.clip(numpy.sin(around * 13.0 + 3.0 * numpy.sin(polar * 9.0)) - 0.75, 0.0, 1.0) * 1.6
            colors = mixed(numpy.broadcast_to(white, (*polar.shape, 3)), (0.75, 0.25, 0.25),
                           veins * smoothstep((polar - iris) / 0.5))
            limbus = 1.0 - 0.6 * numpy.exp(-((polar - iris) / 0.05) ** 2)
            lid_shadow = 1.0 - 0.35 * smoothstep(numpy.sin(polar) * numpy.cos(around) / 0.35)
            return colors * (limbus * lid_shadow)[..., None]

        for side in (1.0, -1.0):
            self.eyeball_patch(mesh, side, iris * 0.96, 1.75, self.eyeball_radius, 26, sclera)
            self.eyeball_patch(mesh, side, 0.0, pupil, self.eyeball_radius + 0.0002, 6,
                               lambda polar, around: numpy.array((0.015, 0.01, 0.015)))
            gleam = self.world(self.eye_center(side) + normalized((0.16, 0.20, 1.0)) * (self.eyeball_radius + 0.0002))
            self.gleam(mesh, gleam)

    def gleam(self, mesh, center):
        around = numpy.linspace(0.0, 2.0 * math.pi, 13)[None, :]
        reach = numpy.linspace(0.0, 0.0010 * self.scale, 4)[:, None]
        disc = center + numpy.stack((reach * numpy.sin(around), reach * numpy.cos(around),
                                     numpy.zeros((len(reach), around.shape[1]))), axis=-1)
        mesh.add_grid(disc, numpy.broadcast_to((0.0, 0.0, 1.0), disc.shape), (1.0, 1.0, 1.0))

    def build_irises(self, mesh, color):
        iris, pupil = self.iris_angle(), self.pupil_angle()

        def fibers(polar, around):
            outward = (polar - pupil) / (iris - pupil)
            strands = 0.80 + 0.20 * numpy.sin(around * 23.0 + 2.0 * numpy.sin(outward * 5.0 + around * 5.0))
            ring = (1.0 - 0.65 * smoothstep((outward - 0.72) / 0.28)) * (0.65 + 0.35 * smoothstep(outward / 0.25))
            return numpy.asarray(color) * (strands * ring)[..., None]

        for side in (1.0, -1.0):
            self.eyeball_patch(mesh, side, pupil * 0.9, iris, self.eyeball_radius + 0.0001, 14, fibers)

    def nearest_surface(self, across, height):
        row = int(numpy.abs(self.heights - height).argmin())
        ahead = numpy.nonzero(self.local[row, :, 2] > 0.0)[0]
        column = ahead[numpy.abs(self.local[row, ahead, 0] - across).argmin()]
        return self.local[row, column], self.normals[row, column]

    def build_brows(self, sculptor, generator, colors):
        sculptor.mesh.bone_group = ("head",)
        curve = catmull_rom([(across, height, 0.0) for across, height in self.brow_curve], 60)
        for side in (1.0, -1.0):
            for along in numpy.linspace(0.0, 1.0, self.brow_hairs):
                across, height, _ = curve[int(along * (len(curve) - 1))]
                spread = self.brow_thickness * (1.0 - 0.65 * along)
                root, normal = self.nearest_surface(side * across, height + generator.uniform(-spread, spread))
                climb = self.brow_lift * (1.0 - 1.6 * along) + generator.normal(0.0, 0.12)
                heading = normalized((side, climb, 0.0))
                heading = normalized(heading - normal * (heading @ normal))
                length = self.brow_hair_length * generator.uniform(0.7, 1.15) * (1.0 - 0.35 * along)
                points = (root - normal * 0.0005, root + heading * length * 0.5 + normal * 0.0016,
                          root + heading * length + normal * 0.0010)
                centers = catmull_rom(self.world(points), 6)
                radii = numpy.linspace(0.00065, 0.00012, 6) * self.scale
                shade = numpy.asarray(colors[generator.integers(len(colors))]) * generator.uniform(0.85, 1.15)
                sculptor.sweep(centers, radii, radii, shade, up_hint=tuple(normal), segments=4, mottle=0.0)

    def hairline_heights(self):
        around = numpy.abs(self.azimuth)
        line = hermite_profile(*(numpy.array(column) for column in zip(*self.hairline)), around)
        return line - self.widow_peak * numpy.exp(-(around / 0.16) ** 2)

    def hair_offset(self):
        rise = self.heights[:, None] - self.hairline_heights()[None, :]
        return self.hair_cap_thickness * smoothstep(rise / 0.03) - 0.0022 * (1.0 - smoothstep((rise + 0.004) / 0.008))

    def build_hair_cap(self, sculptor, color):
        rows = slice(0, int(numpy.searchsorted(-self.heights, 0.005)))
        grid = (self.local + self.normals * self.hair_offset()[..., None])[rows]
        inside = grid * (0.0, 1.0, 0.0)
        normals = unit_or_fallback(surface_normals(grid, inside, True), numpy.array((0.0, 1.0, 0.0)))
        sculptor.mesh.bone_group = ("head",)
        sculptor.mesh.add_grid(self.world(grid), normals,
                               numpy.asarray(color) * mottling(self.world(grid) * 3.0, 0.08)[..., None])

    def scalp_radii(self, directions, center):
        rows = slice(0, int(numpy.searchsorted(-self.heights, 0.01)), 2)
        lifted = (self.local + self.normals * numpy.maximum(self.hair_offset(), 0.0)[..., None])[rows, ::2]
        offsets = lifted.reshape(-1, 3) - center
        distances = numpy.linalg.norm(offsets, axis=1)
        closeness = directions @ (offsets / distances[:, None]).T
        shares = numpy.exp((closeness - closeness.max(axis=1, keepdims=True)) * 2500.0)
        return shares @ distances / shares.sum(axis=1)

    def build_combed_hair(self, sculptor, generator, colors, count):
        sculptor.mesh.bone_group = ("head",)
        center = numpy.array((0.0, 0.130, -0.005))
        steps = 18
        for around in generator.uniform(-1.95, 1.95, count):
            column = int(numpy.abs(self.azimuth - around).argmin())
            line = self.hairline_heights()[column] + 0.001
            row = int(numpy.abs(self.heights - line).argmin())
            start = normalized(self.local[row, column] - center)
            finish_angle = math.pi - 0.95 * around / 1.95 + generator.normal(0.0, 0.05)
            finish = normalized((math.sin(finish_angle), generator.uniform(-1.15, -0.55), math.cos(finish_angle)))
            crown = normalized((0.8 * math.sin(around), 1.0 - 0.85 * abs(around) / 1.95, -0.25))
            directions = normalized(catmull_rom((start, normalized(start + crown), crown,
                                                 normalized(crown + finish + (0.0, 0.0, -0.6)), finish), steps))
            lift = 0.0004 + 0.0022 * numpy.sin(math.pi * numpy.linspace(0.0, 1.0, steps)) * generator.uniform(0.2, 1.0)
            reach = self.scalp_radii(directions, center) + lift
            centers = self.world(center + directions * reach[:, None])
            radii = numpy.linspace(0.0021, 0.0007, steps) * self.scale
            radii[0] *= 0.5
            shade = numpy.asarray(colors[generator.integers(len(colors))]) * generator.uniform(0.8, 1.2)
            sculptor.sweep(centers, radii * 0.8, radii * 1.5, shade, up_hint=tuple(numpy.cross(start, crown)),
                           segments=6, mottle=0.03)

    def skin_spots(self, generator, count, region):
        across, height = self.local[..., 0], self.local[..., 1]
        rows, columns = numpy.nonzero(region(across, height, self.azimuth[None, :]) & (self.masks["lip"] < 0.05))
        area = numpy.maximum(numpy.gradient(self.azimuth)[columns], 1e-6)
        chosen = generator.choice(len(rows), count, replace=len(rows) < count, p=area / area.sum())
        for row, column in zip(rows[chosen], columns[chosen]):
            yield self.world(self.local[row, column]), self.normals[row, column]


class ElderHead(HumanHead):

    def configure(self):
        self.columns = 161
        self.row_step = 0.0015
        self.wrinkles = 1.0
        self.nose_hook = 0.0045
        self.cheekbone = 0.0065
        self.cheek_hollow = 0.0075
        self.brow_ridge = 0.0065
        self.eye_opening = (0.0120, 0.0042, 0.0034)
        self.iris_radius = 0.0068
        self.pupil_radius = 0.0018
        self.sclera_color = (0.82, 0.66, 0.86)
        self.flush_color = (0.66, 0.40, 0.46)
        self.flush = 0.35
        self.brow_hairs = 120
        self.brow_hair_length = 0.017
        self.brow_thickness = 0.0046


class CountHead(HumanHead):

    def configure(self):
        self.wrinkles = 0.40
        self.nose_hook = 0.0030
        self.cheekbone = 0.0070
        self.cheek_hollow = 0.0065
        self.brow_ridge = 0.0062
        self.chin_ball = 0.0070
        self.chin_cleft = 0.0014
        self.widow_peak = 0.016
        self.brow_curve = ((0.009, 0.1335), (0.022, 0.1395), (0.038, 0.1465), (0.052, 0.1470))
        self.flush_color = (0.62, 0.48, 0.62)
        self.flush = 0.22
        self.gum_color = (0.42, 0.06, 0.10)


class YoungCountHead(CountHead):

    def configure(self):
        super().configure()
        self.wrinkles = 0.0
        self.nose_hook = 0.0008
        self.cheek_hollow = 0.0045
        self.cheekbone = 0.0060
        self.brow_ridge = 0.0045
        self.chin_ball = 0.0055
        self.chin_cleft = 0.0
        self.eye_opening = (0.0124, 0.0053, 0.0038)
        self.iris_radius = 0.0066
        self.lip_fullness = (0.0044, 0.0060)
        self.widow_peak = 0.010
        self.brow_thickness = 0.0026
        self.width_profile = ((-0.115, 0.074), (-0.09, 0.057), (-0.06, 0.049), (-0.03, 0.048), (-0.012, 0.049),
                              (0.012, 0.050), (0.03, 0.053), (0.05, 0.057), (0.08, 0.065), (0.11, 0.072),
                              (0.135, 0.075), (0.16, 0.078), (0.24, 0.078))
