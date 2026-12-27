from io import BytesIO
import random
import unittest

from PIL import Image, ImageChops, ImageDraw

from jpeg_rows import read_half_contrast


def encode(picture, **options):
    stream = BytesIO()
    picture.save(stream, "JPEG", quality=95, subsampling=2, **options)
    return stream.getvalue()


def reference(data, high=0, low=2, threshold=45):
    with Image.open(BytesIO(data)) as source:
        half = source.convert("RGB").resize((source.width // 2, source.height // 2), Image.Resampling.BILINEAR)
    planes = half.split()
    box = ImageChops.subtract(planes[high], planes[low]).point(lambda x: 255 if x > threshold else 0).getbbox()
    return box, half.crop(box).tobytes() if box else None


class RepeatedCameraRowsTests(unittest.TestCase):
    def check(self, picture):
        data = encode(picture)
        for high, low, threshold in ((0, 2, 45), (2, 1, 1), (1, 0, 128), (0, 1, 255)):
            expected = reference(data, high, low, threshold)
            result = read_half_contrast(data, *picture.size, high, low, threshold)
            self.assertIsNotNone(result)
            box, actual = result
            with self.subTest(size=picture.size, channels=(high, low), threshold=threshold):
                self.assertEqual((box, actual.tobytes() if actual else None), expected)

    def test_edge_windows_empty_and_full_crops(self):
        for size in ((4, 4), (6, 4), (16, 6), (18, 18), (68, 42)):
            for color in ((27, 27, 27), (230, 10, 0)):
                self.check(Image.new("RGB", size, color))

    def test_changes_at_the_start_middle_and_end_of_an_equal_run(self):
        for head, tail in ((0, 0), (1, 2), (8, 5), (31, 0), (0, 39), (3, 1)):
            image = Image.new("RGB", (94, 64), (18, 18, 18))
            draw = ImageDraw.Draw(image)
            draw.rectangle((13, head, 73, 63-tail), fill=(224, 80, 23))
            draw.line((35, 31, 61, 31), fill=(23, 195, 123))
            image.putpixel((54, 48), (17, 32, 240))
            self.check(image)

    def test_distinct_rows_through_the_four_row_ring(self):
        rng = random.Random(43)
        self.check(Image.frombytes("RGB", (88, 66), rng.randbytes(88*66*3)))

    def test_fallback_signal(self):
        image = Image.new("RGB", (64, 64), (145, 53, 28))
        self.assertIsNone(read_half_contrast(encode(image, progressive=True), 64, 64, 0, 2, 45))
        self.assertIsNone(read_half_contrast(encode(image), 64, 60, 0, 2, 45))
