import threading
import unittest
from unittest.mock import Mock, patch

import menu_readback as menu


class IndependentViews(unittest.TestCase):
    def setUp(self):
        self.primary = Mock()
        self.secondary = Mock()
        menu.stable_text.cache_clear()
        self.addCleanup(menu.stable_text.cache_clear)

    def run_views(self, read, secondary_ready=True):
        with patch.object(menu, "worker", side_effect=lambda companion=False: self.secondary if companion else self.primary), \
             patch.object(menu, "ready", side_effect=lambda r: r is self.primary or secondary_ready), \
             patch.object(menu, "read_view", side_effect=read):
            return menu.stable_text((1, 1), b"\x23")

    def test_concurrent_views_require_agreement(self):
        barrier = threading.Barrier(2)
        def read(reader, raw, size, contrast):
            self.assertIs(reader, self.secondary if contrast else self.primary)
            barrier.wait(timeout=2)
            return "open file" if contrast else "open page"
        self.assertIsNone(self.run_views(read))

    def test_failed_companion_repeats_on_primary(self):
        def read(reader, raw, size, contrast):
            if reader is self.secondary:
                raise EOFError("companion exited")
            return "open file" if not contrast else "open page"
        self.assertIsNone(self.run_views(read))

    def test_single_worker_reads_both_views(self):
        calls = []
        def read(reader, raw, size, contrast):
            calls.append((reader, contrast))
            return "open file"
        self.assertEqual(self.run_views(read, secondary_ready=False), "open file")
        self.assertEqual(calls, [(self.primary, False), (self.primary, True)])

    def test_weak_companion_is_a_veto(self):
        def read(reader, raw, size, contrast):
            return None if contrast else "open file"
        self.assertIsNone(self.run_views(read))
