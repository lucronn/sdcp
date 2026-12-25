"""Keep optically ambiguous strokes visible to the label selector."""
import unittest

from button_print import label_match


class WordShapeTests(unittest.TestCase):
    def test_dotted_letter_does_not_support_an_unbroken_stem(self):
        self.assertEqual(label_match("mild wind", "mlld wind"), (False, False))
        self.assertEqual(label_match("mi|d wind", "mild wind"), (True, True))

    def test_unbroken_stem_could_be_an_uppercase_i_on_another_button(self):
        self.assertEqual(label_match("fie|d", "fieid"), (True, False))
        self.assertEqual(label_match("|ce", "ice"), (True, True))

    def test_letter_inventory_cannot_erase_a_word_boundary(self):
        self.assertEqual(label_match("ca|mwater", "calm water"), (False, False))
        self.assertEqual(label_match("ca|m water", "calmwater"), (False, False))
