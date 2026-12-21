import unittest
from unittest.mock import patch

import agent
from PIL import Image


class NumberTileCacheTests(unittest.TestCase):
    def setUp(self):
        agent.read_rgb_merge_tile.cache_clear()

    def test_changed_pixels_dimensions_and_unreadable_values(self):
        image = Image.new("RGB", (8, 8), "#a79c86")
        with patch.object(agent, "slide_number", side_effect=[None, 2, 3]) as read:
            self.assertIsNone(agent.read_merge_tile(image, (0, 0, 4, 6)))
            self.assertIsNone(agent.read_merge_tile(image, (1, 1, 5, 7)))
            self.assertEqual(agent.read_merge_tile(image, (0, 0, 6, 4)), 2)
            image.putpixel((0, 0), (1, 2, 3))
            self.assertEqual(agent.read_merge_tile(image, (0, 0, 4, 6)), 3)
            self.assertEqual(read.call_count, 3)

    def test_size_limit_and_eviction(self):
        with patch.object(agent, "slide_number", return_value=1) as read:
            for i in range(65):
                agent.read_merge_tile(Image.new("RGB", (3, 3), (i, 0, 0)), (0, 0, 3, 3))
            self.assertEqual(agent.read_rgb_merge_tile.cache_info().currsize, 64)
            agent.read_merge_tile(Image.new("RGB", (3, 3)), (0, 0, 3, 3))
            large = Image.new("RGB", (129, 3))
            for _ in range(2):
                self.assertEqual(agent.read_merge_tile(large, (0, 0, 129, 3)), 1)
            self.assertEqual(read.call_count, 68)


if __name__ == "__main__":
    unittest.main()
