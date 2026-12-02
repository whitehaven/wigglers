"""Tiny vector and angle helpers.

The model is deliberately independent of any GUI toolkit, so it only needs a
minimal two-dimensional vector type.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(slots=True)
class Vec2:
    """A mutable 2D vector."""

    x: float = 0.0
    y: float = 0.0

    def __add__(self, other: Vec2) -> Vec2:
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec2) -> Vec2:
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> Vec2:
        return Vec2(self.x * scalar, self.y * scalar)

    __rmul__ = __mul__

    def __truediv__(self, scalar: float) -> Vec2:
        return Vec2(self.x / scalar, self.y / scalar)

    def copy(self) -> Vec2:
        return Vec2(self.x, self.y)

    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y

    def length(self) -> float:
        return math.sqrt(self.length_squared())

    def distance_to(self, other: Vec2) -> float:
        return (self - other).length()

    def normalized(self) -> Vec2:
        magnitude = self.length()
        return self / magnitude if magnitude else Vec2()

    @classmethod
    def from_angle(cls, angle: float, magnitude: float = 1.0) -> Vec2:
        return cls(math.cos(angle) * magnitude, math.sin(angle) * magnitude)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def fit_view(
    view_width: float, view_height: float, world_width: float, world_height: float
) -> tuple[float, float, float]:
    """Return ``(scale, offset_x, offset_y)`` for letterboxing a world in a view.

    The scale is uniform so the simulation keeps its aspect ratio; offsets
    centre the world inside any extra space.
    """
    view_width = max(1.0, view_width)
    view_height = max(1.0, view_height)
    world_width = max(1.0, world_width)
    world_height = max(1.0, world_height)
    scale = min(view_width / world_width, view_height / world_height)
    offset_x = (view_width - world_width * scale) / 2
    offset_y = (view_height - world_height * scale) / 2
    return scale, offset_x, offset_y


def normalize_angle(angle: float) -> float:
    """Wrap an angle into [-pi, pi]."""
    return math.atan2(math.sin(angle), math.cos(angle))


def turn_toward(current: float, target: float, max_delta: float) -> float:
    """Rotate ``current`` toward ``target`` by at most ``max_delta``."""
    difference = normalize_angle(target - current)
    return normalize_angle(current + clamp(difference, -max_delta, max_delta))
