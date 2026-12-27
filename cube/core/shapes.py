from __future__ import annotations

import numpy as np
from typing import Dict, Iterable


def sphere_sdf(p: np.ndarray, center: np.ndarray, radius: float) -> float:
    return np.linalg.norm(p - center) - radius


def box_sdf(p: np.ndarray, center: np.ndarray, half_extents: np.ndarray) -> float:
    q = np.abs(p - center) - half_extents
    outside = np.maximum(q, 0.0)
    inside = np.minimum(np.maximum(q[0], np.maximum(q[1], q[2])), 0.0)
    return np.linalg.norm(outside) + inside


def torus_sdf(p: np.ndarray, center: np.ndarray, R: float, r: float) -> float:
    q = p - center
    xz = np.array([np.linalg.norm(q[:2]) - R, q[2]], dtype=np.float32)
    return np.linalg.norm(xz) - r


def star_sdf(
    p: np.ndarray,
    center: np.ndarray,
    R0: float,
    A: float,
    terms: Iterable[Dict[str, float]],
    t: float,
) -> float:
    u = p - center
    r = np.linalg.norm(u) + 1e-8
    theta = np.arccos(np.clip(u[2] / r, -1.0, 1.0))
    phi = np.arctan2(u[1], u[0])

    accum = 0.0
    for term in terms:
        ak = float(term.get("a_k", 1.0))
        nk = float(term.get("n_k", 1.0))
        mk = float(term.get("m_k", 1.0))
        wk = float(term.get("w_k", 0.0))
        phase = float(term.get("phase_k", 0.0))
        accum += ak * np.sin(nk * theta + mk * phi + wk * t + phase)

    R = R0 + A * accum
    return r - R
