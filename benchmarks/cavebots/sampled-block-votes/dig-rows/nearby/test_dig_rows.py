import unittest
from types import SimpleNamespace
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

    def check_distance(self, target, packed):
        manager = agent.CaveManager()
        manager.active = True
        manager.core = (76, 92)
        manager.order = agent.CaveOrder("dig", target, 0.0, 5, "hard", frame=4,
                                        delivered=True, pointer_frame=4)
        obs = SimpleNamespace(elapsed_s=.4, frame=8, image=b"current", info={
            "width":1600, "height":900, "grid_frames":4},
            last_action={"tool":"skip","ok":True,"frame":8,"error":None,"run_frame":5,"received_frame":5},
            held={"pointer":[round(target[0]*1600/960),round(target[1]*900/540)]})
        with patch.object(agent, "cave_image") as picture, patch.object(manager, "read_balances",
                return_value=(None,None,None)):
            self.assertEqual(manager.decide(obs), ("skip", {}))
        self.assertIs(picture.call_args.kwargs["packed"], packed)
        self.assertEqual(manager.order.point, target)

    def test_three_blocks_includes_the_diagonal_boundary(self):
        self.check_distance((140, 124), True)

    def test_one_pixel_beyond_uses_the_targeted_read(self):
        self.check_distance((141, 124), False)
