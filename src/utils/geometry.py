"""Vector and geometry utilities for Brotato Bot."""

import math
from typing import Tuple

Vec2 = Tuple[float, float]


def vec2(x: float, y: float) -> Vec2:
    return (x, y)


def vec_add(a: Vec2, b: Vec2) -> Vec2:
    return (a[0] + b[0], a[1] + b[1])


def vec_sub(a: Vec2, b: Vec2) -> Vec2:
    return (a[0] - b[0], a[1] - b[1])


def vec_scale(v: Vec2, s: float) -> Vec2:
    return (v[0] * s, v[1] * s)


def vec_length(v: Vec2) -> float:
    return math.sqrt(v[0] ** 2 + v[1] ** 2)


def vec_normalize(v: Vec2) -> Vec2:
    length = vec_length(v)
    if length < 1e-8:
        return (0.0, 0.0)
    return (v[0] / length, v[1] / length)


def vec_distance(a: Vec2, b: Vec2) -> float:
    return vec_length(vec_sub(a, b))


def vec_perpendicular(v: Vec2) -> Vec2:
    """Return a vector perpendicular to v (rotated 90 degrees CCW)."""
    return (-v[1], v[0])


def vec_dot(a: Vec2, b: Vec2) -> float:
    return a[0] * b[0] + a[1] * b[1]


def vec_angle(v: Vec2) -> float:
    """Return angle in radians."""
    return math.atan2(v[1], v[0])


def vec_from_angle(angle: float, length: float = 1.0) -> Vec2:
    return (math.cos(angle) * length, math.sin(angle) * length)


def clamp(value: float, min_val: float, max_val: float) -> float:
    return max(min_val, min(max_val, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0.0, 1.0)


def point_in_rect(px: float, py: float, rx: float, ry: float, rw: float, rh: float) -> bool:
    return rx <= px <= rx + rw and ry <= py <= ry + rh


def closest_point_on_rect(px: float, py: float, rx: float, ry: float, rw: float, rh: float) -> Vec2:
    cx = clamp(px, rx, rx + rw)
    cy = clamp(py, ry, ry + rh)
    return (cx, cy)
