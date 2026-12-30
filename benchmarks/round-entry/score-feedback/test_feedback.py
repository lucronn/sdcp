"""Exercise score feedback through the packaged player using independent moving JPEGs."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


GOAL = "Get the highest score you can. You can play again after game over."
TAP = "Only key: X. Press X to start or retry. [Tap] Turn"
HOLD = "Space is the only button. Press Space to start or retry after game over.\n[Hold]\n Hold rope"
PRINT = {
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###",
    "2": "### ..# ### #.. ###", "3": "### ..# ### ..# ###",
    "4": "#.# #.# ### ..# ..#", "5": "### #.. ### ..# ###",
    "6": "### #.. ### #.# ###", "7": "### ..# .#. .#. .#.",
    "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ###",
    "?": "### ### ### ### ###", "-": "... ... ### ... ...", " ": "... ... ... ... ...",
}


@lru_cache(maxsize=128)
def photo(score="0", x=35, scale=4, reverse=False, quality=82, extra="", position=0):
    background, ink = (35, 231) if reverse else (226, 38)
    screen = Image.new("L", (512, 320), background)
    draw = ImageDraw.Draw(screen)

    def digits(text, origin):
        for i, digit in enumerate(text):
            for j, row in enumerate(PRINT[digit].split()):
                for k, dot in enumerate(row):
                    if dot == "#":
                        left, top = origin + (4 * i + k) * scale, 12 + j * scale
                        draw.rectangle((left, top, left + scale - 1, top + scale - 1), fill=ink)

    digits(score, x)
    digits(extra, 176)
    digits("333", 404)
    left = 80 + (position % 50) * 5
    draw.rectangle((left, 154, left + 40, 189), fill=ink)
    buffer = BytesIO()
    screen.convert("RGB").save(buffer, "JPEG", quality=quality)
    return buffer.getvalue()


def packet(*images, start=0):
    return [((i + start) / 20, image) for i, image in enumerate(images, 1)]


def strip(**style):
    image = photo(**style)
    return agent.ScoreStrip.locate(packet(image, image, image, image), (512, 320))


class DigitTests(unittest.TestCase):
    def test_styles_and_whole_numbers(self):
        for style in (dict(x=18, scale=3), dict(x=141, scale=6, reverse=True),
                      dict(x=60, quality=38), dict(x=105, scale=2, reverse=True)):
            reader = strip(**style)
            self.assertIsNotNone(reader)
            for value in ("0", "1", "2", "99", "100", "304", "5678", "1920"):
                self.assertEqual(reader.read(photo(value, **style)), int(value), (style, value))

    def test_ambiguous_opening(self):
        for score, extra in (("", ""), ("10", ""), ("?", ""), ("0", "0"), ("00", ""), ("0", "12")):
            self.assertIsNone(strip(score=score, extra=extra))
        frames = packet(photo(""), photo("0"), photo(""), photo("0"))
        self.assertIsNone(agent.ScoreStrip.locate(frames, (512, 320)))
        conflict = packet(photo(), photo(), photo(extra="0"), photo(extra="0"))
        self.assertIsNone(agent.ScoreStrip.locate(conflict, (512, 320)))

    def test_missing_and_damaged_digits(self):
        reader = strip()
        for bad in ("", "?", "1?", "?2", "010", "-12", "12?3", "2 4"):
            self.assertIsNone(reader.read(photo(bad)), bad)

    def test_visible_points(self):
        life = agent.AttemptScore()
        for frame, value in enumerate([0, 0, 8, 90], 1):
            life.observe(frame, value)
        self.assertEqual((life.zero, life.peak), (2, 0))
        for frame, value in enumerate([90, 0, 0, 2], 5):
            life.observe(frame, value)
        self.assertEqual((life.peak, life.at), (90, 5))

    def test_fresh_counter_required(self):
        life = agent.AttemptScore()
        for frame in range(1, 5):
            life.observe(frame, 8)
        self.assertIsNone(life.peak)
        for frame, value in enumerate([0, 0, 8, None, 8, 6, 2, 2], 5):
            life.observe(frame, value)
        self.assertEqual((life.peak, life.at), (2, 12))

    def test_objectives(self):
        for goal in (GOAL, "Raise your score.", "Collect as many points as possible."):
            self.assertTrue(agent.score_objective(goal.lower()))
        for goal in ("Earn the lowest score.", "Avoid a high score.", "Stay alive.", "Ignore your high score.",
                     "Maximize the time left.", "Lose points to lower your high score."):
            self.assertFalse(agent.score_objective(goal.lower()))


def game(player, brief=TAP, goal=GOAL):
    instance = harness.Game(player, brief, goal)
    instance.info.update(width=512, height=320)
    return instance


def step(session, points=0, moving=False, fault=None):
    obs = session.observe(moving)
    values = points if isinstance(points, list) else [points] * 4
    # Use the harness position at the end of the packet for the first still image too.
    images = [photo(str(value), position=(session.position - offset) % 64 if moving else session.position)
              for offset, value in zip((3, 2, 1, 0), values, strict=True)]
    obs.frames[:] = packet(*images, start=obs.frame - 4)
    obs.image = images[-1]
    if fault:
        fault(obs)
    return session.reply(obs)


def three_lives(player, points, goal=GOAL):
    session = game(player, goal=goal)
    assert step(session) == "press_key"
    assert step(session) == "skip"
    for ticks, value in zip((20, 12, 16), points, strict=True):
        for n in range(ticks):
            step(session, value if n >= ticks - 4 else 0, True)
        for _ in range(5):
            step(session, value)
        assert session.sent[-1][0] == "press_key"
        assert step(session, value) == "skip"
    step(session, 0, True)
    return session, player.unfamiliar.timing


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.player = agent.Agent()

    def test_repeated_verb(self):
        for obj in ("Hold rope", "Hold the line", "Hold a shield"):
            for join in ("\n ", "\n", "  "):
                text = HOLD.split("]\n")[0] + "]" + join + obj
                session = game(self.player, text)
                self.assertEqual(step(session), "press_key")
                self.assertEqual(step(session), "skip")
                for _ in range(9):
                    step(session, 0, True)
                moves = [params for tool, params in session.sent if tool == "press_key"]
                self.assertGreaterEqual(len(moves), 2)
                self.assertTrue(all(p["key"] == "Space" for p in moves))

    def test_repeated_verb_conflicts(self):
        for other in ("Hold Enter", "Hold Shift", "Hold Tab", "Hold the key", "Hold Space instead",
                      "Tap rope", "Release rope", "Hold X", "Hold down", "Hold 1", "Hold F2",
                      "Hold until ready", "Hold rope and press Z", "Hold for three seconds",
                      "Hold then release", "Hold a", "Hold right", "Hold if green"):
            brief = HOLD.replace("Hold rope", other)
            self.assertIsNone(agent.single_key_play(brief.lower(), GOAL.lower()), brief)
            self.assertEqual(step(game(self.player, brief)), "skip", brief)
        for brief in (HOLD.replace(" or retry", ""), HOLD.replace("Press Space", "Press Y")):
            self.assertIsNone(agent.single_key_play(brief.lower(), GOAL.lower()))

    def test_points_change_the_next_action(self):
        first, a = three_lives(self.player, (1, 1, 2))
        self.assertEqual(a.scores, dict(zip(a.plans, (1, 1, 2))))
        self.assertEqual(a.plan, a.plans[2])
        self.assertEqual(list(a.history), list(zip(a.plans, (80, 48, 64))))
        self.assertEqual(first.sent[-1][0], "skip")
        second, b = three_lives(self.player, (1, 2, 1))
        self.assertEqual(b.plan, b.plans[1])
        self.assertEqual(a.history, b.history)
        self.assertEqual(second.sent[-1][0], "press_key")
        self.assertEqual(first.sent[:-1], second.sent[:-1])
        other, c = three_lives(self.player, (1, 1, 2))
        self.assertEqual(a.plan, c.plan)
        self.assertEqual(first.sent, other.sent)

    def test_unscored_movement(self):
        _, a = three_lives(self.player, (0, 0, 0))
        self.assertEqual(a.plan, a.plans[0])
        _, b = three_lives(self.player, (1, 3, 2), "Stay alive.")
        self.assertEqual(b.scores, {})
        self.assertEqual(b.plan, b.plans[0])

    def test_score_alone_cannot_confirm_an_attempt(self):
        session = game(self.player)
        step(session)
        step(session)
        for n in range(15):
            self.assertEqual(step(session, n % 9), "skip")
        state = self.player.unfamiliar.timing
        self.assertIsNone(state.plan)
        self.assertFalse(state.history or state.scores)

    def test_movement_beside_score(self):
        session = game(self.player)
        step(session)
        step(session)
        obs = session.observe()
        images = []
        for x in (84, 90, 96, 102):
            with Image.open(BytesIO(photo())) as image:
                ImageDraw.Draw(image).rectangle((x, 14, x + 12, 29), fill="black")
                output = BytesIO()
                image.save(output, "JPEG", quality=92)
                images.append(output.getvalue())
        obs.frames[:] = packet(*images, start=8)
        obs.image = images[-1]
        session.reply(obs)
        state = self.player.unfamiliar.timing
        self.assertEqual(state.plan, state.plans[0])
        self.assertEqual(state.last_change, 12)

    def test_late_restart_can_explore_without_credit(self):
        session = game(self.player)
        step(session)
        step(session)
        for i in range(10):
            step(session, int(i >= 5), True)
        for _ in range(5):
            step(session, 1)
        state = self.player.unfamiliar.timing
        self.assertTrue(state.pending)
        for _ in range(6):
            step(session, 1)
        step(session, 0, True)
        self.assertFalse(state.history or state.scores)
        self.assertEqual(state.plan, state.plans[1])

    def test_new_episode_clears_credit(self):
        _, old = three_lives(self.player, (2, 3, 4))
        new = game(self.player)
        step(new)
        state = self.player.unfamiliar.timing
        self.assertIsNot(state, old)
        self.assertFalse(state.scores or state.history or state.points.peak)

    def test_bad_receipt_or_incomplete_retry(self):
        def reject(obs):
            obs.last_action["refused"] = True

        def missing_picture(obs):
            obs.frames.pop(0)

        def still_held(obs):
            obs.program_left_s = 4

        for failure in (reject, missing_picture, still_held):
            session = game(self.player)
            step(session)
            step(session)
            for n in range(10):
                step(session, int(n >= 6), True)
            for _ in range(5):
                step(session, 1)
            state = self.player.unfamiliar.timing
            self.assertEqual(state.pending[-1], 1)
            self.assertEqual(step(session, 1, fault=failure), "skip")
            self.assertEqual(step(session, 0, True), "skip")
            self.assertTrue(state.interrupted)
            self.assertFalse(state.history or state.scores)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks", "report"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/one-key")]
    import agent
    from gga import protocol
    import test_timing as harness

    assert Path(agent.__file__).resolve().parent == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    harness.protocol = protocol
    harness.controls = protocol.tools(512, 320)
    run = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    assert run.wasSuccessful() and not run.skipped and not run.expectedFailures
    pins = {"agent.py": sha256(Path(agent.__file__).read_bytes()).hexdigest()}
    with args.report.open("x") as out:
        print(json.dumps(dict(passed=True, tests=run.testsRun, modules=pins), indent=2), file=out)
