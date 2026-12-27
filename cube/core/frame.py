"""Desired RGB state, indexed by depth, horizontal position and height."""

import numpy as np


class Frame:
    def __init__(self):
        self._rgb = np.zeros((8, 8, 8, 3), dtype=np.uint8)

    def set_voxel(self, x: int, y: int, z: int, rgb: tuple[int, int, int]) -> None:
        if any(type(i) is not int or not 0 <= i < 8 for i in (x, y, z)):
            raise ValueError("X, Y y Z deben ser enteros entre 0 y 7")
        if len(rgb) != 3 or any(type(c) is not int or not 0 <= c <= 255 for c in rgb):
            raise ValueError("RGB requiere tres enteros entre 0 y 255")
        self._rgb[x, y, z] = rgb

    def clear(self) -> None:
        self._rgb.fill(0)

    def snapshot(self) -> np.ndarray:
        return self._rgb.copy()
