from __future__ import annotations

from typing import Callable

BlendFn = Callable[[float, float], float]


def blend_max(a: float, b: float) -> float:
    return a if a >= b else b


def blend_add_sat(a: float, b: float) -> float:
    s = a + b
    return 1.0 if s > 1.0 else s


def blend_screen(a: float, b: float) -> float:
    return 1.0 - (1.0 - a) * (1.0 - b)


BLEND_MAP = {
    "MAX": blend_max,
    "ADD_SAT": blend_add_sat,
    "SCREEN": blend_screen,
}
