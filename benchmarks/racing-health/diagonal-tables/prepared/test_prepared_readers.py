"""Check the optional reader bindings independently of any game input."""
from functools import lru_cache
from unittest import TestCase
from unittest.mock import Mock, patch

import agent
import jpeg_rows


class PreparedReaderTests(TestCase):
    def test_startup_binds_readers_and_keeps_tables_lazy(self):
        readers = (jpeg_rows._decoder, agent.change_scan.label_reader, agent.change_scan.plane_reader)
        for read in readers:
            read.cache_clear()
            self.addCleanup(read.cache_clear)
        with patch.object(agent, "race_color_tables") as tables, patch.object(jpeg_rows, "read_frame") as frame:
            agent.Agent()
        frame.assert_not_called()
        tables.assert_not_called()
        for read in readers:
            self.assertEqual(read.cache_info().currsize, 1)
            before = read.cache_info().hits
            self.assertIsNotNone(read())
            self.assertEqual(read.cache_info().hits, before + 1)

    def test_unavailable_readers_can_recover(self):
        for module, name in ((jpeg_rows, "_decoder"), (agent.change_scan, "label_reader"),
                             (agent.change_scan, "plane_reader")):
            ready = object()
            read = lru_cache(maxsize=1)(Mock(side_effect=[None, ready]))
            with self.subTest(name=name), patch.object(module, name, read):
                agent.prepare_pixel_readers()
                self.assertEqual(read.cache_info().currsize, 0)
                self.assertIs(read(), ready)

    def test_optional_imports(self):
        with patch.dict("sys.modules", {"jpeg_rows": None}), patch.object(agent, "np", None), \
                patch.object(agent.change_scan, "label_reader") as labels:
            agent.prepare_pixel_readers()
        labels.assert_not_called()
