"""Replay disc assignments and legal turns on the recorded opening and reply."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


PLAY = "Click a marked empty square to enclose a line of opposing discs and flip them."
OPENING = {(2, 3), (3, 2), (4, 5), (5, 4)}


def packet(role, number, assignment=None, controls=PLAY):
    root = args.lab / "pairs" / ("discs-" + role)
    index = number // 4 - 1
    picture = json.loads((root / "pictures.json").read_bytes())[index]
    row = json.loads((root / "camera-requests.jsonl").read_text().splitlines()[index])
    assert row["frame"] == picture["frame"] == number and not row["history"]

    def jpeg(digest):
        data = (root / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    if assignment is not None:
        row["fields"]["info"].update(controls=controls, description=assignment + " Finish with more discs.")
    frames = [(t, jpeg(key)) for t, key in picture["recent"]]
    return Observation(frame=number, image=jpeg(picture["image"]), frames=frames,
                       held=picture["held"], elapsed_s=picture["seconds"], **row["fields"])


def step(player, obs):
    return player.step(obs, tools(obs.info["width"], obs.info["height"]))


class DiscRoles(unittest.TestCase):
    def capture(self, player, obs, legal):
        action = step(player, obs)
        self.assertEqual(action.tool, "click")
        image = agent.game_thumbnail(obs.image, 512)
        _, (x, y, width, height) = read_board(image)
        col = (action.params["x"] * image.width / obs.info["width"] - x) * 8 / width
        row = (action.params["y"] * image.height / obs.info["height"] - y) * 8 / height
        self.assertAlmostEqual(col % 1, .5, delta=.06)
        self.assertAlmostEqual(row % 1, .5, delta=.06)
        self.assertIn((int(row), int(col)), legal)
        return action.params

    def withheld(self, assignment, controls=PLAY):
        player = agent.Agent()
        for number in (16, 24):
            obs = packet("proof", number, assignment, controls)
            self.assertIsNone(disc_side(controls, obs.info["description"]))
            self.assertEqual(step(player, obs).tool, "skip")

    def test_recorded_start_release_and_capture(self):
        player = agent.Agent()
        start = step(player, packet("trial", 4))
        self.assertEqual((start.tool, start.params), ("press_key", {"key": "Space"}))
        self.assertEqual(step(player, packet("trial", 8)).tool, "skip")
        self.capture(player, packet("trial", 12), OPENING)
        self.assertEqual(step(player, packet("trial", 16)).tool, "skip")

    def test_equivalent_openers(self):
        reference = self.capture(agent.Agent(), packet("proof", 16, "You play black."), OPENING)
        for assignment in ("The opponent plays white. You go first as black.",
                           "You open with black and the computer replies in white.",
                           "Take the first turn as black against the computer’s white.",
                           "As black, you start. The computer has the white discs.",
                           "White belongs to the computer. Black goes first and belongs to you.",
                           "You play first, using black. Your opponent goes second as white."):
            with self.subTest(assignment=assignment):
                obs = packet("proof", 16, assignment)
                self.assertEqual(self.capture(agent.Agent(), obs, OPENING), reference)

    def test_assignments_across_fields(self):
        for controls, goal in (("Your black pieces go first.", "The computer uses white."),
                               ("The rival plays white.", "You have the opening turn with black."),
                               ("The computer takes white.", "Black is yours. You move before the computer.")):
            with self.subTest(controls=controls):
                self.capture(agent.Agent(), packet("proof", 16, goal, controls + " " + PLAY), OPENING)

    def test_white_waits_then_replies(self):
        for assignment in ("The computer moves first as black. You take the second turn as white.",
                           "You go second with white. Black opens.",
                           "As black, the computer goes first. You reply in white."):
            with self.subTest(assignment=assignment):
                player = agent.Agent()
                self.assertEqual(step(player, packet("proof", 16, assignment)).tool, "skip")
                self.capture(player, packet("proof", 24, assignment), {(2, 2), (2, 4), (4, 2)})
                self.assertEqual(step(player, packet("proof", 28, assignment)).tool, "skip")

    def test_black_waits_for_opponent_capture(self):
        player = agent.Agent()
        role = "You move first as black. The computer plays white."
        self.capture(player, packet("proof", 16, role), {(2, 3)})
        for number in (20, 24, 28, 32):
            self.assertEqual(step(player, packet("proof", number, role)).tool, "skip", number)
        self.capture(player, packet("proof", 36, role), {(2, 1), (3, 2), (4, 5), (5, 4)})
        self.assertEqual(step(player, packet("proof", 40, role)).tool, "skip")

    def test_held_or_stale_reply(self):
        role = "You move second as white. The computer is black."
        player = agent.Agent()
        before = packet("proof", 16, role)
        self.assertEqual(step(player, before).tool, "skip")
        held = packet("proof", 24, role)
        held.held["keys"] = ["Space"]
        self.assertEqual(step(player, held).tool, "skip")
        stale = packet("proof", 28, role)
        stale.frames = before.frames
        self.assertEqual(step(player, stale).tool, "skip")
        self.capture(player, packet("proof", 32, role), {(2, 2), (2, 4), (4, 2)})

    def test_conflicting_colors(self):
        for conflict in ("You control white.", "The computer plays black.",
                         "Black belongs to the opponent.", "Your rival’s discs are black.",
                         "Place a white disc.", "Your color is white."):
            with self.subTest(conflict=conflict):
                self.withheld("You move first as black.", PLAY + " " + conflict)

    def test_incompatible_turn_order(self):
        for assignment in ("You play black and go second.", "You move first as white.",
                           "You are black. The computer gets the opening turn.",
                           "You are black. Your opponent moves before you.",
                           "You move first as black. White goes first.",
                           "You are white. The computer takes the second turn."):
            with self.subTest(assignment=assignment):
                self.withheld(assignment)

    def test_unassigned_or_ambiguous(self):
        for assignment in ("Black moves first.", "The opponent plays white.",
                           "You move first.", "You play black or white."):
            with self.subTest(assignment=assignment):
                self.withheld(assignment)

    def test_conditional_or_prohibited(self):
        for assignment in ("You go first as black only if the signal is green.",
                           "If assigned the opening seat, you play black.",
                           "You play black. Do not move first.",
                           "You move first as black. Never click a square."):
            with self.subTest(assignment=assignment):
                self.withheld(assignment)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from disc_board import disc_side, read_board
    from gga.protocol import Observation, tools

    result = unittest.main(argv=["discs"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 10 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "disc_board.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
