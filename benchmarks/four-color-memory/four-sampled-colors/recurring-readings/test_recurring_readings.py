import unittest
from unittest.mock import patch

from flash_sequence import AddedLightSequence, MAX_REGISTERED_JPEG_BYTES


class RegisteredReadingsTest(unittest.TestCase):
    def reader(self):
        reader = AddedLightSequence(None, None)
        reader.viewport = (1512, 982)
        reader.size = (140, 91)
        reader.pads = ((5, 6), (9, 6), (5, 10), (9, 10))
        return reader

    def test_recurrence_requires_exact_bytes_and_geometry(self):
        reader = self.reader()
        first = b"first picture"
        copy = memoryview(first).tobytes()
        with patch("flash_sequence.sample_registered_pads", side_effect=lambda jpeg, *geometry: (jpeg, geometry)) as sample:
            original = reader.registered_values(first)
            reader.registered_values(b"another")
            self.assertEqual(reader.registered_values(copy), original)
            self.assertEqual(sample.call_count, 2)
            reader.pads = tuple((x + 1, y) for x, y in reader.pads)
            self.assertNotEqual(reader.registered_values(copy), original)
            reader.size = (140, 92)
            reader.registered_values(copy)
            reader.viewport = (1512, 983)
            reader.registered_values(copy)
            self.reader().registered_values(copy)
            self.assertEqual(sample.call_count, 6)

    def test_unsuccessful_mutable_and_oversized_reads_take_the_normal_path(self):
        reader = self.reader()
        sample_value = ((1, 2, 3),) * 4
        with patch("flash_sequence.sample_registered_pads", return_value=None) as sample:
            self.assertIsNone(reader.registered_values(b"try again"))
            sample.return_value = sample_value
            self.assertEqual(reader.registered_values(b"try again"), sample_value)
            for data in (bytearray(b"mutable"), bytes(MAX_REGISTERED_JPEG_BYTES+1)):
                self.assertEqual(reader.registered_values(data), sample_value)
                self.assertEqual(reader.registered_values(data), sample_value)
            self.assertEqual(len(reader.registered_readings), 1)
            self.assertEqual(sample.call_count, 6)

    def test_least_recent_reading_is_evicted_at_eight(self):
        reader = self.reader()
        with patch("flash_sequence.sample_registered_pads", return_value=((1, 2, 3),) * 4) as sample:
            for i in range(8):
                reader.registered_values(bytes([i]))
            reader.registered_values(bytes([0]))
            reader.registered_values(bytes([8]))
            reader.registered_values(bytes([0]))
            self.assertEqual(sample.call_count, 9)
            reader.registered_values(bytes([1]))
            self.assertEqual(sample.call_count, 10)
            self.assertEqual(len(reader.registered_readings), 8)
