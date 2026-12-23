from pathlib import Path
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw
from agent import Agent, RaceScroll


def menu(*, second_digit=False, label=True):
    mask = Image.new('L', (256, 256))
    draw = ImageDraw.Draw(mask)
    if label:
        draw.rectangle((101, 90, 130, 95), fill=255)
    draw.rectangle((150, 90, 155, 99), outline=255)
    if second_digit:
        draw.rectangle((159, 90, 165, 99), outline=255)
    return mask


class RaceResultRetryTests(unittest.TestCase):
    def test_changed_score_requires_car_then_result(self):
        scroll = RaceScroll()
        scroll.observe_menu(menu())
        scroll.observe_menu(menu(second_digit=True))
        self.assertFalse(scroll.retry_clearance)
        scroll.saw_car = True
        scroll.observe_menu(menu(second_digit=True))
        self.assertTrue(scroll.retry_clearance)
        self.assertFalse(scroll.saw_car)
        scroll.observe_menu(menu())
        self.assertTrue(scroll.retry_clearance)

    def test_missing_reference_or_label_does_not_enable_clearance(self):
        scroll = RaceScroll()
        scroll.saw_car = True
        scroll.observe_menu(menu(second_digit=True))
        self.assertFalse(scroll.retry_clearance)
        scroll.observe_menu(menu())
        scroll.saw_car = True
        scroll.observe_menu(menu(second_digit=True, label=False))
        self.assertFalse(scroll.retry_clearance)

    def test_unchanged_or_noisy_opening_score_stays_on_ordinary_line(self):
        scroll = RaceScroll()
        scroll.observe_menu(menu())
        scroll.saw_car = True
        same = menu()
        same.putpixel((153, 94), 255)
        scroll.observe_menu(same)
        self.assertFalse(scroll.retry_clearance)

    def test_episode_restart_resets_both_reference_and_retry(self):
        photo = Path(__file__).parent / 'fixtures' / 'off-line-purple.jpg'
        for elapsed, last in ((0.2, {}), (1.2, {'dropped': [{'code': 'relaunch'}]})):
            with self.subTest(elapsed=elapsed):
                agent = Agent()
                agent.elapsed = 1.0
                scroll = agent.race_scroll
                scroll.observe_menu(menu())
                scroll.saw_car = True
                scroll.observe_menu(menu(second_digit=True))
                self.assertTrue(scroll.retry_clearance)
                obs = SimpleNamespace(
                    image=photo.read_bytes(), elapsed_s=elapsed, frame=64, program=[], last_action=last,
                    info={'description': 'Stay on the green line, collect blue squares and avoid orange squares.',
                          'controls': 'Press Space to start and use the arrow keys to steer.', 'grid_frames': 4})
                agent.step(obs, [])
                self.assertFalse(agent.race_scroll.retry_clearance)
                self.assertIsNone(agent.race_scroll.opening_score)
                self.assertTrue(agent.race_scroll.saw_car)
