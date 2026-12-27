from __future__ import annotations

import numpy as np
from typing import Dict

from cube.core.blend import BLEND_MAP
from cube.core.show import Show, Clip
from cube.core.utils import clamp, smootherstep, resolve_fade, voxel_grid


def envelope_weight(t: float, clip: Clip) -> float:
    if t < clip.start or t > clip.end:
        return 0.0, 0.0
    duration = max(clip.end - clip.start, 1e-6)
    tau = clamp((t - clip.start) / duration, 0.0, 1.0)
    fade_in = resolve_fade(clip.fade_in, duration)
    fade_out = resolve_fade(clip.fade_out, duration)

    w_in = 1.0
    if fade_in > 0:
        w_in = smootherstep(0.0, fade_in, t - clip.start)

    w_out = 1.0
    if fade_out > 0:
        w_out = smootherstep(0.0, fade_out, clip.end - t)

    return float(w_in * w_out), tau


def sdf_to_intensity(d: float, epsilon: float, fill: bool) -> float:
    if fill:
        return 1.0 if d <= 0.0 else 0.0
    if epsilon <= 0:
        return 0.0
    return clamp(1.0 - abs(d) / epsilon, 0.0, 1.0)


def _jitter(i: int, j: int, k: int, t: float, amp: float) -> np.ndarray:
    if amp <= 0.0:
        return np.zeros(3, dtype=np.float32)
    seed = i * 73856093 ^ j * 19349663 ^ k * 83492791
    phase = 0.9 * t + (seed % 1024) * 0.001
    jx = np.sin(phase * 2.17) * amp
    jy = np.sin(phase * 3.11 + 1.3) * amp
    jz = np.sin(phase * 4.07 + 2.1) * amp
    return np.array([jx, jy, jz], dtype=np.float32)


def render_frame(
    show: Show,
    t: float,
    n: int = 8,
    scene_scale: float = 0.7,
    jitter_amp: float = 0.04,
    samples_per_voxel: int = 1,
) -> np.ndarray:
    grid = voxel_grid(n, scale=scene_scale)
    tracks: Dict[str, np.ndarray] = {}
    voxel_size = (2.0 * scene_scale) / max(n - 1, 1)

    for clip in show.clips:
        w, tau = envelope_weight(t, clip)
        if w <= 0.0:
            continue

        track_id = clip.track_id or "_default"
        if track_id not in tracks:
            tracks[track_id] = np.zeros((n, n, n), dtype=np.float32)

        blend = BLEND_MAP.get(clip.blend_mode, BLEND_MAP["MAX"])

        epsilon = float(clip.params.get("epsilon", 0.15))
        if bool(clip.params.get("min_voxel", False)):
            epsilon = max(epsilon, voxel_size * 0.6)
        fill = bool(clip.params.get("fill", False))
        spv = int(clip.params.get("samples_per_voxel", samples_per_voxel))
        jitter_clip = float(clip.params.get("jitter_amp", jitter_amp))

        for i in range(n):
            for j in range(n):
                for k in range(n):
                    best = 0.0
                    spv = max(1, int(spv))
                    for s_idx in range(spv):
                        jitter = _jitter(
                            i + s_idx,
                            j + 7 * s_idx,
                            k + 13 * s_idx,
                            t + s_idx * 0.01,
                            jitter_clip,
                        )
                        p = grid[i, j, k] + jitter
                        if clip.motion is not None:
                            p = clip.motion(p, t, tau)
                        d = clip.shape(p, t, clip.params)
                        s = sdf_to_intensity(d, epsilon, fill)
                        if s > best:
                            best = s
                            if best >= 1.0:
                                break
                    I_clip = w * best
                    tracks[track_id][i, j, k] = blend(tracks[track_id][i, j, k], I_clip)

    frame = np.zeros((n, n, n), dtype=np.float32)
    for track_frame in tracks.values():
        frame = np.maximum(frame, track_frame)

    return frame


def intensity_at_point(show: Show, t: float, p: np.ndarray) -> float:
    tracks: Dict[str, float] = {}
    for clip in show.clips:
        w, tau = envelope_weight(t, clip)
        if w <= 0.0:
            continue

        track_id = clip.track_id or "_default"
        if track_id not in tracks:
            tracks[track_id] = 0.0

        blend = BLEND_MAP.get(clip.blend_mode, BLEND_MAP["MAX"])

        epsilon = float(clip.params.get("epsilon", 0.15))
        fill = bool(clip.params.get("fill", False))

        pp = clip.motion(p, t, tau) if clip.motion is not None else p
        d = clip.shape(pp, t, clip.params)
        s = sdf_to_intensity(d, epsilon, fill)
        I_clip = w * s
        tracks[track_id] = blend(tracks[track_id], I_clip)

    if not tracks:
        return 0.0
    return float(max(tracks.values()))


def render_points(show: Show, t: float, points: np.ndarray) -> np.ndarray:
    intensities = np.zeros((points.shape[0],), dtype=np.float32)
    for i, p in enumerate(points):
        intensities[i] = intensity_at_point(show, t, p)
    return intensities
