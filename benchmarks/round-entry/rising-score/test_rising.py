"""Exercise rising counters, receipt failures and the released-button choice."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


def rise(session, values, *, early=False, still=False, fault=None):
    observation = session.observe()
    positions = [0, 1, 2, 3]
    if early:
        positions = [1, 2, 3, 4]
    if still:
        positions = [0, 0, 0, 0]
    frames = [pictures.photo(str(value), position=session.position + offset)
              for value, offset in zip(values, positions, strict=True)]
    session.position += positions[-1]
    observation.image = frames[-1]
    observation.frames[:] = pictures.packet(*frames, start=observation.frame - 4)
    if fault:
        fault(observation)
    return session.reply(observation)


class StartTests(unittest.TestCase):
    def start(self, values=(0, 2, 4, 6), *, delivery_moves=False, receipt=None, **settings):
        session = pictures.game(agent.Agent())
        self.assertEqual(pictures.step(session), "press_key")
        self.assertEqual(pictures.step(session, moving=delivery_moves, fault=receipt), "skip")
        self.assertEqual(rise(session, values, **settings), "skip")
        return session, session.bot.unfamiliar.timing

    def retry(self, session, prior=32):
        pictures.step(session, prior, True)
        for _ in range(5):
            pictures.step(session, prior)
        self.assertEqual(session.sent[-1][0], "press_key")
        self.assertEqual(pictures.step(session, prior), "skip")

    def test_digit_intervention(self):
        # The positions and receipts match. Change only the middle digit.
        for values, action in [((0, 2, 4, 6), "skip"), ((0, 2, 5, 6), "press_key")]:
            session, state = self.start(values)
            self.assertTrue(state.points.rising)
            self.assertIsNone(state.points.peak)
            for n in range(3):
                pictures.step(session, 7 + n, moving=True)
            self.assertEqual(session.tick, 24)
            self.assertEqual(session.sent[-1][0], action)

    def test_peak_needs_two_readings(self):
        session, state = self.start()
        pictures.step(session, [8, 9, 9, 84], True)
        self.assertEqual((state.points.peak, state.points.at), (9, 15))
        pictures.step(session, [8, 85, "?", 85], True)
        self.assertEqual(state.points.peak, 9)

    def test_released_attempt_and_restart(self):
        session, state = self.start()
        self.assertEqual(state.plan, state.RELEASED)
        self.retry(session)
        rise(session, [32, 2, 4, 6])
        self.assertTrue(state.points.rising)
        self.assertIsNone(state.points.peak)
        self.assertEqual(state.scores, {state.RELEASED: 32})
        self.assertEqual(state.plan, state.plans[0])
        self.assertEqual(state.count, 1)

    def test_stale_and_conflicting_values(self):
        for sample, prior in [([32, 2, 5, 6], 32), ([32, "?", 4, 6], 32),
                              ([3, 2, 4, 6], 3), ([9, 2, 4, 6], 32)]:
            session, state = self.start()
            self.retry(session, prior)
            rise(session, sample)
            pictures.step(session, 44, moving=True)
            self.assertFalse(state.points.rising)
            self.assertIsNone(state.points.peak)

    def test_ambiguous_motion_or_digits(self):
        for options in (dict(early=True), dict(still=True), dict(delivery_moves=True),
                        dict(values=(0, 2, "?", 6)), dict(values=(0, 2, 1, 6)), dict(values=(4, 5, 6, 7))):
            with self.subTest(options=options):
                _, state = self.start(**options)
                self.assertIsNone(state.rise)
                self.assertFalse(state.points.rising)

    def test_receipts_and_incomplete_picture(self):
        def refused(observation):
            observation.last_action["refused"] = True

        def incomplete(observation):
            observation.frames.pop(0)

        for settings in (dict(receipt=refused), dict(fault=incomplete)):
            session, state = self.start(**settings)
            self.assertIsNone(state.rise)
            self.assertTrue(state.interrupted)
            self.assertEqual(pictures.step(session, moving=True), "skip")

    def test_classic_zero_and_episode_reset(self):
        session, state = self.start()
        self.retry(session)
        rise(session, [32, 0, 0, 1])
        self.assertFalse(state.points.rising)
        self.assertEqual(state.points.zero, session.tick - 1)
        pictures.step(session, [2, 3, 3, 4], True)
        self.assertEqual(state.points.peak, 3)
        new = pictures.game(session.bot)
        pictures.step(new)
        next_state = session.bot.unfamiliar.timing
        self.assertIsNot(state, next_state)
        self.assertIsNone(next_state.rise)
        self.assertFalse(next_state.history or next_state.scores)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args = cli.parse_args()
    rounds = args.benchmarks / "round-entry"
    sys.path[:0] = [str(args.modules), str(args.kit), str(rounds / "score-feedback"), str(rounds / "one-key")]
    import agent
    from gga import protocol
    import test_feedback as pictures
    import test_timing as timing

    assert Path(agent.__file__).parent.resolve() == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    pictures.harness = timing
    timing.protocol = protocol
    timing.controls = protocol.tools(512, 320)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(StartTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    print(json.dumps(dict(tests=result.testsRun, agent=sha256(Path(agent.__file__).read_bytes()).hexdigest())))
