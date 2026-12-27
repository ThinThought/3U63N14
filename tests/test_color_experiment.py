import unittest

from cube.experiments import color


class ColorTrialTests(unittest.TestCase):
    def test_protocol(self):
        data = color.bank()
        self.assertEqual(len(data), 389)
        self.assertEqual(data[:5], bytes.fromhex("55 AA 04 FF 01"))
        self.assertEqual(data[5:13], color.MASKS["A"])
        self.assertEqual(data[13:21], color.MASKS["B"])
        self.assertEqual(data[21:], bytes(368))
        for name, slot in [("A", "01"), ("B", "02")]:
            expected = f"55 AA 05 07 01 {slot} {slot} 06 03 01 02 FF"
            self.assertEqual(color.configuration(name), bytes.fromhex(expected))
        with self.assertRaises(ValueError):
            color.configuration("A", loops=0)

    def test_crossover_along_either_axis_and_direction(self):
        for transpose in (False, True):
            for reverse in (False, True):
                trials = []
                for mask in color.MASKS.values():
                    lines = color.histories(mask) if transpose else [f"{x:08b}" for x in mask]
                    if reverse:
                        lines = [line[::-1] for line in lines]
                    self.assertTrue(all(line.count("1") == 4 for line in lines))
                    longest = [max(map(len, line.split("0"))) for line in lines]
                    self.assertEqual(sorted(longest), [1] * 4 + [4] * 4)
                    trials.append(longest)
                for a, b in zip(*trials):
                    self.assertEqual({a, b}, {1, 4})

    def test_trial_a_only(self):
        from cube.hardware import protocol

        points = [(x, y) for y, row in enumerate(color.MASKS["A"])
                  for x in range(8) if row & (128 >> x)]
        self.assertEqual(protocol.pattern_bank(*points)[5:], color.MASKS["A"] + bytes(376))
        self.assertEqual(protocol.effect_packet(rise=False, top=True, loops=3),
                         color.configuration("A"))
        with self.assertRaises(ValueError):
            protocol.effect_packet(rise=True, top=True)
