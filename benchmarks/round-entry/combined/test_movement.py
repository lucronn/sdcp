"""Check the first movement and episode boundaries on the packaged SDK interface."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class MovementTests(unittest.TestCase):
    def setUp(self):
        self.player = agent.Agent()

    def start(self, action, *, fault=None):
        brief = "Only key: X. Press X to start or retry. " + action
        session = pictures.game(self.player, brief)
        self.assertEqual(pictures.step(session), "press_key")
        self.assertEqual(session.sent[0][1]["hold_ms"], 100)
        self.assertEqual(pictures.step(session, fault=fault), "skip")
        pictures.step(session, moving=True)
        return session

    def test_motion_uses_declared_action(self):
        for instruction in ("[Hold] Walk", "[Hold]\nRun", "[Hold] Move", "Hold X to advance."):
            with self.subTest(instruction=instruction):
                game = self.start(instruction)
                hold = 100 if args.control else 1300
                self.assertEqual(game.sent[-1], ("press_key", {"key": "x", "hold_ms": hold}))
                self.assertEqual(game.tick, 12)
                if not args.control:
                    for _ in range(7):
                        self.assertEqual(pictures.step(game, moving=True), "skip")
                    self.assertEqual(pictures.step(game, moving=True), "press_key")
                    self.assertEqual(game.tick, 44)

    def test_object_release_and_ambiguous_hold(self):
        for instruction in ("[Hold] Thrust up", "[Hold] Hold the line", "[Hold] Hold a walk",
                            "[Hold] Walk [Release] Jump", "[Hold] Walk and turn",
                            "[Hold] Move [Hold] Run"):
            with self.subTest(instruction=instruction):
                game = self.start(instruction)
                self.assertEqual(game.sent[-1], ("press_key", {"key": "x", "hold_ms": 100}))
        self.assertEqual(self.start("[Hold] Walk [Tap] Jump").sent[-1][0], "skip")

    def test_conflicting_bindings_and_conditions(self):
        for instruction in ("Hold Z to walk.", "[Hold] Run until red", "[Hold] Move only once"):
            brief = "Only key: X. Press X to start or retry. " + instruction
            game = pictures.game(self.player, brief)
            self.assertEqual(pictures.step(game), "skip")
            self.assertIsNone(agent.single_key_play(brief.lower(), pictures.GOAL.lower()))

    def test_missing_frame_or_bad_receipt(self):
        def refused(obs):
            obs.last_action["refused"] = True

        def incomplete(obs):
            obs.frames.pop(0)

        for fault in (refused, incomplete):
            game = self.start("[Hold] Walk", fault=fault)
            self.assertEqual(game.sent[-1][0], "skip")
            self.assertTrue(self.player.unfamiliar.timing.interrupted)

    def test_turn_then_rising_counter_then_movement(self):
        board = turns.delivery(self.player)
        turns.step(board, turns.picture(turns.LATER))
        self.assertEqual(self.player.unfamiliar.timing.turn.direction, 1)

        game = pictures.game(self.player)
        pictures.step(game)
        pictures.step(game)
        self.assertEqual(rising.rise(game, [0, 2, 4, 6]), "skip")
        state = self.player.unfamiliar.timing
        self.assertIsNone(state.turn)
        self.assertTrue(state.points.rising)
        self.assertEqual(state.plan, state.RELEASED)

        self.start("[Hold] Move")
        current = self.player.unfamiliar.timing
        self.assertIsNot(current, state)
        self.assertIsNone(current.rise)
        self.assertFalse(current.history or current.scores or current.turn)
        self.assertEqual(current.plan, (8, 2) if args.control else (32, 26))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    study = args.benchmarks / "round-entry"
    sys.path[:0] = [str(path) for path in (args.modules, args.kit, study / "one-key", study / "score-feedback",
                                           study / "tap-response", study / "rising-score")]
    import agent
    from gga import protocol
    import test_timing as timing
    import test_feedback as pictures
    import test_rising as rising
    import test_turn as turns

    assert Path(agent.__file__).resolve().parent == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    timing.protocol = protocol
    timing.controls = protocol.tools(640, 400)
    turns.timing = pictures.harness = timing
    rising.pictures = pictures
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(MovementTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    print(json.dumps(dict(tests=result.testsRun, control=args.control, passed=True,
                          agent=sha256(Path(agent.__file__).read_bytes()).hexdigest()), indent=2))
