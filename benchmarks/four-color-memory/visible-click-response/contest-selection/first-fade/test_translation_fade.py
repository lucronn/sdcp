import unittest

from flash_sequence import translated_pads


class TranslationDuringFadeTests(unittest.TestCase):
    old = ((7, 10), (7, 30), (27, 10), (27, 30))
    idle = ((0, 128, 0), (220, 30, 0), (0, 0, 254), (224, 204, 0))

    def samples(self, changed=None):
        moved = tuple((x + 12, y - 7) for x, y in self.old)
        colors = list(self.idle)
        for index, color in (changed or {}).items():
            colors[index] = color
        return moved, dict(reversed(list(zip(moved, colors))))

    def test_each_identity_can_fade_and_be_measured_before_a_flash(self):
        for i, old in enumerate(self.idle):
            for delta in (12, 13, 44, 45):
                with self.subTest(i=i, delta=delta):
                    color = (old[0] + (delta if old[0] <= 200 else -delta), *old[1:])
                    points, reads = self.samples({i: color})
                    self.assertEqual(translated_pads(self.old, self.idle, reads), points if delta < 45 else ())

    def test_a_second_fade_or_ambiguous_color_withholds_registration(self):
        _, reads = self.samples({0: (0, 114, 0), 2: (0, 0, 238)})
        self.assertEqual(translated_pads(self.old, self.idle, reads), ())
        points, reads = self.samples({0: (0, 105, 0), 1: (0, 80, 0)})
        ambiguous = (self.idle[0], (0, 80, 0), *self.idle[2:])
        self.assertEqual(translated_pads(self.old, ambiguous, reads), ())

    def test_four_measured_centers_must_move_together(self):
        points, reads = self.samples({0: (1, 114, 9)})
        rgb = reads.pop(points[0])
        self.assertEqual(translated_pads(self.old, self.idle, reads), ())
        reads[(points[0][0] + 4, points[0][1])] = rgb
        self.assertEqual(translated_pads(self.old, self.idle, reads), ())
        reads[points[0]] = rgb
        self.assertEqual(translated_pads(self.old, self.idle, reads), ())

    def test_two_sources_cannot_claim_the_same_tight_match(self):
        points, reads = self.samples({0: self.idle[1]})
        self.assertEqual(translated_pads(self.old, self.idle, reads), ())
