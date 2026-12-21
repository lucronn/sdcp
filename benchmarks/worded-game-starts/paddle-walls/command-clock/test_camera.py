import unittest

import numpy as np
from PIL import Image

from camera import RailCamera, runs
from compare import HERE, PREVIOUS


class CourtRegistrationTests(unittest.TestCase):
    def test_existing_views_are_pixel_identical(self):
        for layout in "ABCD":
            folder = PREVIOUS / "enclosed-paddle" / (layout + "-court")
            with (
                self.subTest(layout=layout),
                Image.open(folder / "opening.jpg") as image,
            ):
                offset = (image.width - 1024) // 2
                old = image.crop((offset, 0, offset + 1024, 768))
                registered = RailCamera.read(image).apply(image)
                self.assertTrue(np.array_equal(old, registered))

    def test_fresh_court_lines_and_spare_paddles_land_at_reference_positions(self):
        with Image.open(HERE / "E-trial/opening.jpg") as image:
            camera = RailCamera.read(image)
            self.assertAlmostEqual(camera.scale, 17 / 14)
            a = np.asarray(camera.apply(image), dtype=np.int16)
        for x in (338, 408, 478, 548, 618, 686):
            bands = runs(np.ptp(a[160:240, x], axis=1) > 60)
            self.assertEqual(len(bands), 5)
            for (low, high), y in zip(bands, (173, 187, 201, 215, 229), strict=True):
                self.assertLessEqual(low + 160, y - 3)
                self.assertGreaterEqual(high + 160, y + 3)
        for x in (394, 420, 446):
            hud = a[65:70, x]
            self.assertTrue((hud[:, 0] - hud[:, 1] > 45).all())
            self.assertTrue((hud[:, 0] - hud[:, 2] > 95).all())

    def test_reject_unequal_rail_scales(self):
        with Image.open(HERE / "E-trial/opening.jpg") as image:
            with self.assertRaises(ValueError):
                RailCamera.read(image.resize((image.width, 700)))
