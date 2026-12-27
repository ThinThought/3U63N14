from __future__ import annotations

import numpy as np
from typing import Tuple

Vec3 = Tuple[float, float, float]


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def normalize_voxel_index(i: int, n: int) -> float:
    center = (n - 1) / 2.0
    return (i - center) / center


def voxel_grid(n: int = 8, scale: float = 1.0) -> np.ndarray:
    coords = np.zeros((n, n, n, 3), dtype=np.float32)
    for i in range(n):
        x = normalize_voxel_index(i, n) * scale
        for j in range(n):
            y = normalize_voxel_index(j, n) * scale
            for k in range(n):
                z = normalize_voxel_index(k, n) * scale
                coords[i, j, k] = (x, y, z)
    return coords


def resolve_fade(fade: float, duration: float) -> float:
    if fade <= 0:
        return 0.0
    if fade <= 1.0 and duration > 1.0:
        return fade * duration
    return min(fade, duration)
