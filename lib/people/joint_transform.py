import math


def identity():
    return ((1.0, 0.0, 0.0, 0.0),
            (0.0, 1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0),
            (0.0, 0.0, 0.0, 1.0))


def multiply(first, second):
    (a0, a1, a2, a3), (b0, b1, b2, b3), (c0, c1, c2, c3), (d0, d1, d2, d3) = second
    return tuple([(x * a0 + y * b0 + z * c0 + w * d0, x * a1 + y * b1 + z * c1 + w * d1,
                   x * a2 + y * b2 + z * c2 + w * d2, x * a3 + y * b3 + z * c3 + w * d3) for x, y, z, w in first])


def chain(*matrices):
    result = identity()
    for matrix in matrices:
        result = multiply(result, matrix)
    return result


def translation(x, y, z):
    return ((1.0, 0.0, 0.0, x),
            (0.0, 1.0, 0.0, y),
            (0.0, 0.0, 1.0, z),
            (0.0, 0.0, 0.0, 1.0))


def scaling(factor):
    return ((factor, 0.0, 0.0, 0.0),
            (0.0, factor, 0.0, 0.0),
            (0.0, 0.0, factor, 0.0),
            (0.0, 0.0, 0.0, 1.0))


def rotation_x(degrees):
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return ((1.0, 0.0, 0.0, 0.0),
            (0.0, cosine, -sine, 0.0),
            (0.0, sine, cosine, 0.0),
            (0.0, 0.0, 0.0, 1.0))


def rotation_y(degrees):
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return ((cosine, 0.0, sine, 0.0),
            (0.0, 1.0, 0.0, 0.0),
            (-sine, 0.0, cosine, 0.0),
            (0.0, 0.0, 0.0, 1.0))


def rotation_z(degrees):
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return ((cosine, -sine, 0.0, 0.0),
            (sine, cosine, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0),
            (0.0, 0.0, 0.0, 1.0))


def transform_point(matrix, point):
    x, y, z = point
    return tuple(matrix[row][0] * x + matrix[row][1] * y + matrix[row][2] * z + matrix[row][3] for row in range(3))


def gl_matrix(matrix):
    return [matrix[row][column] for column in range(4) for row in range(4)]
