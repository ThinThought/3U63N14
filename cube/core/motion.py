from __future__ import annotations

import numpy as np
from typing import Callable, Tuple

Vec3 = Tuple[float, float, float]
EaseFn = Callable[[float], float]
MoveFn = Callable[[np.ndarray, float, float], np.ndarray]


def ease_linear(u: float) -> float:
    return u


def ease_in_out(u: float) -> float:
    return u * u * (3.0 - 2.0 * u)


def identity() -> MoveFn:
    def _move(p: np.ndarray, t: float, tau: float) -> np.ndarray:
        return p

    return _move


def translate(center_fn: Callable[[float, float], Vec3]) -> MoveFn:
    def _move(p: np.ndarray, t: float, tau: float) -> np.ndarray:
        cx, cy, cz = center_fn(t, tau)
        return p - np.array([cx, cy, cz], dtype=np.float32)

    return _move


def linear(p0: Vec3, p1: Vec3, easing: EaseFn = ease_linear) -> MoveFn:
    p0 = np.array(p0, dtype=np.float32)
    p1 = np.array(p1, dtype=np.float32)

    def _center(t: float, tau: float) -> Vec3:
        u = easing(np.clip(tau, 0.0, 1.0))
        pos = p0 + (p1 - p0) * u
        return float(pos[0]), float(pos[1]), float(pos[2])

    return translate(_center)


def orbit(center: Vec3, R: float, omega: float, phi: float = 0.0) -> MoveFn:
    cx, cy, cz = center

    def _center(t: float, tau: float) -> Vec3:
        return (
            cx + R * np.cos(omega * t + phi),
            cy + R * np.sin(omega * t + phi),
            cz,
        )

    return translate(_center)


def helix(center: Vec3, R: float, omega: float, h: float, phi: float = 0.0) -> MoveFn:
    cx, cy, cz = center

    def _center(t: float, tau: float) -> Vec3:
        return (
            cx + R * np.cos(omega * t + phi),
            cy + R * np.sin(omega * t + phi),
            cz + h * t,
        )

    return translate(_center)


def wobble(base: MoveFn, amp: Vec3, omega: float, phi: float = 0.0) -> MoveFn:
    ax, ay, az = amp

    def _move(p: np.ndarray, t: float, tau: float) -> np.ndarray:
        w = np.array(
            [ax * np.cos(omega * t + phi), ay * np.sin(omega * t + phi), az * np.sin(omega * t + phi)],
            dtype=np.float32,
        )
        return base(p, t, tau) - w

    return _move
