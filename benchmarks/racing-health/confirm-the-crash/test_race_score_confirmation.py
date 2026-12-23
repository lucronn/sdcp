import unittest
from PIL import ImageDraw

from agent import RaceScroll
from test_race_result_retry import menu


def other_result():
    card = menu(second_digit=True)
    ImageDraw.Draw(card).rectangle((170, 90, 176, 99), outline=255)
    return card


def finish(scroll, card):
    scroll.saw_car = True
    scroll.observe_menu(card)


class ConfirmRaceScoreTests(unittest.TestCase):
    def test_different_results_replace_the_previous_signature(self):
        scroll = RaceScroll()
        scroll.observe_menu(menu())
        finish(scroll, menu(second_digit=True))
        finish(scroll, other_result())
        self.assertFalse(scroll.retry_clearance)
        finish(scroll, other_result())
        self.assertTrue(scroll.retry_clearance)

    def test_invalid_result_between_matching_scores_breaks_the_chain(self):
        for card in (menu(), menu(second_digit=True, label=False)):
            with self.subTest(card=card.getbbox()):
                scroll = RaceScroll()
                scroll.observe_menu(menu())
                finish(scroll, other_result())
                self.assertIsNotNone(scroll.previous_result)
                finish(scroll, card)
                self.assertIsNone(scroll.previous_result)
                finish(scroll, other_result())
                self.assertFalse(scroll.retry_clearance)
                finish(scroll, other_result())
                self.assertTrue(scroll.retry_clearance)

    def test_another_menu_image_is_not_an_independent_driven_life(self):
        scroll = RaceScroll()
        scroll.observe_menu(menu())
        finish(scroll, other_result())
        signature = scroll.previous_result
        for card in (other_result(), menu(), other_result()):
            scroll.observe_menu(card)
        self.assertEqual(scroll.previous_result, signature)
        self.assertFalse(scroll.retry_clearance)
        finish(scroll, other_result())
        self.assertTrue(scroll.retry_clearance)
