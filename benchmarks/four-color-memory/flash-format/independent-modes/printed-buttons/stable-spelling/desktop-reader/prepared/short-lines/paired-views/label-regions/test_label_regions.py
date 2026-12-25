from io import BytesIO
import random
import unittest
from unittest.mock import patch

from PIL import Image
import jpeg_rows
from button_print import label_regions


def photograph(size=(107, 97), fmt="JPEG", **options):
    pixels = random.Random(2084).randbytes(size[0]*size[1]*3)
    raw = BytesIO()
    Image.frombytes("RGB", size, pixels).save(raw, fmt, **options)
    return raw.getvalue()


class LabelRegions(unittest.TestCase):
    def test_odd_edges_overlapping_unsorted_and_repeated(self):
        data = photograph(subsampling=2, quality=91)
        boxes = [(49, 78, 107, 97), (1, 3, 18, 24), (8, 16, 16, 34),
                 (0, 0, 1, 1), (1, 3, 18, 24), (106, 30, 107, 31)]
        result = jpeg_rows.read_regions(data, 107, 97, boxes)
        self.assertIsNotNone(result)
        with Image.open(BytesIO(data)) as im:
            for view, box in zip(result, boxes, strict=True):
                self.assertEqual(view.size, im.crop(box).size)
                self.assertEqual(view.tobytes(), im.crop(box).tobytes())

    def test_unsupported_formats_use_original_pixels(self):
        for data in (photograph(subsampling=0), photograph(progressive=True), photograph(fmt="PNG")):
            with self.subTest(data=data[:6]):
                self.assertIsNone(jpeg_rows.read_regions(data, 107, 97, [(2, 1, 84, 29)]))
                face = (2, 1, 84, 29)
                box = (9, 6, 77, 24)
                with Image.open(BytesIO(data)) as source:
                    expected = source.crop(box).convert("L")
                region, = label_regions(data, (107, 97), [face])
                self.assertEqual(region.size, expected.size)
                self.assertEqual(region.tobytes(), expected.tobytes())

    def test_missing_decoder_uses_original_pixels(self):
        data = photograph(subsampling=2)
        with patch.object(jpeg_rows, "_decoder", return_value=None):
            region, = label_regions(data, (107, 97), [(2, 1, 84, 29)])
        with Image.open(BytesIO(data)) as source:
            self.assertEqual(region.tobytes(), source.crop((9, 6, 77, 24)).convert("L").tobytes())

    def test_unsupported_geometry_or_budget(self):
        data = photograph(subsampling=2)
        for boxes in ([], [(0, 0, 4, 3)]*17, [(1, 1, 0, 2)], [(0, 0, 108, 97)], [(True, 1, 2, 3)]):
            self.assertIsNone(jpeg_rows.read_regions(data, 107, 97, boxes))
        self.assertIsNone(jpeg_rows.read_regions(data, 107, 96, [(0, 0, 4, 3)]))
        self.assertIsNone(jpeg_rows.read_regions(data, 4096, 4096, [(0, 0, 2048, 2048)]))
