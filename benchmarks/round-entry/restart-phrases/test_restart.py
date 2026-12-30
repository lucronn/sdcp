"""Test repeated-key instructions and scoreless attempts with SDK pictures and receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


DECLARATION = "Space is the only button. "
RETRY = DECLARATION + "Press Space to start or retry after game over.\n"
AGAIN = DECLARATION + "Press Space to start, and again after dying.\n"
PLAY = "[Tap] Jump\n[Hold] Fly"
START = ("press_key", {"key": "Space", "hold_ms": 100})


def plan(brief):
    return agent.single_key_plan(brief.lower(), pictures.GOAL.lower())


def opening(brief):
    # The independent opening handler can send a key without a timed program.
    game = timing.Game(agent.Agent(), brief, pictures.GOAL)
    reply = game.bot.step(game.observe(), timing.controls)
    protocol.validate(reply.tool, reply.params, 640, 400)
    return reply.tool, reply.params, game.bot.unfamiliar.timing is not None


class RestartTests(unittest.TestCase):
    def test_starter_phrase(self):
        for actions in (PLAY, "[Tap] Turn", "[Hold] Walk", "[Hold] Pull [Release] Release"):
            with self.subTest(actions=actions):
                if args.control:
                    self.assertIsNone(plan(AGAIN + actions))
                    self.assertEqual(opening(AGAIN + actions), ("press_key", {"key": "Space"}, False))
                else:
                    self.assertEqual(plan(AGAIN + actions), plan(RETRY + actions))
                    self.assertEqual(opening(AGAIN + actions), (*START, True))

    def test_matching_keys(self):
        for entry, key in (
            ("Only key: X. PRESS X TO START,\nAND AGAIN AFTER DYING.", "x"),
            ("Use only Enter. Press Enter to start and press Enter again after game over.", "Enter"),
            ("Only button: 7. Press 7 to begin, and again after dying.", "7"),
            (DECLARATION + "Press Space to start. Press it again when you die.", "Space"),
        ):
            with self.subTest(entry=entry):
                brief = entry + "\n" + PLAY
                if args.control:
                    self.assertIsNone(plan(brief))
                else:
                    self.assertEqual(plan(brief), ((key, True, True), False, "jump"))
                    self.assertEqual(opening(brief), ("press_key", {"key": key, "hold_ms": 100}, True))

    def test_natural_end_conditions(self):
        for entry in ("To start, press Space. After losing, tap the same button.",
                      "Space starts the game and restarts it when you die.",
                      "Press Space to start or restart after a loss.",
                      "Tap Space to begin a round, then press it again once the round ends.",
                      "Start with Space. When you lose, hit it again."):
            with self.subTest(entry=entry):
                brief = DECLARATION + entry + "\n" + PLAY
                expected = None if args.control else plan(RETRY + PLAY)
                self.assertEqual(plan(brief), expected)
                if expected:
                    self.assertEqual(opening(brief), (*START, True))

    def test_incomplete_or_conflicting_instructions(self):
        for brief in (AGAIN, AGAIN + "Hold Z to fly.", AGAIN + PLAY + ". Press Enter to exit.",
                      AGAIN.removeprefix(DECLARATION) + PLAY, AGAIN.replace("Press Space", "Press X") + PLAY):
            with self.subTest(brief=brief):
                self.assertIsNone(plan(brief))
        for entry in ("Press Space to start", "Press Space again after dying",
                      "Press Space to start, and press X again after dying",
                      "Press Z to quit? Press Space to start, and again after dying",
                      "Only if green? Press Space to start, and again after dying",
                      "Keep the default settings, press Space to start, and again after dying",
                      "Press Space to start, and again after dying. Press Space to retry",
                      "Press Space to start, and again after jumping",
                      "Press Space to start, and again after dying if green",
                      "Press Space to start, and again after dying and fire",
                      "Press Space to start, and again after dying twice",
                      "Never press Space to start, and again after dying"):
            with self.subTest(entry=entry):
                self.assertIsNone(plan(DECLARATION + entry + ". " + PLAY))
        self.assertIsNone(agent.single_key_plan((AGAIN + PLAY).lower(), "never press while airborne."))


class AttemptTests(unittest.TestCase):
    def start(self, brief=RETRY + PLAY, goal=None, player=None):
        game = pictures.game(player or agent.Agent(), brief, goal or pictures.GOAL)
        pictures.step(game)
        self.assertEqual(game.sent[-1], START)
        return game

    def complete(self, game, digits=0, packets=11):
        self.assertEqual(pictures.step(game), "skip")
        for i in range(packets):
            # Change just one moving packet after the first gameplay press has ended.
            pictures.step(game, digits if i == 6 else 0, moving=True)
        for _ in range(4):
            self.assertEqual(pictures.step(game), "skip")
        pictures.step(game)
        self.assertEqual(game.sent[-1], START)

    def two_attempts(self, first=0, second=0, **options):
        game = self.start(**options)
        self.complete(game, first)
        self.complete(game, second)
        return game

    def next_press(self, game):
        for _ in range(12):
            if pictures.step(game, moving=True) == "press_key":
                return game.sent[-1][1]["hold_ms"]
        self.fail("No gameplay press in 48 moving frames")

    def test_two_scoreless_rhythms(self):
        game = self.two_attempts()
        presses = [(i * 4, action) for i, action in enumerate(game.sent, 1) if action[0] == "press_key"]
        self.assertEqual(presses, [(i, START) for i in (4, 24, 44, 72, 80, 88, 96, 104, 112, 120, 140)])
        self.assertEqual(pictures.step(game), "skip")
        self.assertEqual(self.next_press(game), 100 if args.control else 400)
        self.assertEqual(game.tick, 172 if args.control else 148)
        if args.control:
            return
        other = self.two_attempts(brief=AGAIN + PLAY)
        pictures.step(other)
        self.next_press(other)
        self.assertEqual(other.sent, game.sent)

        # Confirm the longer press, allow it to finish, then earn and bank points.
        state = game.bot.unfamiliar.timing
        probe = state.plan
        for _ in range(3):
            self.assertEqual(pictures.step(game, moving=True), "skip")
        for _ in range(3):
            pictures.step(game, 6, moving=True)
        for _ in range(5):
            pictures.step(game, 6)
        self.assertEqual(game.sent[-1], START)
        pictures.step(game, 6)
        pictures.step(game, moving=True)
        self.assertEqual(state.scores[probe], 6)

    def test_positive_or_obscured_digit(self):
        for digits in ([0, "?", 0, 0], [0, 3, 0, 0], [0, 3, 3, 0]):
            for pair in ((digits, 0), (0, digits)):
                with self.subTest(pair=pair):
                    game = self.two_attempts(*pair)
                    pictures.step(game)
                    self.assertEqual(self.next_press(game), 100)

    def test_requires_hold_and_high_score_goal(self):
        for brief, goal in ((RETRY + "[Tap] Jump", pictures.GOAL), (RETRY + PLAY, "Stay alive.")):
            with self.subTest(brief=brief, goal=goal):
                game = self.two_attempts(brief=brief, goal=goal)
                pictures.step(game)
                self.assertEqual(self.next_press(game), 100)

    def test_no_first_play_press(self):
        game = self.start()
        self.complete(game, packets=2)
        self.complete(game)
        pictures.step(game)
        self.assertEqual(self.next_press(game), 100)

    def test_motion_before_delivery_or_too_late(self):
        for early in (True, False):
            with self.subTest(early=early):
                game = self.two_attempts()
                for _ in range(1 if early else 5):
                    self.assertEqual(pictures.step(game, moving=early), "skip")
                self.assertEqual(self.next_press(game), 100)

    def test_failed_retry_or_incomplete_observation(self):
        for problem, fault in (
            ("refused", lambda obs: obs.last_action.update(refused=True)),
            ("missing receipt", lambda obs: obs.last_action.clear()),
            ("missing picture", lambda obs: obs.frames.pop(1)),
            ("still held", lambda obs: obs.held["keys"].append("Space")),
        ):
            with self.subTest(problem=problem):
                game = self.two_attempts()
                fresh = problem == "still held"
                if fresh:
                    self.assertEqual(pictures.step(game), "skip")
                self.assertEqual(pictures.step(game, moving=fresh, fault=fault), "skip")
                self.assertEqual(pictures.step(game, moving=True), "skip")
                self.assertTrue(game.bot.unfamiliar.timing.interrupted)

    def first_marked_press(self, path):
        from io import BytesIO

        from PIL import Image, ImageDraw

        def marked(obs):
            for index, (t, data) in enumerate(obs.frames):
                with Image.open(BytesIO(data)) as picture:
                    draw = ImageDraw.Draw(picture)
                    for x in centers:
                        draw.rectangle((x - 12, 120, x + 12, 146), fill=(5, 145, 238))
                    out = BytesIO()
                    picture.save(out, "JPEG", quality=88)
                obs.frames[index] = t, out.getvalue()
            obs.image = obs.frames[-1][1]

        game = self.two_attempts()
        self.assertEqual(pictures.step(game), "skip")
        for tick, centers in enumerate(path, 1):
            if pictures.step(game, moving=True, fault=marked) == "press_key":
                return tick * 4, game.sent[-1][1]["hold_ms"]
        self.fail("No response to the moving mark")

    def test_follow_the_return_in_either_direction(self):
        path = [256, 198, 160, 100, 127, 180, 220]
        for motion in (path, [512 - x for x in path], path[:4] + [100] * 4 + path[4:]):
            with self.subTest(motion=motion):
                result = self.first_marked_press([(x,) for x in motion])
                self.assertEqual(result, (28, 100) if args.control else (4 * len(motion), 400))

    def test_end_the_wait(self):
        # Two separated marks, missing evidence, too little motion or no return.
        for motion, frame in (([(140, 320)], 4), ([(256,), (190,), ()], 12),
                              ([(256,)], 20), ([(256,), (190,), (133,)], 100)):
            with self.subTest(frame=frame):
                result = self.first_marked_press(motion + [motion[-1]] * 25)
                self.assertEqual(result, (28, 100) if args.control else (frame, 400))

    def test_episode_reset(self):
        old = self.two_attempts()
        pictures.step(old)
        self.next_press(old)
        fresh = self.start(player=old.bot)
        self.assertFalse(fresh.bot.unfamiliar.timing.history)
        self.complete(fresh)
        pictures.step(fresh)
        self.assertEqual(self.next_press(fresh), 100)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    parser.add_argument("--control", action="store_true", help="Require revision 32's opening and short taps")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    study = args.benchmarks / "round-entry"
    sys.path[:0] = [str(path) for path in (args.modules, args.kit, study / "one-key", study / "score-feedback")]
    import agent
    from gga import protocol
    import test_feedback as pictures
    import test_timing as timing

    assert Path(agent.__file__).resolve().parent == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    timing.protocol = protocol
    timing.controls = protocol.tools(640, 400)
    pictures.harness = timing
    result = unittest.main(exit=False, verbosity=2, argv=[sys.argv[0]]).result
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    print(json.dumps(dict(tests=result.testsRun, control=args.control, passed=True, opening=opening(AGAIN + PLAY),
                          agent=sha256(Path(agent.__file__).read_bytes()).hexdigest()), indent=2))
