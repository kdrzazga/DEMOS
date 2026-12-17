import math


def identity():
    return ((1.0, 0.0, 0.0, 0.0),
            (0.0, 1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0),
            (0.0, 0.0, 0.0, 1.0))


def multiply(first, second):
    return tuple(tuple(sum(first[row][k] * second[k][column] for k in range(4)) for column in range(4))
                 for row in range(4))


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
