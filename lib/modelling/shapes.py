import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

TO_BLENDER = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)))


def catmull_rom(values, position):
    span = min(int(position), len(values) - 2)
    local = position - span
    before, start, end, after = (values[max(span - 1, 0)], values[span], values[span + 1],
                                 values[min(span + 2, len(values) - 1)])
    return tuple(0.5 * (2 * b + (c - a) * local + (2 * a - 5 * b + 4 * c - d) * local ** 2
                        + (3 * b - a - 3 * c + d) * local ** 3)
                 for a, b, c, d in zip(before, start, end, after))


def bell(distance, width):
    return math.exp(-(distance / width) ** 2)


class Shape:
    def __init__(self):
        self.points = []
        self.faces = []
        self.shades = []
        self.weights = []
        self.second_weights = []

    def add_point(self, point, shade=1.0, weight=0.0, second_weight=0.0):
        self.points.append(Vector(point))
        self.shades.append(shade)
        self.weights.append(weight)
        self.second_weights.append(second_weight)
        return len(self.points) - 1

    def join_rings(self, rings):
        for lower, upper in zip(rings, rings[1:]):
            count = len(lower)
            for index in range(count):
                following = (index + 1) % count
                self.faces.append((lower[index], lower[following], upper[following], upper[index]))

    def close_ring(self, ring, point, shade=1.0):
        pole = self.add_point(point, shade)
        for index in range(len(ring)):
            self.faces.append((ring[index], ring[(index + 1) % len(ring)], pole))

    def close_ends(self, rings):
        for ring in (rings[0], rings[-1]):
            middle = sum((self.points[index] for index in ring), Vector()) / len(ring)
            self.close_ring(ring, middle, self.shades[ring[0]])


def loft(stations, segments, rows, relief=None, squareness=2.0):
    shape = Shape()
    rings = []
    for row in range(rows + 1):
        progress = row / rows
        height, radius_x, radius_z, center_z = catmull_rom(stations, progress * (len(stations) - 1))
        ring = []
        for segment in range(segments):
            around = math.tau * segment / segments
            sine, cosine = math.sin(around), math.cos(around)
            rounding = (abs(sine) ** squareness + abs(cosine) ** squareness) ** (-1.0 / squareness)
            offset, shade = relief(around, height, progress) if relief else (0.0, 1.0)
            ring.append(shape.add_point((sine * (radius_x * rounding + offset), height,
                                         center_z + cosine * (radius_z * rounding + offset)), shade))
        rings.append(ring)
    shape.join_rings(rings)
    shape.close_ends(rings)
    return shape


def ellipsoid(center, radii, segments=14, rows=9, relief=None):
    shape = Shape()
    rings = []
    for row in range(1, rows):
        latitude = math.pi * (row / rows - 0.5)
        ring = []
        for segment in range(segments):
            around = math.tau * segment / segments
            direction = Vector((math.sin(around) * math.cos(latitude), math.sin(latitude),
                                math.cos(around) * math.cos(latitude)))
            swell, shade = relief(direction) if relief else (1.0, 1.0)
            ring.append(shape.add_point([center[axis] + direction[axis] * radii[axis] * swell for axis in range(3)],
                                        shade))
        rings.append(ring)
    shape.join_rings(rings)
    shape.close_ring(rings[0], (center[0], center[1] - radii[1], center[2]))
    shape.close_ring(rings[-1], (center[0], center[1] + radii[1], center[2]))
    return shape


def tube(path, radii, segments=8, flatness=1.0, facing=None, shade=None, closed=False):
    shape = Shape()
    path = [Vector(point) for point in path]
    count = len(path)
    rings = []
    for index, point in enumerate(path):
        if closed:
            tangent = (path[(index + 1) % count] - path[index - 1]).normalized()
        else:
            tangent = (path[min(index + 1, count - 1)] - path[max(index - 1, 0)]).normalized()
        outward = Vector(facing(point) if facing else (0.0, 0.0, 1.0))
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward)
        radius = radii[index]
        ring = []
        for segment in range(segments):
            around = math.tau * segment / segments
            ring.append(shape.add_point(point + across * math.cos(around) * radius
                                        + outward * math.sin(around) * radius * flatness,
                                        shade(index / count, around) if shade else 1.0))
        rings.append(ring)
    if closed:
        shape.join_rings(rings + rings[:1])
    else:
        shape.join_rings(rings)
        shape.close_ends(rings)
    return shape


def merged(shapes):
    result = Shape()
    for shape in shapes:
        offset = len(result.points)
        result.points += shape.points
        result.shades += shape.shades
        result.weights += shape.weights
        result.second_weights += shape.second_weights
        result.faces += [tuple(index + offset for index in face) for face in shape.faces]
    return result


def fused(shapes, voxel, triangles):
    shape = merged(shapes)
    mesh = bpy.data.meshes.new("fusing")
    mesh.from_pydata(shape.points, [], shape.faces)
    lump = bpy.data.objects.new("fusing", mesh)
    bpy.context.scene.collection.objects.link(lump)
    remesh = lump.modifiers.new("remesh", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = voxel
    smoothing = lump.modifiers.new("smooth", "SMOOTH")
    smoothing.factor = 0.5
    smoothing.iterations = 6
    bpy.context.view_layer.update()
    dense = lump.evaluated_get(bpy.context.evaluated_depsgraph_get())
    dense_triangles = sum(len(polygon.vertices) - 2 for polygon in dense.data.polygons)
    decimate = lump.modifiers.new("decimate", "DECIMATE")
    decimate.ratio = min(1.0, triangles / dense_triangles)
    bpy.context.view_layer.update()
    final = lump.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    result = Shape()
    for vertex in final.vertices:
        result.add_point(vertex.co)
    result.faces = [tuple(polygon.vertices) for polygon in final.polygons]
    bpy.data.objects.remove(lump)
    return result


class OcclusionBaker:
    def __init__(self, reach, strength, slot_strengths):
        self.rays = 40
        self.reach = reach
        self.strength = strength
        self.slot_strengths = slot_strengths

    def _directions(self):
        golden = math.pi * (3.0 - math.sqrt(5.0))
        directions = []
        for index in range(self.rays):
            height = 1.0 - 2.0 * (index + 0.5) / self.rays
            across = math.sqrt(1.0 - height * height)
            directions.append(Vector((math.cos(golden * index) * across, math.sin(golden * index) * across, height)))
        return directions

    def bake(self, pieces, bystanders=()):
        points, faces = [], []
        for piece in [*pieces, *bystanders]:
            offset = len(points)
            points += [vertex.co + piece.location for vertex in piece.data.vertices]
            faces += [[index + offset for index in polygon.vertices] for polygon in piece.data.polygons]
        blockers = BVHTree.FromPolygons(points, faces)
        directions = self._directions()
        for piece in pieces:
            strength = self.slot_strengths.get(piece["slot"], self.strength)
            if strength == 0.0:
                continue
            shades = piece.data.attributes["shade"].data
            for vertex in piece.data.vertices:
                origin = vertex.co + piece.location + vertex.normal * self.reach * 0.02
                facing = [direction for direction in directions if direction.dot(vertex.normal) > 0.1]
                blocked = 0.0
                for direction in facing:
                    distance = blockers.ray_cast(origin, direction, self.reach)[3]
                    if distance is not None:
                        blocked += 1.0 - distance / self.reach
                shades[vertex.index].value *= 1.0 - strength * blocked / max(1, len(facing))
