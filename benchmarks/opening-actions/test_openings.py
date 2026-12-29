"""Check contextual starts against the installed notebook sources."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class Openings(unittest.TestCase):
    def player(self, controls, description):
        game = agent.UnfamiliarGame()
        game.configure(*agent.game_instructions(controls.lower(), description.lower()))
        return game

    def test_defaults_and_purpose(self):
        for order in ("Keep the default settings, then start with Enter.",
                      "Leave the settings at their defaults and press Enter to begin.",
                      "Press Enter once to begin solving the puzzle."):
            self.assertEqual(agent.BoardStart.from_controls(order.lower(), "columns").key, "Enter")

    def test_ineligible_start(self):
        for order in ("Never press Enter to begin solving the puzzle.",
                      "Press Space to begin. Enter starts the game.",
                      "Press Enter once to start if the board is empty.",
                      "If paused, start with Space and push all crates.",
                      "Don't keep the default settings and start with Enter.",
                      "Use the default settings and start with Enter or Space.",
                      "Start with Space and push a crate only when instructed."):
            with self.subTest(order=order):
                self.assertIsNone(agent.BoardStart.from_controls(agent.opening_clauses(order.lower()), "crates"))

    def test_movement_and_goal(self):
        game = self.player("An arrow key press moves you one square. You cannot pull crates.",
                           "Begin with Space and push the crates onto the goals.")
        self.assertEqual(game.board_start.key, "Space")
        self.assertEqual(game.crate_keys, agent.ARROWS)

    def test_automatic_motion_does_not_provide_a_key(self):
        self.assertIsNone(agent.runner_key("Do not jump with Space.", "The runner advances automatically."))
        self.assertFalse(agent.shared_action_key("press space to begin. if prompted, tap space to hop.", "hop"))

    def test_inverted_jump_binding(self):
        game = self.player("Space begins the round. The runner moves forward on its own.",
                           "Jump over the barriers with Space and go as far as possible.")
        self.assertEqual((game.opening, game.jump_key), (("press_key", "Space"), "Space"))

    def test_start_does_not_override_motion_key(self):
        game = self.player("Press Space to start. Tap the up arrow to jump.", "The runner advances automatically.")
        self.assertEqual(game.jump_key, "ArrowUp")

    def test_menu_and_repeat(self):
        game = self.player("Click Hard Mode. Tap the colored panels.",
                           "Watch the flashes. Repeat the pattern as it gets longer.")
        self.assertEqual(type(game.flash).__name__, "MenuGrowingPattern")
        for modifier in ("in reverse order", "backwards", "in random order"):
            game = self.player("Click Hard Mode. Tap the colored panels.",
                               "Repeat the growing sequence of flashes " + modifier + ".")
            self.assertIsNone(game.flash)

    def test_flight_gesture(self):
        game = self.player("Press Space to take off. Tap Space to flap.",
                           "Go flying through the openings between walls.")
        self.assertTrue(game.flap.shared_start)
        other = self.player("Press Enter to start. Tap Space to flap.", "Go flying through the gaps.")
        self.assertFalse(other.flap.shared_start)

    def test_preserve_both_colors(self):
        game = self.player("Shoot with a left click. Stay away from yellow targets.",
                           "Click to start, then hit the blue targets as they move.")
        self.assertEqual(game.opening, ("click", None))
        self.assertEqual(target_colors(game.pointer_start.controls, game.brief[1], agent.COLOR_NAME),
                         ("blue", "yellow"))

    def test_different_objects(self):
        words = ("Start with a click.", "Left-click to hit the blue balloons. Avoid the yellow dots.")
        self.assertEqual(agent.mouse_instructions(*map(str.lower, words)), tuple(map(str.lower, words)))

    def test_drop_order(self):
        game = self.player("Begin with Space.", "Use the left mouse button to drag the blue circle and drop it onto the red square.")
        self.assertEqual(game.opening, ("press_key", "Space"))
        self.assertEqual(requested_pair(game.pointer_start.controls, game.brief[1], agent.COLOR_NAME), ("blue", "red"))

    def test_prohibited_drop(self):
        text = "Never use the left mouse button to drag the blue circle and drop it on the red square."
        controls, goal = agent.game_instructions("start with space.", text.lower())
        self.assertIsNone(agent.pointer_bindings(controls, goal))

    def test_opponent_color(self):
        rule = "trap white discs between two black discs to flip them. finish with the most discs."
        controls = "press space to play black against the computer's white. click a vacant square."
        self.assertEqual(disc_side(controls, rule), "black")
        self.assertIsNone(disc_side(controls.replace("computer's white", "computer's black"), rule))

    def test_reveal(self):
        goal = "each number counts neighboring mines."
        self.assertTrue(minefield_rules("left-click a square to uncover it.", goal))
        self.assertFalse(minefield_rules("right-click to reveal a square.", goal))
        self.assertFalse(minefield_rules("click to reveal every mine.", goal))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("kit", type=Path)
    args = parser.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        parser.error("Run Python -I -B with assertions enabled")
    root = args.build.resolve() / "modules"
    for name, signature in json.loads((root.parent / "build.json").read_bytes())["files"].items():
        assert sha256((root / name).read_bytes()).hexdigest() == signature
    sys.path[:0] = [str(root), str(args.kit.resolve())]
    import agent
    from directed import requested_pair
    from disc_board import disc_side
    from minefield import minefield_rules
    from targeting import target_colors
    assert Path(agent.__file__).parent == root
    unittest.main(argv=[sys.argv[0]], verbosity=2)
