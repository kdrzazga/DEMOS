import math

from demos.homm.mesh import Mesh


class Dragon:
    def __init__(self):
        self.scales = (0.74, 0.16, 0.11)
        self.dark_scales = (0.46, 0.08, 0.08)
        self.belly = (0.90, 0.56, 0.30)
        self.membrane = (0.88, 0.34, 0.16)
        self.horn = (0.93, 0.84, 0.66)
        self.eye = (1.0, 0.86, 0.22)
        self.scale = 1.35
        self.path_center = (0.0, -14.0)
        self.path_radii = (30.0, 27.0)
        self.cruise_height = 27.0
        self.height_swing = 2.5
        self.angular_speed = 0.24
        self.bank = 0.35
        self.flap_speed = 4.2
        self.neck_segments = 4
        self.tail_segments = 9
        self.segment_length = 0.55
        self.inner_span = 2.6
        self.angle = 0.0
        self.time = 0.0
        self.body = Mesh()
        self.head = Mesh()
        self.jaw = Mesh()
        self.neck = [Mesh() for _ in range(self.neck_segments)]
        self.tail = [Mesh() for _ in range(self.tail_segments)]
        self.inner_wings = {side: Mesh() for side in (-1, 1)}
        self.outer_wings = {side: Mesh() for side in (-1, 1)}
        self._build_body()
        self._build_head()
        self._build_neck()
        self._build_tail()
        for side in (-1, 1):
            self._build_inner_wing(self.inner_wings[side], side)
            self._build_outer_wing(self.outer_wings[side], side)

    def _build_body(self):
        self.body.ball(0, 0, 0, 0.62, 0.60, 1.45, self.scales, 10, 8)
        self.body.ball(0, -0.14, 0.05, 0.50, 0.53, 1.25, self.belly, 10, 8)
        for i in range(6):
            self._spike(self.body, 0.50, 0.9 - i * 0.36, 0.34)
        for side in (-1, 1):
            with self.body.placed(side * 0.42, -0.25, -0.65, pitch=1.0):
                self.body.ball(0, -0.2, 0, 0.2, 0.42, 0.26, self.scales, 8, 5)
                self.body.frustum(0, -1.0, 0, 0.08, 0.15, 0.6, self.dark_scales, 6)
                self._claws(self.body, -1.0)
            with self.body.placed(side * 0.40, -0.3, 0.75, pitch=0.7):
                self.body.frustum(0, -0.7, 0, 0.07, 0.15, 0.7, self.dark_scales, 6)
                self._claws(self.body, -0.7)

    def _claws(self, mesh, y):
        for x in (-0.08, 0, 0.08):
            mesh.frustum(x, y - 0.2, 0.04, 0.005, 0.045, 0.24, self.horn, 5)

    def _spike(self, mesh, y, z, height):
        mesh.frustum(0, y, z, 0.13, 0.01, height, self.dark_scales, 4)

    def _build_neck(self):
        for i, mesh in enumerate(self.neck):
            near, far = 0.40 - i * 0.05, 0.35 - i * 0.05
            with mesh.placed(pitch=math.pi / 2):
                mesh.frustum(0, -0.06, 0, near, far, self.segment_length + 0.12, self.scales, 8)
            mesh.box(0, -near * 0.98, self.segment_length / 2, near * 0.9, 0.12, self.segment_length, self.belly)
            self._spike(mesh, near * 0.8, self.segment_length / 2, 0.28)

    def _build_head(self):
        self.head.ball(0, 0.05, 0.22, 0.28, 0.25, 0.40, self.scales, 8, 6)
        with self.head.placed(0, 0.02, 0.40, pitch=math.pi / 2):
            self.head.frustum(0, 0, 0, 0.23, 0.13, 0.65, self.scales, 6)
        for side in (-1, 1):
            self.head.ball(side * 0.21, 0.14, 0.42, 0.06, 0.07, 0.08, self.eye, 6, 4)
            self.head.ball(side * 0.07, 0.13, 1.0, 0.035, 0.035, 0.04, self.dark_scales, 6, 4)
            with self.head.placed(side * 0.15, 0.18, 0.02, pitch=-1.1):
                self.head.frustum(0, 0, 0, 0.08, 0.01, 0.65, self.horn, 6)
            for z in (0.62, 0.78, 0.94):
                self.head.frustum(side * 0.11, -0.2, z, 0.005, 0.03, 0.12, self.horn, 4)
        self.jaw.box(0, -0.06, 0.38, 0.22, 0.08, 0.72, self.dark_scales)

    def _build_tail(self):
        for i, mesh in enumerate(self.tail):
            near = 0.40 * (1 - i / self.tail_segments) + 0.04
            far = 0.40 * (1 - (i + 1) / self.tail_segments) + 0.04
            with mesh.placed(pitch=-math.pi / 2):
                mesh.frustum(0, -0.06, 0, near, far, self.segment_length + 0.12, self.scales, 8)
            self._spike(mesh, near * 0.8, -self.segment_length / 2, 0.12 + near * 0.4)
        end = -self.segment_length
        self.tail[-1].solid([(0, 0, end + 0.1), (0.36, 0, end - 0.3), (0, 0, end - 0.9), (-0.36, 0, end - 0.3),
                             (0, 0.08, end - 0.3), (0, -0.08, end - 0.3)],
                            [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0),
                             (5, 0, 1), (5, 1, 2), (5, 2, 3), (5, 3, 0)], self.dark_scales)

    def _bone(self, mesh, start, end, thickness):
        dx, dz = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dz)
        with mesh.placed(start[0], 0, start[1], math.atan2(dx, dz)):
            mesh.box(0, -thickness / 2, length / 2, thickness, thickness, length, self.dark_scales)

    def _membrane_fan(self, mesh, side, outline):
        points = [(side * x, 0, z) for x, z in outline]
        mesh.solid(points, [(0, i, i + 1) for i in range(1, len(points) - 1)], self.membrane)

    def _build_inner_wing(self, mesh, side):
        self._membrane_fan(mesh, side, [(0, 0.7), (self.inner_span, 1.1), (self.inner_span, -1.3),
                                        (1.3, -0.8), (0, -1.0)])
        self._bone(mesh, (0, 0.7), (side * self.inner_span, 1.1), 0.17)

    def _build_outer_wing(self, mesh, side):
        wrist = (0, 1.1)
        fingers = [(3.6, -0.5), (2.1, -1.5), (0, -1.3)]
        self._membrane_fan(mesh, side, [wrist, fingers[0], (2.5, -0.7), fingers[1], (1.0, -0.95), fingers[2]])
        for x, z in fingers:
            self._bone(mesh, wrist, (side * x, z), 0.09)
        with mesh.placed(0, 0, wrist[1], pitch=math.pi / 2):
            mesh.frustum(0, 0, 0, 0.07, 0.01, 0.4, self.horn, 5)

    def update(self, dt):
        self.time += dt
        self.angle += self.angular_speed * dt

    def placement(self):
        radius_x, radius_z = self.path_radii
        x = self.path_center[0] + radius_x * math.sin(self.angle)
        z = self.path_center[1] + radius_z * math.cos(self.angle)
        heave = 0.18 * math.cos(self.time * self.flap_speed)
        y = self.cruise_height + self.height_swing * math.sin(self.angle * 2) + heave
        yaw = math.atan2(radius_x * math.cos(self.angle), -radius_z * math.sin(self.angle))
        climb = 2 * self.height_swing * math.cos(self.angle * 2)
        return dict(x=x, y=y, z=z, yaw=yaw, pitch=-math.atan2(climb, max(self.path_radii)),
                    roll=-self.bank, scale=self.scale)

    def parts(self, place):
        with place(**self.placement()):
            yield self.body
            yield from self._wing_parts(place)
            with place(0, 0.12, 1.05):
                yield from self._neck_parts(place, 0)
            with place(0, 0.05, -1.15):
                yield from self._tail_parts(place, 0)

    def _wing_parts(self, place):
        beat = self.time * self.flap_speed
        shoulder = 0.15 + 0.55 * math.sin(beat)
        wrist = -0.15 + 0.45 * math.sin(beat - 1.0)
        for side in (-1, 1):
            with place(side * 0.35, 0.35, 0.1, roll=side * shoulder):
                yield self.inner_wings[side]
                with place(side * self.inner_span, 0, 0, roll=side * wrist):
                    yield self.outer_wings[side]

    def _neck_parts(self, place, index):
        if index == self.neck_segments:
            with place(pitch=0.55):
                yield self.head
                with place(pitch=0.22 + 0.10 * math.sin(self.time * 1.3)):
                    yield self.jaw
            return
        sway = 0.06 * math.sin(self.time * 1.6 - index * 0.5)
        with place(yaw=sway + 0.04, pitch=-0.28 + index * 0.06):
            yield self.neck[index]
            with place(0, 0, self.segment_length):
                yield from self._neck_parts(place, index + 1)

    def _tail_parts(self, place, index):
        if index == self.tail_segments:
            return
        sway = 0.13 * math.sin(self.time * 2.2 - index * 0.6)
        lift = 0.07 * math.sin(self.time * self.flap_speed - index * 0.5)
        with place(yaw=sway, pitch=lift):
            yield self.tail[index]
            with place(0, 0, -self.segment_length):
                yield from self._tail_parts(place, index + 1)
