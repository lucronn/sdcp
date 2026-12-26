import unittest
from types import SimpleNamespace
from unittest.mock import patch

import agent


class NumberedPictureTests(unittest.TestCase):
    def test_equal_wire_values_share_one_decode_but_width_or_content_changes_do_not(self):
        player = agent.OrderedPuzzle()
        raw = bytearray(b"camera-one")
        with patch.object(agent, "game_thumbnail", side_effect=lambda *args: object()) as decode:
            first = player.thumbnail(raw, 840)
            self.assertIs(first, player.thumbnail(bytes(raw), 840))
            self.assertIsNot(first, player.thumbnail(raw, 640))
            raw[-1] += 1
            player.thumbnail(raw, 640)
            player.thumbnail(b"camera-one", 640)
            agent.OrderedPuzzle().thumbnail(b"camera-one", 640)
        self.assertEqual(decode.call_count, 5)

    def test_repeat_observes_time_after_an_ignored_corner_arrow(self):
        controls = "Use the arrow keys to slide the pieces."
        goal = "Slide the tiles into numerical order with the hole in the lower right."
        state = agent.UnfamiliarGame()
        state.configure(controls.lower(), goal.lower())
        board = (0,1,2,4,5,3,7,8,6)
        state.ordered.grid = ((30,60,90), (30,60,90))
        def observation(frame):
            return SimpleNamespace(frame=frame, elapsed_s=frame/20, image=b"same",
                                   info={"width":120, "height":120, "controls":controls, "description":goal},
                                   last_action={"ok":True})
        with patch.object(agent, "game_thumbnail", return_value=object()) as decode, \
             patch.object(agent, "ordered_board", return_value=board):
            first, waiting, next_probe = [state.decide(observation(frame)) for frame in (4,8,12)]
        self.assertEqual(first[0], "press_key")
        self.assertEqual(waiting, ("skip",{}))
        self.assertEqual(next_probe[0], "press_key")
        self.assertNotEqual(first, next_probe)
        self.assertEqual(decode.call_count, 1)

    def test_repeat_checks_dropped_input_again(self):
        controls = "Use the arrow keys to slide the pieces."
        goal = "Slide the tiles into numerical order with the hole in the lower right."
        state = agent.UnfamiliarGame()
        state.configure(controls.lower(), goal.lower())
        board = (1,2,3,4,5,6,7,0,8)
        state.ordered.grid = ((30,60,90), (30,60,90))
        state.ordered.arrows.sense = 1
        obs = SimpleNamespace(frame=4, elapsed_s=.2, image=b"same",
                              info={"width":120,"height":120,"controls":controls,"description":goal},
                              last_action={})
        with patch.object(agent, "game_thumbnail", return_value=object()) as decode, \
             patch.object(agent, "ordered_board", return_value=board):
            first = state.decide(obs)
            obs.frame, obs.elapsed_s, obs.last_action = 8,.4,{"ok":True}
            self.assertEqual(state.decide(obs), ("skip",{}))
            obs.frame, obs.elapsed_s, obs.last_action = 12,.6,{"dropped":[{"code":"refused"}]}
            self.assertEqual(state.decide(obs), first)
        self.assertEqual(first[0], "press_key")
        self.assertEqual(decode.call_count, 1)
