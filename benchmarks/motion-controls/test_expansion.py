"""Check hazard expansion against the original five-by-five maximum."""
from pathlib import Path
from random import Random
import sys
import unittest
from unittest.mock import patch

from PIL import Image, ImageFilter


class HazardExpansion(unittest.TestCase):
    def check(self, mask):
        original = mask.tobytes()
        expected = mask.filter(ImageFilter.MaxFilter(5))
        result = targeting.connect_hazards(mask)
        self.assertEqual((result.size, result.mode), (mask.size, mask.mode))
        self.assertEqual(result.tobytes(), expected.tobytes())
        self.assertEqual(mask.tobytes(), original)

    def test_narrow_and_full_masks(self):
        self.assertIsNotNone(targeting.np)
        rng = Random(154341)
        for size in ((1, 1), (1, 8), (2, 3), (4, 5), (5, 4), (7, 11), (480, 384)):
            for _ in range(6):
                self.check(Image.frombytes("L", size, rng.randbytes(size[0] * size[1])))

    def test_does_not_wrap_or_expand_past_radius(self):
        for point in ((0, 0), (0, 6), (8, 0), (8, 6), (4, 3)):
            mask = Image.new("L", (9, 7))
            mask.putpixel(point, 255)
            self.check(mask)

    def test_separated_tips_and_overlaps(self):
        for gap in range(1, 10):
            mask = Image.new("L", (19, 13))
            mask.paste(255, (2, 2, 5, 5))
            mask.paste(255, (5 + gap, 6, 8 + gap, 9))
            self.check(mask)

    def test_portable_path(self):
        with patch.object(targeting, "np", None):
            self.check(Image.frombytes("L", (16, 16), bytes(range(256))))

    def test_only_dim_sparse_edges_qualify_as_fringe(self):
        image = Image.new("HSV", (18, 18), (0, 0, 32))
        mask = Image.new("L", image.size)
        box = (7, 7, 11, 11)
        for i in range(4):
            mask.putpixel((i + 7, i + 7), 255)
            image.putpixel((i + 7, i + 7), (172, 180, 80))
        self.assertFalse(targeting.faint_fringe(image, mask, box))
        image.paste((145, 230, 250), (11, 0, 18, 18))
        self.assertTrue(targeting.faint_fringe(image, mask, box))
        image.putpixel((9, 9), (172, 180, 164))
        self.assertFalse(targeting.faint_fringe(image, mask, box))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(name).resolve()) for name in sys.argv[1:3]]
    import targeting
    unittest.main(argv=sys.argv[:1])
