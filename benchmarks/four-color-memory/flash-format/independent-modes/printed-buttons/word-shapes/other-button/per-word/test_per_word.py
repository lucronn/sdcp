import unittest

from button_print import rules_out_words


class LocalWordEvidence(unittest.TestCase):
    def test_unknown_neighbors_leave_a_complete_rival_word(self):
        votes = [(None,"lake","mode"),("quiet","lake","mode"),(None,"lake",None),
                 ("qujet","lake","mode"),("quiet","lake",None)]
        self.assertTrue(rules_out_words(votes,"open field mode"))

    def test_missing_or_changed_middle_word_withholds_exclusion(self):
        for loss in ((None,None,"mode"),(None,"lakes","mode"),("quietlake","mode")):
            with self.subTest(loss=loss):
                self.assertFalse(rules_out_words([(None,"lake","mode")]*4+[loss], "open field mode"))

    def test_partial_target_and_close_neighbor_supply_no_exclusion(self):
        self.assertFalse(rules_out_words([(None,"field",None)]*5, "open field mode"))
        self.assertFalse(rules_out_words([(None,"fie|d",None)]*5, "open fiend mode"))
