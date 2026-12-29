"""Check that a restriction on the opponent's reply stays tied to the right turn."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


ENTER = "press_key", {"key": "Enter"}
WAIT = "skip", {}


def packet(number, role="proof"):
    folder = args.lab / "pairs" / ("columns-" + role)
    index = number // 4 - 1
    picture = json.loads((folder / "pictures.json").read_bytes())[index]
    row = json.loads((folder / "camera-requests.jsonl").read_text().splitlines()[index])
    assert row["frame"] == picture["frame"] == number and not row["history"]

    def jpeg(digest):
        data = (folder / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    frames = [(t, jpeg(key)) for t, key in picture["recent"]]
    assert frames[-1][1] == jpeg(picture["image"])
    return Observation(frame=number, image=frames[-1][1], frames=frames,
                       held=picture["held"], elapsed_s=picture["seconds"], **row["fields"])


def step(player, obs):
    size = obs.info["width"], obs.info["height"]
    reply = player.step(obs, tools(*size))
    return reply.tool, validate(reply.tool, reply.params, *size)


class ReplyScope(unittest.TestCase):
    def first(self, reminder, *, in_goal=False):
        obs = packet(4, "trial")
        move = obs.info["controls"].partition(". ")[0] + "."
        obs.info["controls"] = move
        key = "description" if in_goal else "controls"
        obs.info[key] += " " + reminder
        return step(agent.Agent(), obs)

    def test_recorded_preview(self):
        self.assertEqual(packet(4, "trial").image, packet(4).image)
        self.assertEqual(step(agent.Agent(), packet(4, "trial")), ENTER)

    def test_landing_and_reply(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        action, point = step(player, packet(12))
        self.assertEqual(action, "click")
        self.assertTrue(402 < point["x"] < 452 and 40 <= point["y"] < 377)
        for frame in range(16, 44, 4):
            self.assertEqual(step(player, packet(frame)), WAIT, frame)
        self.assertEqual(step(player, packet(44))[0], "click")

    def test_adjacent_placement_and_response(self):
        for reminder in ("Wait for the computer to reply.", "Then wait for the CPU's response.",
                         "Wait for your opponent to move before playing again.",
                         "Wait for the opponent’s turn before your next drop.",
                         "Wait for the computer to play.", "Wait for the computer’s blue disc to land."):
            with self.subTest(reminder=reminder):
                self.assertEqual(self.first(reminder), ENTER)

    def test_explicit_later_turn_in_objective(self):
        self.assertEqual(self.first("Wait for your opponent to move before clicking again.", in_goal=True), ENTER)
        self.assertEqual(self.first("Wait for the opponent to move.", in_goal=True), WAIT)

    def test_unresolved_preconditions(self):
        for reminder in ("Wait for the opponent's reply before starting.",
                         "Wait for the computer to finish loading.",
                         "Wait until the gate opens.", "Wait for a signal before your next move.",
                         "Wait for the computer to move before your first turn.",
                         "Wait for the opponent's reply before your next move if the bell rings.",
                         "Wait for the opponent’s reply. Wait for the bell.",
                         "Wait for the computer’s reply or the green light."):
            for in_goal in (False, True):
                with self.subTest(reminder=reminder, in_goal=in_goal):
                    self.assertEqual(self.first(reminder, in_goal=in_goal), WAIT)

    def test_a_reply_cannot_cancel_another_guard(self):
        for guard in ("Do not use Enter.", "Press Space to start.", "The opponent goes first.",
                      "Wait for permission.", "Starting is disabled.", "The game starts automatically."):
            with self.subTest(guard=guard):
                self.assertEqual(self.first("Wait for your opponent's reply. " + guard), WAIT)

    def test_release_and_receipt(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        held = packet(12)
        held.held["keys"] = ["Enter"]
        self.assertEqual(step(player, held), WAIT)
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        missing = packet(8)
        missing.last_action = {}
        self.assertEqual(step(player, missing), WAIT)
        self.assertEqual(step(player, packet(12)), WAIT)

    def test_stale_opening(self):
        obs = packet(4)
        obs.frames.pop(0)
        self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_confirmed_defaults(self):
        obs = packet(4)
        obs.info["description"] = ("Use Enter to accept the default choices and start a match. "
                                   "You go first. Connect four discs horizontally, vertically or diagonally.")
        self.assertEqual(step(agent.Agent(), obs), ENTER)

    def test_detached_conditions(self):
        for field in ("description", "controls"):
            for clause in ("Only if unlocked.", "Only when ready.", "Only after the bell.", "Unless the light is red."):
                with self.subTest(field=field, clause=clause):
                    obs = packet(4)
                    obs.info[field] += " " + clause
                    self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_coordinated_running_goal(self):
        for key in ("Start the run with Space", "Begin with a tap of Space"):
            controls = key.lower() + " and try for the best distance. tap space to hop."
            brief = agent.entry_brief(controls, "running is automatic.")
            self.assertEqual(brief[-1][0], ("press_key", "Space"))
            self.assertEqual(agent.runner_key(*brief[:2]), "Space")
            self.assertIn("best distance", brief[0])

    def test_conditional_goal_or_other_input(self):
        for suffix in ("only after permission", "when ready", "by pressing enter", "if the bell rings"):
            with self.subTest(suffix=suffix):
                controls = "begin with space and try for distance " + suffix + ". tap space to hop."
                self.assertIsNone(agent.entry_brief(controls, "running is automatic."))

    def test_initial_key_and_repeated_motion(self):
        for first in ("Your first press of Space starts the race", "The first tap of Space gets you moving"):
            controls = first.lower() + ". tap it again to jump."
            brief = agent.entry_brief(controls, "the runner moves by itself.")
            self.assertEqual(brief[-1][0], ("press_key", "Space"))
            self.assertEqual(agent.runner_key(*brief[:2]), "Space")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["columns"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 13 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
