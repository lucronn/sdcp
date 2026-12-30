"""Check one repeated release legend through SDK observations and key receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


PAIR = "[Hold] Pull\n[Release] Release"
BRIEF = "Space is the only button. Press Space to start or retry after game over.\n" + PAIR
SKIP = ("skip", {})


def opening(brief):
    game = pictures.game(agent.Agent(), brief)
    for moving in (False, False, True):
        pictures.step(game, moving=moving)
    return game.sent


class LegendTests(unittest.TestCase):
    def check_opening(self, brief, key):
        binding = agent.single_key_play(brief.lower(), pictures.GOAL.lower())
        if key is None:
            self.assertIsNone(binding)
            self.assertEqual(opening(brief), [SKIP] * 3)
        else:
            self.assertEqual(binding, (key, False, True))
            press = ("press_key", {"key": key, "hold_ms": 100})
            self.assertEqual(opening(brief), [press, SKIP, press])

    def test_repeated_release(self):
        for brief, key in (
            (BRIEF, "Space"),
            (policy.ENTRY + "[Hold] Bend [Release] Release", "x"),
            ("Use only Enter. Press Enter to begin or restart. [HOLD]\nCharge\n[Release]\nRELEASE", "Enter"),
            ("Only key: Z. Press Z to start or try again. [Release] Release [Hold] Brake", "z"),
            ("Only button: 7. Press 7 to start or retry. [Hold] Hold the line [Release] Release", "7"),
            (policy.ENTRY + "Hold X to stretch. [Release] Release", "x"),
        ):
            with self.subTest(brief=brief):
                self.check_opening(brief, None if args.control else key)

    def test_existing_release_actions(self):
        for action in ("Jump", "Release rope", "Release the line"):
            with self.subTest(action=action):
                self.check_opening(policy.ENTRY + "[Hold] Pull [Release] " + action, "x")

    def test_missing_roles_and_conflicting_keys(self):
        # An explicit start can still reach the independent opening-key handler.
        # Ask the single-key parser directly whether it found a complete binding.
        for entry in ("Press X to start or retry. ", "Only key: X. Press X to start. ",
                      "Only key: X. Press X to retry. ", "Only key: X. Press Z to start or retry. "):
            with self.subTest(entry=entry):
                self.assertIsNone(agent.single_key_play((entry + PAIR).lower(), pictures.GOAL.lower()))
        for actions in ("[Release] Release", "[Tap] Pull [Release] Release", "Hold Z to pull. [Release] Release",
                        "[Hold] Capslock [Release] Release", "[Hold] Hold Capslock [Release] Release",
                        "[Hold] Pull. Release X to release.", "[Hold] Pull [Release]"):
            with self.subTest(actions=actions):
                self.check_opening(policy.ENTRY + actions, None)

    def test_extra_gestures_and_objects(self):
        for actions in (PAIR + " [Release] Release", PAIR + " [Release] Jump", PAIR + " [Hold] Pull",
                        PAIR + " [Tap] Turn", PAIR + " [Tap] Start", PAIR + " [Press] Retry",
                        PAIR + " and fire", PAIR + " the key", PAIR + " X", PAIR + " the red rope",
                        PAIR + " if charged", "[Hold] Pull [Shake] Spin [Release] Release"):
            with self.subTest(actions=actions):
                self.check_opening(policy.ENTRY + actions, None)

    def test_compound_or_conditional_instructions(self):
        self.check_opening("Only key: X. Press X to start after game over. Press X to retry. " + PAIR, None)
        for action in ("Pull and turn", "Pull or fly", "Pull then turn", "Pull + turn", "Pull & turn",
                       "Pull until ready", "Pull after game over", "Pull two times"):
            with self.subTest(action=action):
                self.check_opening(policy.ENTRY + f"[Hold] {action} [Release] Release", None)


class DeliveryTests(unittest.TestCase):
    def started(self):
        game = timing.Game(agent.Agent(), BRIEF, pictures.GOAL)
        self.assertEqual(game.step(), "press_key")
        self.assertEqual(game.sent[0][1], {"key": "Space", "hold_ms": 100})
        return game

    def test_missing_refused_or_late_receipt(self):
        for receipt in ({}, {"refused": True}, {"received_frame": 9}):
            with self.subTest(receipt=receipt):
                game = self.started()
                obs = game.observe()
                if receipt:
                    obs.last_action.update(receipt)
                else:
                    obs.last_action.clear()
                self.assertEqual(game.reply(obs), "skip")
                self.assertEqual(game.step(True), "skip")
                self.assertTrue(game.bot.unfamiliar.timing.interrupted)

    def test_picture_tool_and_program_at_first_play(self):
        for problem in ("missing picture", "missing tool", "held program"):
            with self.subTest(problem=problem):
                game = self.started()
                self.assertEqual(game.step(), "skip")
                obs = game.observe(True)
                catalog = timing.controls
                if problem == "missing picture":
                    obs.frames.pop(1)
                elif problem == "missing tool":
                    catalog = [tool for tool in catalog if tool.name != "press_key"]
                else:
                    obs.held["keys"] = ["Space"]
                    obs.program = [dict(keys=["Space"], buttons=[], x=None, y=None, start_frame=8, end_frame=16)]
                    obs.program_left_s = .2
                self.assertEqual(game.reply(obs, catalog), "skip")
                self.assertEqual(game.step(True), "skip")

    def test_still_pictures_wait_for_motion(self):
        game = self.started()
        for _ in range(12):
            self.assertEqual(game.step(), "skip")
        self.assertIsNone(game.bot.unfamiliar.timing.plan)
        self.assertEqual(game.step(True), "press_key")

    def test_new_episode_clears_credit(self):
        sequence = policy.PairedControlTests()
        sequence.setUp()
        game = sequence.first_attempt(actions=PAIR)
        sequence.restart(game, 100)
        old = sequence.player.unfamiliar.timing
        self.assertEqual(old.scores, {(8, 2): 5})
        sequence.start(PAIR)
        fresh = sequence.player.unfamiliar.timing
        self.assertIsNot(fresh, old)
        self.assertFalse(fresh.scores or fresh.history or fresh.repeat_opening or fresh.first_release)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    parser.add_argument("--control", action="store_true", help="Require revision 31's skipped opening")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    study = args.benchmarks / "round-entry"
    sys.path[:0] = [str(path) for path in (args.modules, args.kit, study / "one-key",
                                          study / "score-feedback", study / "paired-controls")]
    import agent
    from gga import protocol
    import test_feedback as pictures
    import test_policy as policy
    import test_timing as timing

    assert Path(agent.__file__).resolve().parent == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    timing.protocol = protocol
    timing.controls = protocol.tools(640, 400)
    pictures.harness = timing
    policy.agent, policy.pictures = agent, pictures
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LegendTests)
    if not args.control:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(DeliveryTests))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    print(json.dumps(dict(tests=result.testsRun, control=args.control, passed=True, opening=opening(BRIEF),
                          agent=sha256(Path(agent.__file__).read_bytes()).hexdigest()), indent=2))
