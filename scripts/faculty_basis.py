"""Local axes for the parallel returns in building 1. Usable inside Blender."""

from math import cos, sin

ANGLE = 0.012545
O = (104.0, 174.0)


def world(u, v):
    a = u - O[0]
    b = v - O[1]
    return O[0] + cos(ANGLE) * a - sin(ANGLE) * b, O[1] + sin(ANGLE) * a + cos(ANGLE) * b


def local(x, y):
    a = x - O[0]
    b = y - O[1]
    return O[0] + cos(ANGLE) * a + sin(ANGLE) * b, O[1] - sin(ANGLE) * a + cos(ANGLE) * b
