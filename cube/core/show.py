from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import numpy as np

ShapeFn = Callable[[np.ndarray, float, Dict[str, Any]], float]
MotionFn = Callable[[np.ndarray, float, float], np.ndarray]


@dataclass
class Clip:
    name: str
    start: float
    end: float
    fade_in: float = 0.0
    fade_out: float = 0.0
    track_id: Optional[str] = None
    blend_mode: str = "MAX"
    shape: ShapeFn = None
    motion: MotionFn = None
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Show:
    duration: float
    fps: float
    clips: List[Clip] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)
