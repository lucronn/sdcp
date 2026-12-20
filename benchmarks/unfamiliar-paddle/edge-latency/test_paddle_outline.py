import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageFilter

import paddle


class CourtOutlineTests(unittest.TestCase):
    def test_threshold_touches_the_visible_boundary(self):
        for size in ((1, 1), (1, 5), (7, 1), (2, 2), (9, 7)):
            for difference in (0, 34, 35, 36, 255):
                light = Image.new("L", size, 0)
                light.putpixel((0, 0), difference)
                for image in (light, ImageChops.invert(light)):
                    expected = ImageChops.subtract(
                        image.filter(ImageFilter.MaxFilter(3)),
                        image.filter(ImageFilter.MinFilter(3)),
                    ).point([255 if value >= 35 else 0 for value in range(256)])
                    with self.subTest(size=size, difference=difference):
                        self.assertEqual(paddle.court_outline(image).tobytes(), expected.tobytes())
                        with patch.object(paddle, "np", None):
                            self.assertEqual(paddle.court_outline(image).tobytes(), expected.tobytes())
