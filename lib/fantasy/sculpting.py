import math

import numpy

from lib.animals.dragon import Sculptor, normalized, unit_or_fallback


def surface_hit(positions, origin, direction, tightness=0.99):
    offsets = positions - numpy.asarray(origin, dtype=numpy.float64)
    direction = normalized(direction)
    along = offsets @ direction
    alignment = along / numpy.maximum(numpy.linalg.norm(offsets, axis=1), 1e-9)
    near = alignment > tightness
    reach = along[near].max() if near.any() else along[alignment.argmax()]
    return numpy.asarray(origin) + direction * reach


def tuft_cloud(mesh, roots, normals, directions, lengths, radii, droops, root_colors, tip_colors, rings=6):
    count, sides = len(roots), 4
    progress = numpy.linspace(0.0, 1.0, rings)[None, :, None]
    bent = normalized(directions - droops[:, None] * numpy.array((0.0, 1.0, 0.0)))
    turning = (bent - directions)[:, None, :]
    lengths = lengths[:, None, None]
    centers = roots[:, None, :] + lengths * (progress * directions[:, None, :] + progress ** 2 * turning)
    tangents = normalized(directions[:, None, :] + 2.0 * progress * turning)
    across = normalized(numpy.cross(tangents, normals[:, None, :] + (1e-4, 2e-4, 0.0)))
    upward = numpy.cross(across, tangents)
    thickness = radii[:, None, None] * (1.0 - progress) ** 0.9 + 0.0003
    around = numpy.arange(sides) * 2.0 * math.pi / sides
    spokes = (across[:, :, None, :] * numpy.cos(around)[:, None]
              + 0.55 * upward[:, :, None, :] * numpy.sin(around)[:, None])
    positions = centers[:, :, None, :] + thickness[:, :, None, :] * spokes
    shading = normalized(0.6 * spokes + 0.8 * normals[:, None, None, :])
    colors = root_colors[:, None, :] + (tip_colors - root_colors)[:, None, :] * progress
    colors = numpy.broadcast_to(colors[:, :, None, :], positions.shape)
    first = mesh.add_vertices(positions, shading, colors)
    ring = numpy.arange(rings - 1)[:, None] * sides
    side = numpy.arange(sides)[None, :]
    following = (side + 1) % sides
    corners = numpy.stack((ring + side, ring + sides + side, ring + following, ring + following, ring + sides + side,
                           ring + sides + following), axis=-1).reshape(1, -1)
    offsets = first + numpy.arange(count)[:, None] * rings * sides
    mesh.indices.append((offsets + corners).reshape(-1).astype(numpy.uint32))


class Undercoat:

    def __init__(self, depth, darkening):
        self.depth = depth
        self.darkening = darkening

    def rings(self, length):
        return 0

    def segments(self, widths, heights):
        return 0

    def displace(self, grid, centers, widths, heights, around):
        along = numpy.linspace(0.0, 1.0, len(centers))[:, None]
        around = around[None, :]
        streaks = (0.5 * numpy.sin(13.0 * around + 3.0 * numpy.sin(along * 14.0))
                   + 0.3 * numpy.sin(21.0 * around - along * 23.0) + 0.2 * numpy.sin(along * 71.0 + 5.0 * around))
        girth = numpy.clip((widths + heights) / 0.10, 0.0, 1.0)[:, None]
        outward = unit_or_fallback(grid - centers[:, None, :], numpy.zeros(3))
        return grid + outward * (self.depth * girth * streaks)[..., None], 1.0 - self.darkening * (0.5 - 0.5 * streaks)


class FineSculptor(Sculptor):

    def __init__(self, mesh, resolution, textured_colors, texture):
        super().__init__(mesh)
        self.resolution = resolution
        self.textured_colors = textured_colors
        self.texture = texture

    def texture_for(self, color, scales):
        if scales is not None or not isinstance(color, tuple):
            return scales
        return self.texture if color in self.textured_colors else None

    def finer(self, count):
        return round(count * self.resolution)

    def tube(self, control_points, profile, color, rings=24, segments=20, up_hint=None, cap_start=True, cap_end=True,
             mottle=None, scales=None, lining=None):
        return super().tube(control_points, profile, color, self.finer(rings), self.finer(segments), up_hint,
                            cap_start, cap_end, mottle, self.texture_for(color, scales), lining)

    def ellipsoid(self, center, axis, half_length, width, height, color, up_hint=None, rings=16, segments=20,
                  mottle=None, scales=None):
        return super().ellipsoid(center, axis, half_length, width, height, color, up_hint, self.finer(rings),
                                 self.finer(segments), mottle, self.texture_for(color, scales))

    def spike(self, base, direction, length, radius, color, curl=(0.0, 0.0, 0.0), rings=12, segments=14):
        return super().spike(base, direction, length, radius, color, curl, rings, segments)


class Blob:

    def __init__(self, center, radii, axis=(0.0, 0.0, 1.0)):
        self.center = numpy.asarray(center, dtype=numpy.float64)
        forward = normalized(axis)
        sideways = normalized(numpy.cross((0.0, 1.0, 0.0), forward))
        self.frame = numpy.stack((sideways, numpy.cross(forward, sideways), forward), axis=1)
        self.radii = numpy.asarray(radii, dtype=numpy.float64)

    def mirrored(self):
        flip = numpy.array((-1.0, 1.0, 1.0))
        return Blob(self.center * flip, self.radii, self.frame[:, 2] * flip)

    def distance(self, points):
        local = (points - self.center) @ self.frame
        scaled = numpy.linalg.norm(local / self.radii, axis=-1)
        gradient = numpy.linalg.norm(local / self.radii ** 2, axis=-1)
        return scaled * (scaled - 1.0) / numpy.maximum(gradient, 1e-9)


class BlobSkin:

    def __init__(self, center, solids, hollows):
        self.center = numpy.asarray(center, dtype=numpy.float64)
        self.solids = solids
        self.hollows = hollows
        self.blend = 0.009
        self.hollow_blend = 0.003
        self.outer_reach = 0.42
        self.march_steps = 56
        self.refinements = 9

    def distance(self, points):
        solid = numpy.stack([blob.distance(points) for blob in self.solids])
        nearest = solid.min(axis=0)
        solid = nearest - self.blend * numpy.log(numpy.exp((nearest - solid) / self.blend).sum(axis=0))
        for hollow in self.hollows:
            carved = -hollow.distance(points)
            gap = numpy.clip(0.5 + 0.5 * (carved - solid) / self.hollow_blend, 0.0, 1.0)
            solid = solid + (carved - solid) * gap + self.hollow_blend * gap * (1.0 - gap)
        return solid

    def hollowness(self, points):
        return numpy.stack([hollow.distance(points) for hollow in self.hollows])

    def reach(self, directions):
        outside = numpy.full(directions.shape[:-1], self.outer_reach)
        inside = numpy.zeros_like(outside)
        searching = numpy.ones(outside.shape, dtype=bool)
        for distance in numpy.linspace(self.outer_reach, 0.0, self.march_steps)[1:]:
            points = self.center + directions[searching] * distance
            entered = self.distance(points) < 0.0
            found = numpy.zeros_like(searching)
            found[searching] = entered
            inside[found] = distance
            outside[searching & ~found] = distance
            searching &= ~found
            if not searching.any():
                break
        for _ in range(self.refinements):
            middle = (inside + outside) / 2.0
            within = self.distance(self.center + directions * middle[..., None]) < 0.0
            inside = numpy.where(within, middle, inside)
            outside = numpy.where(within, outside, middle)
        return (inside + outside) / 2.0
