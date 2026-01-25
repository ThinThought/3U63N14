import numpy as np
from typing import Callable, List, Tuple

Vec3 = Tuple[float, float, float]
ShapeFn = Callable[[], np.ndarray]
MoveFn = Callable[[float, np.ndarray], np.ndarray]

BLUE = (0.0, 0.2, 1.0)


def to_voxel_indices(points: np.ndarray, n: int) -> np.ndarray:
    if points.size == 0:
        return np.zeros((0, 3), dtype=np.int32)
    scaled = (points + 1.0) * 0.5 * (n - 1)
    idx = np.rint(scaled).astype(np.int32)
    valid = (
        (idx[:, 0] >= 0) & (idx[:, 0] < n) &
        (idx[:, 1] >= 0) & (idx[:, 1] < n) &
        (idx[:, 2] >= 0) & (idx[:, 2] < n)
    )
    idx = idx[valid]
    if idx.size == 0:
        return np.zeros((0, 3), dtype=np.int32)
    return np.unique(idx, axis=0)


def voxelize(points: np.ndarray, n: int, color: Vec3 = BLUE) -> np.ndarray:
    frame = np.zeros((n, n, n, 3), dtype=np.float32)
    idx = to_voxel_indices(points, n)
    if idx.size == 0:
        return frame
    x, y, z = idx[:, 0], idx[:, 1], idx[:, 2]
    frame[x, y, z] = color
    return frame


def shape_segment(length: float, samples: int = 60, axis: str = "y") -> ShapeFn:
    axis_map = {"x": 0, "y": 1, "z": 2}
    axis_idx = axis_map.get(axis, 1)

    def _shape() -> np.ndarray:
        half = length / 2.0
        coord = np.linspace(-half, half, samples, dtype=np.float32)
        points = np.zeros((samples, 3), dtype=np.float32)
        points[:, axis_idx] = coord
        return points

    return _shape


def shape_sphere(radius: float, samples_u: int = 24, samples_v: int = 16) -> ShapeFn:
    def _shape() -> np.ndarray:
        u = np.linspace(0.0, 2.0 * np.pi, samples_u, endpoint=False, dtype=np.float32)
        v = np.linspace(0.0, np.pi, samples_v, dtype=np.float32)
        uu, vv = np.meshgrid(u, v, indexing="xy")
        x = radius * np.cos(uu) * np.sin(vv)
        y = radius * np.sin(uu) * np.sin(vv)
        z = radius * np.cos(vv)
        points = np.stack([x, y, z], axis=-1).reshape(-1, 3)
        return points.astype(np.float32)

    return _shape


def move_translate(offset_fn: Callable[[float], Vec3]) -> MoveFn:
    def _move(t: float, points: np.ndarray) -> np.ndarray:
        ox, oy, oz = offset_fn(t)
        return points + np.array([ox, oy, oz], dtype=np.float32)

    return _move


def move_linear(start: Vec3, end: Vec3, duration: float) -> MoveFn:
    duration = max(duration, 1e-6)
    start_v = np.array(start, dtype=np.float32)
    end_v = np.array(end, dtype=np.float32)

    def _move(t: float, points: np.ndarray) -> np.ndarray:
        alpha = np.clip(t / duration, 0.0, 1.0)
        pos = start_v + (end_v - start_v) * alpha
        return points + pos

    return _move


class Scene:
    def __init__(self):
        self.items: List[Tuple[float, MoveFn, ShapeFn]] = []

    def add(self, t_start: float, move_fn: MoveFn, shape_fn: ShapeFn):
        self.items.append((t_start, move_fn, shape_fn))

    def sample_points(self, t: float) -> np.ndarray:
        all_points = []
        for t_start, move_fn, shape_fn in self.items:
            if t < t_start:
                continue
            local_t = t - t_start
            base = shape_fn()
            moved = move_fn(local_t, base)
            all_points.append(moved)
        if not all_points:
            return np.zeros((0, 3), dtype=np.float32)
        return np.concatenate(all_points, axis=0)
