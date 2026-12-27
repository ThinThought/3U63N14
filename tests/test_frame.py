import unittest

from cube.core import Frame
from cube.hardware.front import monochrome_front_bank
from cube.hardware.protocol import pattern_bank


class FrameTests(unittest.TestCase):
    def test_independent_colors(self):
        f = Frame()
        f.set_voxel(0, 5, 7, (255, 0, 0))
        f.set_voxel(1, 5, 7, (0, 17, 255))
        pixels = f.snapshot()
        f.clear()
        self.assertFalse(f.snapshot().any())
        self.assertEqual(pixels[:2, 5, 7].tolist(), [[255, 0, 0], [0, 17, 255]])

    def test_invalid(self):
        for args in [(-1, 0, 0, (0, 0, 0)), (0, 0, 8, (1, 2, 3)), (0, 0, 0, (256, 1, 1))]:
            with self.assertRaises(ValueError):
                Frame().set_voxel(*args)

    def test_front(self):
        f = Frame()
        self.assertEqual(monochrome_front_bank(f), pattern_bank())
        f.set_voxel(0, 5, 3, (0, 0, 255))
        self.assertEqual(monochrome_front_bank(f), pattern_bank((5, 3)))
        f.set_voxel(0, 5, 3, (255, 0, 0))
        self.assertEqual(monochrome_front_bank(f), pattern_bank((5, 3)))
        f.set_voxel(2, 5, 3, (1, 1, 1))
        with self.assertRaises(ValueError):
            monochrome_front_bank(f)
