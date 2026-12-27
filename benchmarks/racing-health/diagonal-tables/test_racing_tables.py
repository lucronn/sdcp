"""Match every byte of the published color classifier, including dark diagonals."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from PIL import Image

import agent


class RacingTableTests(TestCase):
    def test_all_channel_pairs(self):
        high, low = np.ogrid[:256, :256]
        rg = (1 | 2*(low-high > 2) | 4*((low < 65) & (high < 65)) | 8*(low-high > 55)
              | 16*(high-low > 10) | 32*(high-low > 40) | 64*(low-high > 42))
        gb = (1 | 2*(high-low > 52) | 4*(high < 65) | 8*(low-high > 85)
              | 16*(low-high > 50) | 32 | 64*(low-high > 65))
        rb = (1 | 32)*(high-low > 80) | 2 | 4 | 8 | 16 | 64
        expected = np.stack((rg, gb, rb)).astype(np.uint8)
        tables = agent.race_color_tables()
        self.assertIs(agent.race_color_tables(), tables)
        np.testing.assert_array_equal(np.frombuffer(tables, np.uint8), expected.ravel())

    def test_fallback_without_classifier(self):
        patchwork = Image.new("RGB", (2, 1))
        patchwork.putdata([(64, 64, 64), (65, 64, 64)])
        with patch.object(agent.change_scan, "label_reader", return_value=None), \
                patch.object(agent, "race_color_tables") as tables:
            self.assertEqual(agent.race_colors(patchwork).car.tobytes(), bytes((255, 0)))
        tables.assert_not_called()
