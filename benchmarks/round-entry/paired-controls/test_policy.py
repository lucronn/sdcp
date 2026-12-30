"""Check paired controls through the packaged player, using moving JPEGs and SDK receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


ENTRY = "Only key: X. Press X to start or retry. "
RELEASE = "[Hold] Bend [Release] Jump"
JUMP = "[Tap] Jump [Hold] Fly"


class PairedControlTests(unittest.TestCase):
    def setUp(self):
        self.player = agent.Agent()

    def start(self, actions=RELEASE, goal=None):
        game = pictures.game(self.player, ENTRY + actions, goal or pictures.GOAL)
        self.assertEqual(pictures.step(game), "press_key")
        self.assertEqual(pictures.step(game), "skip")
        return game

    def first_attempt(self, digits=(0, 0, 5, 5), *, initial=0, actions=RELEASE, goal=None):
        game = self.start(actions, goal)
        self.assertEqual(pictures.step(game, initial, moving=True), "press_key")
        self.assertEqual(game.sent[-1][1]["hold_ms"], 100)
        pictures.step(game, initial, moving=True)
        # The first play press takes effect at 16 and ends at 18. Vary frames 17–20.
        pictures.step(game, list(digits), moving=True)
        for _ in range(3):
            pictures.step(game, initial, moving=True)
        self.end_attempt(game, initial)
        return game

    def end_attempt(self, game, points):
        for _ in range(5):
            pictures.step(game, points)
        self.assertEqual(game.sent[-1], ("press_key", {"key": "x", "hold_ms": 100}))
        self.assertIsNotNone(self.player.unfamiliar.timing.pending)

    def restart(self, game, expected_hold):
        self.assertEqual(pictures.step(game), "skip")
        self.assertEqual(pictures.step(game, moving=True), "press_key")
        self.assertEqual(game.sent[-1][1]["hold_ms"], expected_hold)

    def test_one_repeat_then_exploration(self):
        game = self.first_attempt()
        self.restart(game, 100)
        for i in range(6):
            pictures.step(game, 7 if i >= 3 else 0, moving=True)
        self.end_attempt(game, 7)
        self.restart(game, 400)
        state = self.player.unfamiliar.timing
        self.assertEqual(state.count, 2)
        self.assertEqual(state.scores, {(8, 2): 7})

    def test_both_digits_after_release(self):
        for digits in ((0, 0, 0, 0), (0, 0, 5, 0), (0, 5, 5, 0), (5, 5, 5, 5),
                       (0, 5, "?", 5), (0, 0, 4, 5)):
            with self.subTest(digits=digits):
                self.restart(self.first_attempt(digits), 400)

    def test_carried_score_and_unclear_goal(self):
        self.restart(self.first_attempt((7, 7, 7, 7), initial=7), 400)
        game = self.start(goal="Avoid a high score.")
        pictures.step(game, moving=True)
        self.assertIsNone(self.player.unfamiliar.timing.paired)

    def test_missing_motion_or_late_restart(self):
        game = self.first_attempt()
        for _ in range(6):
            self.assertEqual(pictures.step(game), "skip")
        self.assertIsNone(self.player.unfamiliar.timing.pending)
        pictures.step(game, moving=True)
        self.assertEqual(game.sent[-1][1]["hold_ms"], 400)
        self.assertFalse(self.player.unfamiliar.timing.history)

    def test_missing_picture_and_refused_retry(self):
        def missing(obs):
            obs.frames.pop()

        def refused(obs):
            obs.last_action["refused"] = True

        for fault in (missing, refused):
            game = self.first_attempt()
            self.assertEqual(pictures.step(game, fault=fault), "skip")
            self.assertEqual(pictures.step(game, moving=True), "skip")
            self.assertTrue(self.player.unfamiliar.timing.interrupted)

    def test_new_episode_forgets_the_first_life(self):
        self.first_attempt()
        old = self.player.unfamiliar.timing
        self.assertTrue(old.repeat_opening)
        self.start()
        fresh = self.player.unfamiliar.timing
        self.assertIsNot(old, fresh)
        self.assertFalse(fresh.repeat_opening or fresh.history or fresh.first_release)

    def test_jump_needs_both_actions_and_uneven_points(self):
        for pair in (JUMP, "[Hold] Glide [Press] Leap", "Tap X to hop. Hold X to fly."):
            game = self.start(pair)
            rising.rise(game, (0, 3, 7, 10))
            self.assertEqual(game.sent[-1], ("press_key", {"key": "x", "hold_ms": 100}))
            self.assertEqual(self.player.unfamiliar.timing.lift.response, 20)
        for values in ((0, 2, 4, 6), (0, 2, "?", 6), (0, 3, 7, 6), (2, 3, 7, 10)):
            game = self.start(JUMP)
            self.assertEqual(rising.rise(game, values), "skip")
        for settings in ({"early": True}, {"still": True}):
            game = self.start(JUMP)
            self.assertEqual(rising.rise(game, (0, 3, 7, 10), **settings), "skip")

    def test_conflicting_commands(self):
        for actions in ("[Tap] Jump", "[Tap] Jump and turn [Hold] Fly", "[Tap] Spin [Hold] Jump",
                        "[Tap] Jump [Hold] Fly [Hold] Glide", "[Hold] Walk [Release] Jump and roll"):
            game = self.start(actions)
            rising.rise(game, (0, 3, 7, 10))
            self.assertIsNone(self.player.unfamiliar.timing.paired)
        for actions in ("[Hold] Run until launch [Tap] Jump", "Hold Z to glide. Tap X to jump."):
            self.assertIsNone(agent.single_key_play((ENTRY + actions).lower(), pictures.GOAL.lower()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    study = args.benchmarks / "round-entry"
    sys.path[:0] = [str(path) for path in (args.modules, args.kit, study / "one-key",
                                           study / "score-feedback", study / "rising-score")]
    import agent
    from gga import protocol
    import test_feedback as pictures
    import test_rising as rising
    import test_timing as timing

    assert Path(agent.__file__).resolve().parent == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    timing.protocol = protocol
    timing.controls = protocol.tools(640, 400)
    pictures.harness = timing
    rising.pictures = pictures
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(PairedControlTests)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    print(json.dumps(dict(tests=result.testsRun, passed=True,
                          agent=sha256(Path(agent.__file__).read_bytes()).hexdigest()), indent=2))
