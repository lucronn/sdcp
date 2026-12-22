import unittest
from unittest.mock import patch

from agent import UnfamiliarGame, game_stamp, game_thumbnail
from test_worded_game_start import packet, picture


class RoundStartRead(unittest.TestCase):
    def test_completed_guard_uses_no_picture(self):
        obs = packet(4, picture())
        for started, attempts in [(True, 1), (False, 2)]:
            with self.subTest(started=started, attempts=attempts):
                game = UnfamiliarGame()
                game.guarded_start = 'Space'
                game.started, game.start_attempts = started, attempts
                with patch('agent.game_thumbnail') as read:
                    self.assertIsNone(game.enter(obs, None, obs.elapsed_s))
                    read.assert_not_called()

    def test_guard_compares_current_and_earlier_motion(self):
        obs = packet(0.2, picture(120), picture(60))
        game = UnfamiliarGame()
        game.guarded_start = 'Space'
        with patch('agent.game_thumbnail', wraps=game_thumbnail) as read:
            self.assertIsNone(game.enter(obs, None, obs.elapsed_s))
        self.assertTrue(game.started)
        self.assertEqual([c.args for c in read.call_args_list], [(obs.image, 256), (obs.frames[0][1], 256)])

    def test_return_to_a_confirmed_title_rearms_direct_start(self):
        obs = packet(4, picture())
        game = UnfamiliarGame()
        game.configure('press space to start.', '')
        game.title = game_stamp(game_thumbnail(obs.image, 256))
        game.started = game.confirmed_title = True
        game.attempt = 1.0
        with patch('agent.game_thumbnail', wraps=game_thumbnail) as read:
            self.assertEqual(game.enter(obs, None, obs.elapsed_s), ('press_key', {'key': 'Space'}))
            read.assert_called_once_with(obs.image, 256)
        self.assertFalse(game.started)
