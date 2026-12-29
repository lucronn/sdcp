"""Check which board player receives the round after a documented start."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class BoardRules(unittest.TestCase):
    columns = "Click a column to drop one disc into its lowest vacant space."
    line = "Beat the computer by being first to line up four of your discs horizontally, vertically, or diagonally."
    discs = "Click an empty board square to place a black disc. The computer controls white."
    flip = ("Play as black and end the game with more discs than white. "
            "Flip one or more white discs by enclosing them in a straight line with a black disc at each end.")
    uncover = "Left-click a square that's still covered to see what's there."
    clues = ("Try to open every square that doesn't have a mine. "
             "When you see a number, it tells you how many of the eight spots around it have mines.")

    def test_opening_turn(self):
        controls = "Play first on the empty board and again after each computer move. " + self.columns
        self.assertTrue(column_rules(controls, self.line))

    def test_assigned_turn(self):
        controls = ("You get the first move on the empty board. Click a column and one disc falls "
                    "into the lowest open spot there. Each time the computer plays, it's your turn again.")
        goal = ("Try to get four of your discs in a row before the computer does. "
                "Across, straight up and down, or on a diagonal all count.")
        self.assertTrue(column_rules(controls, goal))

    def test_turn_requires_evidence(self):
        for turn in ("The computer will play first.", "You get the second move.",
                     "Play first on the empty board. The opponent gets the first move.",
                     "Do not play first on the empty board."):
            with self.subTest(turn=turn):
                self.assertFalse(column_rules(turn + " " + self.columns, self.line))

    def test_opening_turn_preserves_other_rules(self):
        controls = "You get the opening turn. " + self.columns
        self.assertTrue(column_rules(controls, self.line))
        self.assertFalse(column_rules(controls, self.line.replace("diagonally", "in a circle")))
        self.assertFalse(column_rules("Play first on the empty board. Click a row.", self.line))

    def test_assigned_color(self):
        self.assertEqual(disc_side(self.discs, self.flip), "black")
        self.assertEqual(disc_side("Click an empty square to place a disc.",
                                   "Play as white. Flip the most discs by bracketing them."), "white")

    def test_described_opponent(self):
        controls = "Click an open square on the board to put down a black disc. The computer takes care of the white ones."
        goal = ("You're black. If you sandwich one or more white discs in a straight line between two of yours, "
                "they flip. Try to have more discs than white when the game ends.")
        self.assertEqual(disc_side(controls, goal), "black")
        self.assertIsNone(disc_side(controls.replace("white ones", "black ones"), goal))

    def test_conflicting_color_or_objective(self):
        for goal in (self.flip.replace("as black", "as white"), self.flip.replace("more discs", "fewer discs"),
                     "Do not " + self.flip.lower(), self.flip + " You play white."):
            with self.subTest(goal=goal):
                self.assertIsNone(disc_side(self.discs, goal))
        self.assertIsNone(disc_side(self.discs.replace("controls white", "controls black"), self.flip))

    def test_inspect_covered_square(self):
        for controls in (self.uncover, "Tap a covered tile to see what's underneath.",
                         "Reveal a covered square with a left click."):
            with self.subTest(controls=controls):
                self.assertTrue(minefield_rules(controls, self.clues))

    def test_inspection_needs_reveal_and_clues(self):
        for controls in ("Right-click a covered square to see what's there.", "Never " + self.uncover,
                         "Click a covered square to flag it.", "Click a flag to see what's there."):
            with self.subTest(controls=controls):
                self.assertFalse(minefield_rules(controls, self.clues))
        self.assertFalse(minefield_rules(self.uncover, "Collect as many mines as possible."))
        self.assertFalse(minefield_rules(self.uncover, "Reveal every mine. " + self.clues))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from column_game import column_rules
    from disc_board import disc_side
    from minefield import minefield_rules

    result = unittest.main(argv=["board_rules"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 9 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("column_game.py", "disc_board.py", "minefield.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
