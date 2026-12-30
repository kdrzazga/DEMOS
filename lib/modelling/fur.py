import math

from mathutils import Vector, noise

from lib.modelling.shapes import Shape


class FurCoat:
    def __init__(self, random_generator):
        self.random_generator = random_generator
        self.root_shade = 0.62
        self.tip_shade = 1.14
        self.root_depth = 0.12
        self.clump_scale = 38.0

    def _triangles(self, skin):
        triangles = []
        for face in skin.faces:
            for index in range(1, len(face) - 1):
                corners = (face[0], face[index], face[index + 1])
                first, second, third = (skin.points[corner] for corner in corners)
                triangles.append((corners, (second - first).cross(third - first).length / 2.0))
        return triangles

    def _outward_normals(self, skin):
        normals = [Vector() for _ in skin.points]
        for face in skin.faces:
            first, second, third = (skin.points[face[index]] for index in range(3))
            face_normal = (second - first).cross(third - first)
            for corner in face:
                normals[corner] += face_normal
        middle = sum(skin.points, Vector()) / len(skin.points)
        outwardness = sum((point - middle).dot(normal) for point, normal in zip(skin.points, normals))
        sign = 1.0 if outwardness > 0.0 else -1.0
        return [(normal * sign).normalized() if normal.length > 1e-12 else Vector((0.0, 1.0, 0.0)) for normal in normals]

    def _spot(self, skin, normals, corners):
        first, second = self.random_generator.random(), self.random_generator.random()
        if first + second > 1.0:
            first, second = 1.0 - first, 1.0 - second
        shares = (1.0 - first - second, first, second)
        place = sum((skin.points[corner] * share for corner, share in zip(corners, shares)), Vector())
        normal = sum((normals[corner] * share for corner, share in zip(corners, shares)), Vector()).normalized()
        return place, normal

    def grow(self, skin, tufts_per_area, hair, color):
        fur = Shape()
        fur_normals = []
        normals = self._outward_normals(skin)
        for corners, area in self._triangles(skin):
            wanted = area * tufts_per_area
            count = int(wanted) + (self.random_generator.random() < wanted % 1.0)
            for _ in range(count):
                place, normal = self._spot(skin, normals, corners)
                style = hair(place, normal)
                if style is None:
                    continue
                self._add_tuft(fur, fur_normals, place, normal, style, color)
        return fur, fur_normals

    def _add_tuft(self, fur, fur_normals, place, normal, style, color):
        flow, length, width, lift = style
        clump = noise.noise_vector(place * self.clump_scale)
        flow = Vector(flow) + clump * 0.45
        along = flow - normal * flow.dot(normal)
        if along.length < 1e-6:
            return
        along.normalize()
        across = normal.cross(along)
        length *= self.random_generator.uniform(0.7, 1.25)
        width *= self.random_generator.uniform(0.75, 1.2)
        lifted = math.radians(lift * self.random_generator.uniform(0.6, 1.4))
        root = place - normal * length * self.root_depth
        middle = place + along * length * 0.5 * math.cos(lifted) + normal * length * 0.5 * math.sin(lifted)
        tip = middle + along * length * 0.55 + normal * length * 0.12 * math.sin(lifted)
        brightness, light, dark = color(place, normal, self.random_generator)
        tip_brightness, tip_light, tip_dark = color(tip, normal, self.random_generator)
        corners = [fur.add_point(root, brightness * self.root_shade, light, dark)]
        corners += [fur.add_point(middle + across * width * sign / 2.0, brightness, light, dark) for sign in (-1.0, 1.0)]
        corners.append(fur.add_point(tip, brightness * self.tip_shade, (light + tip_light) / 2.0, (dark + tip_dark) / 2.0))
        fur.faces.append((corners[0], corners[1], corners[2]))
        fur.faces.append((corners[1], corners[3], corners[2]))
        fur_normals += [(normal + along * 0.15).normalized(), (normal - across * 0.45).normalized(),
                        (normal + across * 0.45).normalized(), (normal + along * 0.55).normalized()]
