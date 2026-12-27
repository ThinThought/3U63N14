from __future__ import annotations

import numpy as np
from pathlib import Path
from typing import Any, Dict, Callable

from cube.core.show import Show, Clip
from cube.core.shapes import sphere_sdf, box_sdf, torus_sdf, star_sdf
from cube.core.motion import linear, orbit, helix, ease_in_out, identity


def _param_fn(val):
    if callable(val):
        return val
    return lambda _t: val


def shape_sphere(p: np.ndarray, t: float, params: Dict[str, Any]) -> float:
    center = np.array(params.get("center", (0.0, 0.0, 0.0)), dtype=np.float32)
    radius = _param_fn(params.get("radius", 0.6))(t)
    return sphere_sdf(p, center, float(radius))


def shape_box(p: np.ndarray, t: float, params: Dict[str, Any]) -> float:
    center = np.array(params.get("center", (0.0, 0.0, 0.0)), dtype=np.float32)
    half_val = params.get("half_extents", (0.4, 0.4, 0.4))
    if callable(half_val):
        half_val = half_val(t)
    if isinstance(half_val, (int, float)):
        half_val = (half_val, half_val, half_val)
    half_extents = np.array(half_val, dtype=np.float32)
    return box_sdf(p, center, half_extents)


def shape_torus(p: np.ndarray, t: float, params: Dict[str, Any]) -> float:
    center = np.array(params.get("center", (0.0, 0.0, 0.0)), dtype=np.float32)
    R = _param_fn(params.get("R", 0.6))(t)
    r = _param_fn(params.get("r", 0.2))(t)
    return torus_sdf(p, center, float(R), float(r))


def shape_star(p: np.ndarray, t: float, params: Dict[str, Any]) -> float:
    center = np.array(params.get("center", (0.0, 0.0, 0.0)), dtype=np.float32)
    R0 = float(params.get("R0", 0.5))
    A = float(params.get("A", 0.15))
    terms = params.get("terms", [])
    return star_sdf(p, center, R0, A, terms, t)


def pulsing_radius(R0: float, A: float, f: float, phase: float = 0.0) -> Callable[[float], float]:
    def _r(t: float) -> float:
        return R0 + A * np.sin(2.0 * np.pi * f * t + phase)

    return _r


def _load_config() -> Dict[str, Any]:
    cfg_path = Path(__file__).with_name("demo_show.yaml")
    if not cfg_path.exists():
        return {}
    try:
        import yaml
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("PyYAML no está instalado. Instálalo para usar demo_show.yaml") from exc
    with cfg_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data or {}


def _clip_cfg(cfg: Dict[str, Any], name: str, defaults: Dict[str, Any]) -> Dict[str, Any]:
    clips = cfg.get("clips", {})
    merged = dict(defaults)
    if isinstance(clips, dict) and name in clips and isinstance(clips[name], dict):
        merged.update(clips[name])
    return merged


def build_demo_show() -> Show:
    cfg = _load_config()
    show = Show(duration=float(cfg.get("duration", 40.0)), fps=float(cfg.get("fps", 30.0)))
    show.meta["scene_scale"] = float(cfg.get("scene_scale", 1.0))
    show.meta["jitter_amp"] = float(cfg.get("jitter_amp", 0.04))
    show.meta["samples_per_voxel"] = int(cfg.get("samples_per_voxel", 1))
    show.meta["config_loaded"] = bool(cfg)
    show.meta["config_path"] = str(Path(__file__).with_name("demo_show.yaml"))

    # 0-10s: esfera pulsante fija en el centro
    c0 = _clip_cfg(
        cfg,
        "center_pulsing_sphere",
        {
            "start": 0.0,
            "end": 10.0,
            "radius": {"R0": 0.26, "A": 0.03, "f": 0.7, "phase": 0.0},
            "epsilon": 0.22,
            "fill": True,
        },
    )
    show.clips.append(
        Clip(
            name="center_pulsing_sphere",
            start=float(c0["start"]),
            end=float(c0["end"]),
            fade_in=0.0,
            fade_out=0.0,
            blend_mode="MAX",
            shape=shape_sphere,
            motion=identity(),
            params={
                "radius": pulsing_radius(**c0["radius"]),
                "epsilon": float(c0["epsilon"]),
                "fill": bool(c0["fill"]),
            },
        )
    )

    # 10-20s: esfera fija en el centro + planetoide orbitando
    c1 = _clip_cfg(
        cfg,
        "center_sphere_static",
        {
            "start": 10.0,
            "end": 20.0,
            "radius": 0.26,
            "epsilon": 0.22,
            "fill": True,
        },
    )
    show.clips.append(
        Clip(
            name="center_sphere_static",
            start=float(c1["start"]),
            end=float(c1["end"]),
            fade_in=0.0,
            fade_out=0.0,
            blend_mode="MAX",
            shape=shape_sphere,
            motion=identity(),
            params={
                "radius": float(c1["radius"]),
                "epsilon": float(c1["epsilon"]),
                "fill": bool(c1["fill"]),
            },
        )
    )
    c2 = _clip_cfg(
        cfg,
        "orbiting_planetoid",
        {
            "start": 10.0,
            "end": 20.0,
            "orbit_R": 0.5,
            "omega": 1.2,
            "radius": 0.05,
            "epsilon": 0.06,
            "fill": True,
            "min_voxel": True,
            "samples_per_voxel": 7,
            "jitter_amp": 0.0,
        },
    )
    show.clips.append(
        Clip(
            name="orbiting_planetoid",
            start=float(c2["start"]),
            end=float(c2["end"]),
            fade_in=0.0,
            fade_out=0.0,
            blend_mode="MAX",
            shape=shape_sphere,
            motion=orbit(center=(0.0, 0.0, 0.0), R=float(c2["orbit_R"]), omega=float(c2["omega"])),
            params={
                "radius": float(c2["radius"]),
                "epsilon": float(c2["epsilon"]),
                "fill": bool(c2["fill"]),
                "min_voxel": bool(c2.get("min_voxel", False)),
                "samples_per_voxel": int(c2.get("samples_per_voxel", 1)),
                "jitter_amp": float(c2.get("jitter_amp", 0.0)),
            },
        )
    )

    # 20-30s: esfera con ruido fija en el centro
    c3 = _clip_cfg(
        cfg,
        "noisy_sphere",
        {
            "start": 20.0,
            "end": 30.0,
            "R0": 0.38,
            "A": 0.08,
            "epsilon": 0.16,
            "terms": [
                {"a_k": 1.0, "n_k": 4, "m_k": 3, "w_k": 1.4, "phase_k": 0.2},
                {"a_k": 0.7, "n_k": 6, "m_k": 5, "w_k": 2.1, "phase_k": 1.1},
                {"a_k": 0.5, "n_k": 3, "m_k": 7, "w_k": 1.7, "phase_k": 2.0},
            ],
        },
    )
    show.clips.append(
        Clip(
            name="noisy_sphere",
            start=float(c3["start"]),
            end=float(c3["end"]),
            fade_in=0.0,
            fade_out=0.0,
            blend_mode="MAX",
            shape=shape_star,
            motion=identity(),
            params={
                "R0": float(c3["R0"]),
                "A": float(c3["A"]),
                "epsilon": float(c3["epsilon"]),
                "terms": list(c3["terms"]),
            },
        )
    )

    # 30-40s: toroide sube y baja por el cubo
    c4 = _clip_cfg(
        cfg,
        "rising_torus",
        {
            "start": 30.0,
            "end": 40.0,
            "z0": -0.6,
            "z1": 0.6,
            "R": 0.45,
            "r": 0.10,
            "epsilon": 0.10,
        },
    )
    show.clips.append(
        Clip(
            name="rising_torus",
            start=float(c4["start"]),
            end=float(c4["end"]),
            fade_in=0.0,
            fade_out=0.0,
            blend_mode="MAX",
            shape=shape_torus,
            motion=linear((0.0, 0.0, float(c4["z0"])), (0.0, 0.0, float(c4["z1"])), easing=ease_in_out),
            params={
                "R": float(c4["R"]),
                "r": float(c4["r"]),
                "epsilon": float(c4["epsilon"]),
            },
        )
    )

    return show
