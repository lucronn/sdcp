from io import BytesIO
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw
from agent import UnfamiliarGame, round_binding


def picture(x=None):
    image = Image.new('RGB', (512, 384), '#393941')
    if x is not None:
        ImageDraw.Draw(image).ellipse((x, 148, x + 10, 158), fill='white')
    raw = BytesIO()
    image.save(raw, format='JPEG')
    return raw.getvalue()


def packet(t, current, earlier=None, controls='The space bar begins a new game.'):
    return SimpleNamespace(info={'width': 512, 'height': 384, 'controls': controls},
                           image=current, frames=[(t - 0.15, earlier or current), (t, current)],
                           elapsed_s=t, frame=round(20*t), program=[], held={}, last_action={})


class RoundStarts(unittest.TestCase):
    def test_documented_phrasings(self):
        for words, binding in [('The space bar begins a new game.', 'Space'),
                               ('From the title screen, start with Space.', 'Space'),
                               ('Spacebar begins another run. Enter rotates it.', 'Space'),
                               ('To begin the match, use Return.', 'Enter'),
                               ('X starts a round.', 'x')]:
            with self.subTest(words=words):
                self.assertEqual(round_binding(words), (binding, False))
        self.assertEqual(round_binding('Press Space to start.'), ('Space', True))

    def test_lack_of_a_single_start_key(self):
        for words in ['Do not press Space to start.', 'Never start with Space.',
                      'Space restarts the game. Enter rotates it.', 'Space begins a timer.',
                      'Space starts a new game. Enter starts a new game.',
                      'Press Enter to play. Space starts a new game.', 'Press Space or Enter to start.',
                      'Space begins a round. Do not press Space to start.', 'If paused, start with Space.']:
            with self.subTest(words=words):
                self.assertEqual(round_binding(words), (None, False))

    def test_still_opening_is_bounded(self):
        still = picture()
        game = UnfamiliarGame()
        replies = [game.decide(packet(i / 5, still)) for i in range(1, 26)]
        presses = [(i, args) for i, (tool, args) in enumerate(replies, 1) if tool == 'press_key']
        self.assertEqual([args for i, args in presses], [{'key': 'Space'}]*2)
        self.assertGreaterEqual((presses[1][0]-presses[0][0])/5, 1.4)
        self.assertGreaterEqual(presses[0][0]/5, 1)

    def test_movement_disables_the_opening(self):
        first, second = picture(60), picture(105)
        for earlier in (first, second):
            game = UnfamiliarGame()
            replies = [game.decide(packet(0.2, second, earlier))]
            replies += [game.decide(packet(t, first)) for t in (0.4, 1.2, 3.0)]
            self.assertTrue(game.started)
            self.assertFalse(any(tool == 'press_key' for tool, args in replies))
