import unittest
import numpy as np
from moving_lanes import LearnedColor, color_distance


class LearnedColorTests(unittest.TestCase):
    def test_all_byte_values_at_integer_and_fractional_boundaries(self):
        field = np.empty((3, 256, 3), dtype=np.int16)
        for center in ((0, 254, 255), (127, 128.5, 65), (.5, 211, 43.5)):
            for channel in range(3):
                field[:] = np.rint(center).astype(np.int16)
                field[:,:,channel] = np.arange(256, dtype=np.int16)
                for outside in (False, True):
                    gate = LearnedColor(center, outside=outside)
                    for picture in (field, field[::2,3:250], field[::-1], field.astype(np.uint8)):
                        distance = color_distance(picture,center)
                        expected = distance>44 if outside else distance<44
                        np.testing.assert_array_equal(gate.mask(picture), expected)
                        saved = gate.scan
                        gate.scan = None
                        np.testing.assert_array_equal(gate.mask(picture), expected)
                        gate.scan = saved

    def test_results_are_independent_writable_masks(self):
        data = np.full((5,7,3), 142, dtype=np.int16)
        sensor = LearnedColor([142]*3)
        result = sensor.mask(data)
        result[:] = False
        self.assertTrue(sensor.mask(data).all())
