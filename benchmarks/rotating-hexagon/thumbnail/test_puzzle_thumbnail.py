from io import BytesIO
from random import Random
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from agent import game_thumbnail
from jpeg_rows import PuzzleThumbnail


class PuzzleThumbnailTest(TestCase):
    def test_pixels_across_edges_tiles_and_reused_rows(self):
        reader = PuzzleThumbnail.create()
        self.assertIsNotNone(reader)
        size = (400, 350)
        image = Image.frombytes('RGB', size, Random(312).randbytes(3 * size[0] * size[1]))
        original = reader.resize(image, (256, 224))
        self.assertEqual(original.tobytes(), image.resize((256, 224), Image.Resampling.BILINEAR).tobytes())
        preserved = original.tobytes()
        for point in [(0, 0), (399, 349), (24, 25), (25, 24), (374, 324), (7, 349)]:
            before = image.getpixel(point)
            image.putpixel(point, tuple(255 - x for x in before))
            ref = image.resize((256, 224), Image.Resampling.BILINEAR)
            self.assertEqual(reader.resize(image, ref.size).tobytes(), ref.tobytes())
            self.assertEqual(reader.resize(image, ref.size).tobytes(), ref.tobytes())
        self.assertEqual(original.tobytes(), preserved)

    def test_other_geometry_modes_and_error_recovery(self):
        reader = PuzzleThumbnail.create()
        for size, mode, fmt in [((800, 700), 'RGB', 'JPEG'), ((650, 430), 'RGB', 'JPEG'),
                                ((400, 350), 'L', 'PNG'), ((800, 700), 'RGB', 'JPEG')]:
            image = Image.new(mode, size, 73)
            encoded = BytesIO()
            image.save(encoded, fmt)
            data = encoded.getvalue()
            self.assertEqual(game_thumbnail(data, 256, reader).tobytes(), game_thumbnail(data, 256).tobytes())
        with patch.object(reader, 'function', return_value=0):
            self.assertEqual(game_thumbnail(data, 256, reader).tobytes(), game_thumbnail(data, 256).tobytes())
        self.assertIsNone(reader.previous)
        self.assertEqual(game_thumbnail(data, 256, reader).tobytes(), game_thumbnail(data, 256).tobytes())
        with patch('jpeg_rows._decoder', return_value=None):
            self.assertIsNone(PuzzleThumbnail.create())
