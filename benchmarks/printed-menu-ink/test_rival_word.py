from unittest import TestCase
from unittest.mock import Mock, patch
from PIL import Image

import agent
import menu_readback as menu
from ocr_client import Word

GOAL = "repeat the growing pattern of flashing pads in order."


def word(text, confidence, x):
    return Word((1,), text, confidence, (x, 12, 18, 21))


class RivalEvidence(TestCase):
    def setUp(self):
        self.gray = Image.new("L", (80, 25), 180)
        self.faces = [(self.gray, "", (.25,.5)), (self.gray, "", (.75,.5))]

    def excludes(self, a, b, rechecked=()):
        with patch.object(menu, "worker", return_value=Mock()), patch.object(menu, "ready", return_value=True), \
             patch.object(menu, "recognize", side_effect=(a,b)), patch("ocr_client.confirm_words", return_value=rechecked):
            return menu.excludes_rival(self.gray, "reset zoom")

    def test_positive_stays_exact_and_unique(self):
        with patch.object(menu, "stable_text", side_effect=[None, None]), patch.object(menu, "excludes_rival") as rival:
            self.assertIsNone(menu.resolve(self.faces,"reset zoom"))
            rival.assert_not_called()
        with patch.object(menu, "stable_text", side_effect=["reset zoom", None]), patch.object(menu, "excludes_rival",return_value=True):
            self.assertEqual(menu.resolve(self.faces,"reset zoom"),(.25,.5))
        with patch.object(menu, "stable_text", side_effect=["reset zoom","reset zoom"]):
            self.assertIsNone(menu.resolve(self.faces,"reset zoom"))

    def test_disagreement_or_shifted_word_cannot_exclude(self):
        a=[word("reset",91,18), word("view",95,75)]
        for b in ([word("reset",92,18),word("view",93,118)],
                  [word("reset",92,18),word("zoom",93,75)], [word("view",93,75)]):
            self.assertFalse(self.excludes(a,b))
        self.assertTrue(self.excludes(a,a))
        weak=[a[0],word("view",72,75)]
        self.assertFalse(self.excludes(a,weak,weak[1:]))
        self.assertTrue(self.excludes(a,weak,a[1:]))

    def test_stems_and_possible_optical_rival(self):
        self.faces[1]=(self.gray,"reset zoom",(.75,.5))
        with patch.object(menu,"stable_text",side_effect=["reset zoom",None]),patch.object(menu,"excludes_rival") as rival:
            self.assertIsNone(menu.resolve(self.faces,"reset zoom"))
            rival.assert_not_called()
        with patch.object(menu,"ready",return_value=True),patch.object(menu,"recognize",return_value=[word("file",95,18)]):
            self.assertFalse(menu.excludes_rival(self.gray, "fiie"))

    def test_brief_names_the_button_and_rejects_two_names(self):
        from flash_sequence import MenuGrowingPattern
        for sentence in ('click the button labeled "close panel" to start.',
                         "tap button labelled 'close panel' to begin.", 'click easy mode to start.'):
            game=agent.UnfamiliarGame()
            game.configure(sentence+" click the colored pads in order.",GOAL)
            self.assertIsInstance(game.flash,MenuGrowingPattern)
        for sentence in ('click anywhere to start.', 'click the button labeled "close panel\' to start.',
                         'click easy mode to start. click the button labeled "close panel" to begin.'):
            game=agent.UnfamiliarGame()
            game.configure(sentence+" click the colored pads in order.",GOAL)
            self.assertIsNone(game.flash)
