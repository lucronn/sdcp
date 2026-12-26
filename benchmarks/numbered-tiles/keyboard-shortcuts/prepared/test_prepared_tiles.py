from unittest import TestCase
from unittest.mock import patch

import agent


class PreparedTileTests(TestCase):
    def test_tables_exist_before_the_first_picture_and_are_reused(self):
        agent.number_models.cache_clear()
        agent.slide_walking_distances.cache_clear()
        agent.Agent()
        self.assertEqual(agent.number_models.cache_info().misses, 1)
        self.assertEqual(agent.slide_walking_distances.cache_info().misses, 1)
        models = agent.number_models(4)
        distances = agent.slide_walking_distances(4)
        agent.Agent()
        self.assertIs(agent.number_models(4), models)
        self.assertIs(agent.slide_walking_distances(4), distances)
        self.assertGreater(len(models), 0)
        self.assertGreater(len(distances[1]), 0)

    def test_optional_font_failure_leaves_other_games_available(self):
        with patch.object(agent, "number_models", side_effect=OSError("no usable font")):
            player = agent.Agent()
        self.assertIsNotNone(player.race_scroll)
