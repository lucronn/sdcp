import unittest

from button_print import minimum_letter_edits, rules_out_words


class StableSpelling(unittest.TestCase):
    def test_shared_initial_and_ambiguous_end(self):
        cuts = [(None, "poo|", None)] * 5
        self.assertGreaterEqual(minimum_letter_edits("poo|", "plain"), 3)
        self.assertTrue(rules_out_words(cuts, "open plain mode"))

    def test_all_words_contribute_but_unknown_words_do_not(self):
        cuts = [("trees", "car", None)] * 5
        self.assertTrue(rules_out_words(cuts, "tree cure blue"))
        self.assertFalse(rules_out_words(cuts[:4] + [("trees", None, None)], "tree cure blue"))

    def test_word_count_and_length_must_be_stable(self):
        self.assertFalse(rules_out_words([("palm", "made")] * 5, "park mode"))
        self.assertFalse(rules_out_words([("poo|",)] * 4 + [("po", "o|")], "plain"))

    def test_close_spellings_and_ambiguous_stems(self):
        self.assertEqual(minimum_letter_edits("|i|y", "lily"), 0)
        self.assertEqual(minimum_letter_edits("|i|y", "iily"), 0)
        self.assertEqual(minimum_letter_edits("trai|", "trial"), 2)
        for seen in ("pan", "plan", "plains"):
            self.assertFalse(rules_out_words([(seen,)] * 5, "plain"))
