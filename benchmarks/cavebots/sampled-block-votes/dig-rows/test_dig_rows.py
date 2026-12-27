import unittest
from unittest.mock import patch

import agent
import jpeg_rows


class DigRowsTests(unittest.TestCase):
    rows = ((86, 99), (123, 139), (498, 526))

    def test_confirmed_dig_requests_one_board_plan(self):
        with patch.object(agent, "cave_survey_plan") as plan, patch.object(jpeg_rows, "read_bands") as bands:
            image = agent.cave_image(b"current", bands=True, packed=True, requested=self.rows)
        plan.assert_called_once_with(self.rows)
        plan.return_value.decode.assert_called_once_with(b"current", 1600, 900, 2)
        self.assertIsInstance(image, agent.CaveSurveyView)
        self.assertIs(image.frame, plan.return_value.decode.return_value)
        plan.return_value.decode.return_value.sample.assert_not_called()
        bands.assert_not_called()

    def test_unsupported_plan_keeps_the_targeted_reader(self):
        with patch.object(agent, "cave_survey_plan", return_value=None), patch.object(jpeg_rows, "read_bands") as bands:
            image = agent.cave_image(b"current", bands=True, packed=True, requested=self.rows)
        bands.assert_called_once_with(b"current", 1600, 900, 2, agent.cave_source_intervals(self.rows))
        self.assertIsInstance(image, agent.CaveBandsView)

    def test_menu_still_uses_its_own_requested_rows(self):
        with patch.object(agent, "cave_survey_plan") as plan, patch.object(jpeg_rows, "read_bands"):
            image = agent.cave_image(b"current", bands=True, requested=agent.CAVE_MENU_ROWS)
        plan.assert_not_called()
        self.assertIsInstance(image, agent.CaveBandsView)
