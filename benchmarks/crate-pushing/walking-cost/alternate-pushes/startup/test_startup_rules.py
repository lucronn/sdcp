from unittest import TestCase
from unittest.mock import patch

import agent


class GameRuleStartupTest(TestCase):
    def test_only_the_temporary_reader_sees_an_empty_brief(self):
        calls = []
        real = agent.UnfamiliarGame.configure

        def capture(reader, controls, goal):
            calls.append((reader, controls, goal))
            return real(reader, controls, goal)

        with patch.object(agent.UnfamiliarGame, "configure", capture):
            player = agent.Agent()
        self.assertEqual(len(calls), 1)
        temporary, controls, goal = calls[0]
        self.assertEqual((controls, goal), ("", ""))
        self.assertIsNot(temporary, player.unfamiliar)
        self.assertIsNone(player.unfamiliar.brief)
        self.assertIsNone(player.unfamiliar.attempt)
        self.assertFalse(player.unfamiliar.started)
        self.assertIsNot(temporary.grid, player.unfamiliar.grid)

    def test_fallback_construction_does_not_require_numeric_rules(self):
        with patch.object(agent, "np", None), patch.object(agent.UnfamiliarGame, "configure") as configure:
            player = agent.Agent()
        configure.assert_not_called()
        self.assertIsNone(player.unfamiliar.brief)
