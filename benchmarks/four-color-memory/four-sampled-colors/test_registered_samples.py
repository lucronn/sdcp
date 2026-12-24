from io import BytesIO
from random import Random
import unittest
from unittest.mock import patch

from PIL import Image

from flash_sequence import sample_registered_pads, thumbnail


class RegisteredSamplesTest(unittest.TestCase):
    def test_native_colors_equal_full_filter_on_textures_edges_and_odd_sizes(self):
        rng = Random(3841)
        for size in ((89, 91), (240, 240), (407, 343), (851, 749), (1512, 982), (971, 1363)):
            with self.subTest(size=size):
                image = Image.frombytes("RGB", size, rng.randbytes(size[0] * size[1] * 3))
                stream = BytesIO()
                image.save(stream, "JPEG", quality=87, subsampling=2)
                jpeg = stream.getvalue()
                whole = thumbnail(jpeg).convert("RGB")
                width, height = whole.size
                for _ in range(5):
                    pads = ((0, 0), (width-1, height-1),
                            (rng.randrange(width), rng.randrange(height)),
                            (rng.randrange(width), rng.randrange(height)))
                    self.assertEqual(sample_registered_pads(jpeg, size, whole.size, pads),
                                     tuple(whole.getpixel(p) for p in pads))

    def test_unsupported_camera_or_geometry_requires_full_picture(self):
        size = (320, 280)
        image = Image.new("RGB", size, "#4397a1")
        pads = ((12, 12), (18, 73), (111, 19), (99, 73))
        for progressive in (False, True):
            stream = BytesIO()
            image.save(stream, "JPEG", progressive=progressive)
            jpeg = stream.getvalue()
            target = thumbnail(jpeg).size
            if progressive:
                self.assertIsNone(sample_registered_pads(jpeg, size, target, pads))
            else:
                self.assertIsNone(sample_registered_pads(jpeg, (322, 280), target, pads))
                self.assertIsNone(sample_registered_pads(jpeg, size, (137, 120), pads))
                with patch("jpeg_rows._decoder", return_value=None):
                    self.assertIsNone(sample_registered_pads(jpeg, size, target, pads))
