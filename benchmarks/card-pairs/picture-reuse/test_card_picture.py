import unittest
from io import BytesIO
from unittest.mock import Mock

from PIL import Image

from agent import game_thumbnail
from card_pairs import CardPairs, sample


def jpeg(color):
    picture = Image.new("RGB", (140, 100), color)
    stream = BytesIO()
    picture.save(stream, format="JPEG")
    return stream.getvalue()


class CardPictureTest(unittest.TestCase):
    def test_equal_buffers_and_reused_mutable_transport(self):
        reader = CardPairs()
        decode = Mock(wraps=game_thumbnail)
        first = bytearray(jpeg("red"))
        image = reader.thumbnail(first, decode)
        self.assertIs(reader.thumbnail(memoryview(first), decode), image)
        self.assertEqual(decode.call_count, 1)
        first[:] = jpeg("blue")
        blue = reader.thumbnail(first, decode)
        self.assertIsNot(blue, image)
        self.assertGreater(blue.getpixel((0, 0))[2], 245)
        self.assertEqual(decode.call_count, 2)

    def test_new_layout_or_backs_invalidate_classification(self):
        reader = CardPairs()
        image = reader.thumbnail(jpeg("white"), game_thumbnail)
        reader.layout = [(20, 20, 60, 60)]
        reader.backs = [sample(image, reader.layout[0])]
        samples, covered = reader.read_board(image)
        self.assertEqual(covered, {0})
        self.assertIs(reader.read_board(image)[0], samples)
        reader.backs = [reader.backs[0] * 0]
        self.assertEqual(reader.read_board(image)[1], set())
        reader.layout = [(40, 40, 80, 80)]
        other, _ = reader.read_board(image)
        self.assertIsNot(samples, other)
        different = reader.thumbnail(jpeg("black"), game_thumbnail)
        self.assertEqual(reader.read_board(different)[1], {0})
