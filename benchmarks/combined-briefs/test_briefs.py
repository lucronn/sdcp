"""Exercise the boundaries between input descriptions and game objectives."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class CombinedBriefTests(unittest.TestCase):
    def test_two_orders_for_start(self):
        for action in ("press space to start.", "space starts the game."):
            goal = "drag the red ball onto the blue square."
            controls = "use the left mouse button to drag and drop."
            for text in (action + " " + goal, goal + " " + action):
                result, objective = agent.game_instructions(controls, text)
                self.assertEqual(objective, goal)
                self.assertEqual(agent.pointer_bindings(result, objective),
                                 (("press_key", "Space"), "drag and drop"))

    def test_click_target_remains_an_objective(self):
        goal = "click the red targets. avoid green targets."
        controls = "click to start. left click to shoot."
        self.assertEqual(agent.game_instructions(controls, goal), (controls, goal))
        self.assertEqual(agent.game_instructions(goal, controls), (controls, goal))

    def test_negated_action_is_not_the_start(self):
        controls = "use the left mouse button to drag and drop."
        for negative in ("never press space to start.", "don't press space to start.",
                         "do not press space to start."):
            brief = controls, negative + " drag the red ball onto the blue square."
            self.assertEqual(agent.game_instructions(*brief), brief)

    def test_conflicting_openers(self):
        inputs, _ = agent.game_instructions("press enter to start. click a cell.",
                                             "press space to start. clear the grid.")
        self.assertEqual(agent.round_binding(inputs), (None, False))

    def test_missing_task_does_not_trigger_borrowed_key(self):
        obs = SimpleNamespace(info={"description": "press enter to start.",
                                    "controls": "count the triangles in the picture."}, elapsed_s=.2)
        self.assertEqual(agent.UnfamiliarGame().decide(obs), ("skip", {}))

    def test_preserve_packet_and_history(self):
        info = {"description": "click hard mode to start. repeat the growing pattern of flashing pads in order.",
                "controls": "click the colored pads in order."}
        obs = SimpleNamespace(info=info, elapsed_s=.2, frames=[(.2, b"JPEG")], last_action={})
        before = info.copy()
        player = agent.UnfamiliarGame()
        from flash_sequence import MenuGrowingPattern
        with patch.object(MenuGrowingPattern, "decide", return_value=("skip", {})) as handle:
            player.decide(obs)
            first = player.flash
            player.decide(obs)
        view, = handle.call_args.args
        self.assertIsNot(view, obs)
        self.assertIs(view.frames, obs.frames)
        self.assertIs(view.last_action, obs.last_action)
        self.assertIs(obs.info, info)
        self.assertEqual(info, before)
        self.assertIn("hard mode", view.info["controls"])
        self.assertIs(first, player.flash)

    def test_map_keeps_its_rows(self):
        mapping = "slide: press h to move left\npress j to move down\npress k to move up\npress l to move right."
        rules = "two equally numbered tiles merge."
        commands, goal = agent.game_instructions("", mapping + " " + rules)
        self.assertEqual((commands, goal), (mapping, rules))
        self.assertEqual(agent.sliding_keys(commands, goal), ("l", "j", "h", "k"))

    def test_indefinite_article_is_not_a_key(self):
        for line in ("catch a row with a disc on each end.", "a tile with a shade of its own."):
            self.assertFalse(agent.control_sentence(line))

    def test_four_distinct_paddle_assignments(self):
        controls = ("to move down, press the down arrow for the left paddle or k for the right. "
                    "to move up, press the up arrow for the left or i for the right.")
        rules = "use both paddles to bounce the ball."
        self.assertEqual(rally_bindings(controls, rules),
                         {"left": ("ArrowUp", "ArrowDown"), "right": ("i", "k")})
        for wrong in (controls.replace("or i ", "or k "), controls.replace("right", "left"),
                      controls.replace("move up", "move down"), controls + " another key controls the speed."):
            self.assertEqual(rally_bindings(wrong, rules), {})

    def test_wrong_attribute(self):
        self.assertFalse(shade_task("click a tile.", "all but one tile share the same color. "
                                    "find the odd tile with a different symbol."))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run with -I -B and assertions enabled")
    root = args.build.resolve() / "modules"
    for name, digest in json.loads((root.parent / "build.json").read_bytes())["files"].items():
        assert sha256((root / name).read_bytes()).hexdigest() == digest
    sys.path[:0] = [str(root), str(args.kit.resolve())]
    import agent
    from odd_color import shade_task
    from paddle import rally_bindings
    assert Path(agent.__file__).parent == root
    unittest.main(argv=[sys.argv[0]], verbosity=2)
