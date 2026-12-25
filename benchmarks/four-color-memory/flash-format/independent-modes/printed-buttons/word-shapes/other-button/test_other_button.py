import unittest

from button_print import rules_out_label


class RivalWordTests(unittest.TestCase):
    def test_stable_word_excludes_a_visually_different_request(self):
        readings = ["quiet lake mode"] * 4 + ["qujet lake mode"]
        self.assertTrue(rules_out_label(readings, "open field mode"))

    def test_one_missing_reading_or_word_boundary_keeps_the_rival(self):
        self.assertFalse(rules_out_label(["quiet lake mode"] * 4 + [""], "open field mode"))
        self.assertFalse(rules_out_label(["quiet lake mode"] * 4 + ["quietlake mode"], "open field mode"))

    def test_almost_matching_words_do_not_exclude_the_rival(self):
        for word in ("ca|m", "palm", "call", "clam"):
            with self.subTest(word=word):
                self.assertFalse(rules_out_label([word+" mode"] * 5, "calm mode"))

    def test_ambiguous_initial_stroke_cannot_contradict_l_or_i(self):
        self.assertFalse(rules_out_label(["|amp mode"] * 5, "lime mode"))
        self.assertFalse(rules_out_label(["|amp mode"] * 5, "idle mode"))
