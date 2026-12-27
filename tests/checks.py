from __future__ import annotations

import numpy as np

from cube.core.shapes import sphere_sdf, box_sdf
from cube.core.utils import smootherstep


def run_checks() -> None:
    # SDF sign sanity: center should be negative (inside)
    d0 = sphere_sdf(np.array([0.0, 0.0, 0.0]), np.zeros(3), 0.5)
    assert d0 < 0.0

    d1 = box_sdf(np.array([0.0, 0.0, 0.0]), np.zeros(3), np.array([0.5, 0.5, 0.5]))
    assert d1 < 0.0

    # Envelope curve monotonic in [0,1]
    a = smootherstep(0.0, 1.0, 0.25)
    b = smootherstep(0.0, 1.0, 0.75)
    assert a < b


if __name__ == "__main__":
    run_checks()
    print("checks ok")
