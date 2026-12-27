from cube.core import Frame
from .protocol import pattern_bank


def monochrome_front_bank(frame: Frame) -> bytes:
    """Explicitly discard color and brightness. Never discard depth silently."""
    rgb = frame.snapshot()
    if rgb[1:].any():
        raise ValueError("La acción frontal solo representa X=0")
    columns, rows = rgb[0].any(axis=-1).nonzero()
    return pattern_bank(*zip(columns.tolist(), rows.tolist()))
