import unittest
from PIL import Image, ImageDraw
from agent import solid_racing_marks


class SolidRacingMarksTests(unittest.TestCase):
    def test_particles_and_tiny_strokes_leave_no_road_object(self):
        mask = Image.new('L', (256, 256))
        draw = ImageDraw.Draw(mask)
        draw.rectangle((124, 178, 126, 180), fill=255)
        draw.line((140, 175, 151, 188), fill=255, width=2)
        self.assertIsNone(solid_racing_marks(mask).getbbox())

    def test_real_pixel_edges_and_clipped_squares_survive(self):
        mask = Image.new('L', (256, 256))
        draw = ImageDraw.Draw(mask)
        for box in ((0, 122, 6, 130), (138, 170, 145, 177), (189, 247, 204, 255)):
            draw.rectangle(box, fill=255)
        draw.point((146, 176), fill=255)
        self.assertEqual(solid_racing_marks(mask).tobytes(), mask.tobytes())
        # The blur extends the outermost image pixel. A three-column object
        # clipped at the left edge has support; the same width in the interior does not.
        clipped = Image.new('L', (256, 256))
        draw = ImageDraw.Draw(clipped)
        draw.rectangle((0, 50, 2, 59), fill=255)
        draw.rectangle((20, 50, 22, 59), fill=255)
        self.assertEqual(solid_racing_marks(clipped).getbbox(), (0, 50, 3, 60))

    def test_filter_preserves_the_source_and_adds_no_pixels(self):
        mask = Image.new('L', (256, 256))
        draw = ImageDraw.Draw(mask)
        draw.rectangle((50, 60, 57, 67), fill=255)
        draw.point((148, 172), fill=255)
        before = mask.tobytes()
        result = solid_racing_marks(mask)
        self.assertEqual(mask.tobytes(), before)
        self.assertEqual(result.histogram()[255], 64)
        self.assertTrue(all(value <= original for value, original in zip(result.tobytes(), before)))
