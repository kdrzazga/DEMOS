import numpy

from lib.animals.fox import Fox


class FoxCub(Fox):
    def __init__(self, x, y, z, size=0.7, facing=0.0):
        self.body_center = 0.335
        self.lowered_body_center = 0.285
        self.body_width = 1.30
        self.body_depth = 1.20
        self.body_length = 0.86
        self.leg_apart = 1.25
        self.leg_thickness = 1.32
        self.paw_thickness = 1.60
        self.paw_top = 0.040
        self.ankle_top = 0.095
        self.paw_height = 1.35
        self.leg_shortening = 0.74
        self.head_growth = 1.22
        self.muzzle_start = 0.425
        self.muzzle_shortening = 0.68
        self.tail_width = 1.05
        self.tail_length = 0.74
        self.head_parts = ("head", "jaw", "ear")
        self.tail_parts = ("tail_base", "tail_middle", "tail_tip")
        self.leg_axes = {"front": ((0.0, 0.168), (0.060, 0.163), (0.130, 0.158), (0.198, 0.145), (0.255, 0.160),
                                   (0.305, 0.165)),
                         "hind": ((0.0, -0.262), (0.070, -0.275), (0.121, -0.287), (0.165, -0.240), (0.210, -0.195),
                                  (0.265, -0.220), (0.315, -0.232))}
        super().__init__(x, y, z, size, facing)

    def _body_shape(self, points):
        x, y, z = points.T
        return numpy.column_stack((x * self.body_width,
                                   self.lowered_body_center + (y - self.body_center) * self.body_depth,
                                   z * self.body_length))

    def _head_shape(self, points):
        neck = numpy.array((self.grown_joints["head"],))
        shortened = points.copy()
        muzzle = numpy.maximum(0.0, points[:, 2] - self.muzzle_start)
        shortened[:, 2] -= muzzle * (1.0 - self.muzzle_shortening)
        return self._body_shape(neck) + (shortened - neck) * self.head_growth

    def _tail_shape(self, points):
        root = numpy.array((self.grown_joints["tail_base"],))
        return self._body_shape(root) + (points - root) * (self.tail_width, 1.0, self.tail_length)

    def _leg_shape(self, points, leg):
        x, y, z = points.T
        heights, middles = numpy.array(self.leg_axes[leg]).T
        middle = numpy.interp(y, heights, middles)
        climb = numpy.clip((y - self.paw_top) / (self.ankle_top - self.paw_top), 0.0, 1.0)
        thickness = self.paw_thickness + (self.leg_thickness - self.paw_thickness) * climb
        height = numpy.minimum(y, self.paw_top) * self.paw_height
        height += numpy.maximum(0.0, y - self.paw_top) * self.leg_shortening
        return numpy.column_stack((self.leg_x * self.leg_apart + (x - self.leg_x) * thickness, height,
                                   middle * self.body_length + (z - middle) * thickness))

    def _shaped(self, part_name, points):
        if part_name in self.head_parts:
            return self._head_shape(points)
        if part_name in self.tail_parts:
            return self._tail_shape(points)
        if part_name.startswith(("front", "hind")):
            return self._leg_shape(points, part_name.split("_")[0])
        return self._body_shape(points)

    def _shape_joints(self):
        self.grown_joints = dict(self.joints)
        joint_parts = {"shoulder": "front_upper", "elbow": "front_lower", "hip": "hind_thigh", "knee": "hind_shin",
                       "hock": "hind_foot"}
        for name, joint in self.grown_joints.items():
            self.joints[name] = self._shaped_point(joint_parts.get(name, name), joint)
        self.paw_soles = {part: self._shaped_point(part, sole) for part, sole in self.paw_soles.items()}

    def _shaped_point(self, part_name, point):
        return tuple(float(place) for place in self._shaped(part_name, numpy.array((point,)))[0])

    def _fitted(self, part_name, positions, normals):
        points = positions.astype(numpy.float64)
        step = 1e-5
        slopes = [(self._shaped(part_name, points + along) - self._shaped(part_name, points - along)) / (2.0 * step)
                  for along in numpy.eye(3) * step]
        turned = numpy.zeros_like(points)
        for axis in range(3):
            turned += numpy.cross(slopes[(axis + 1) % 3], slopes[(axis + 2) % 3]) * normals[:, axis:axis + 1]
        turned /= numpy.linalg.norm(turned, axis=1, keepdims=True)
        return (numpy.ascontiguousarray(self._shaped(part_name, points), dtype=numpy.float32),
                numpy.ascontiguousarray(turned, dtype=numpy.float32))
