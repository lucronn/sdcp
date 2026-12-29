"""Regression tests at the SDK step boundary using synthetic picture sequences."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw

BRIEF = "Only key: Enter. Press Enter to start or restart. [Tap] bounce [Hold] float"
GOAL = "Stay in the air as long as possible."


@lru_cache(maxsize=64)
def picture(index):
    screen = Image.new("RGB", (640, 400), "#dedede")
    x = 130 + 4 * index
    ImageDraw.Draw(screen).rectangle((x, 90, x + 30, 135), fill="#007e71")
    out = BytesIO()
    screen.save(out, "JPEG")
    return out.getvalue()


class Game:
    def __init__(self, player, brief=BRIEF, goal=GOAL):
        self.bot = player
        self.info = dict(controls=brief, description=goal, fps=20, grid_frames=4, width=640, height=400)
        self.tick = 0
        self.position = 0
        self.sent = []
        self.program = None

    def observe(self, moving=False):
        self.tick += 4
        tick = self.tick
        last = {}
        if self.sent:
            tool, params = self.sent[-1]
            last = dict(tool=tool, ok=True, error=None, frame=tick, run_frame=tick - 3, received_frame=tick - 3)
            if tool == "press_key":
                self.program = dict(keys=[params["key"]], buttons=[], x=None, y=None, start_frame=tick,
                                    end_frame=tick + params.get("hold_ms", 100) // 50)
        if self.program and tick >= self.program["end_frame"]:
            self.program = None
        held = dict(keys=self.program["keys"] if self.program else [], buttons=[], pointer=None)
        frames = []
        for frame in range(tick - 3, tick + 1):
            self.position = (self.position + int(moving)) % 64
            frames.append((frame / 20, picture(self.position)))
        return protocol.Observation(image=frames[-1][1], elapsed_s=tick / 20, info=self.info, frame=tick,
                                    frames=frames, last_action=last, held=held,
                                    program=[self.program] if self.program else [],
                                    program_left_s=(self.program["end_frame"] - tick) / 20 if self.program else 0)

    def reply(self, obs, catalog=None):
        if catalog is None:
            catalog = controls
        reply = self.bot.step(obs, catalog)
        protocol.validate(reply.tool, reply.params, 640, 400)
        if reply.tool == "press_key":
            assert not obs.held["keys"] and not obs.held["buttons"] and not obs.program_left_s
            assert 50 <= reply.params["hold_ms"] <= 3000
        self.sent.append((reply.tool, reply.params))
        return reply.tool

    def step(self, moving=False):
        return self.reply(self.observe(moving))

    def play(self, lives):
        assert self.step() == "press_key"
        assert self.step() == "skip"
        for duration in lives:
            for _ in range(duration // 4):
                self.step(True)
            for _ in range(4):
                self.step(False)
            assert not self.bot.unfamiliar.timing.pending
            assert self.step(False) == "press_key"
            assert self.bot.unfamiliar.timing.pending
            assert self.step(False) == "skip"
        self.step(True)
        return self.bot.unfamiliar.timing


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = agent.Agent()

    def test_bindings(self):
        for description, expected in (
                (BRIEF, ("Enter", True, True)),
                ("Space is the only button. Press Space to start or retry after game over.\n[Hold]\nMove", ("Space", False, True)),
                ("Tap Z to begin. Tap Z to spin. Press Z to try again.", ("z", True, False)),
                ("Use only Spacebar. Spacebar: start / roll / retry.", ("Space", True, False)),
                ("Press X to start, hold X to climb, press X to restart.", ("x", False, True)),
                ("Space: start, jump, play again", ("Space", True, False))):
            with self.subTest(brief=description):
                self.assertEqual(agent.single_key_play(description.lower(), GOAL.lower()), expected)
                game = Game(self.agent, description)
                self.assertEqual(game.step(), "press_key")
                self.assertEqual(game.sent[-1][1]["key"], expected[0])
                self.assertIsNotNone(game.bot.unfamiliar.timing)

    def test_restrictions(self):
        for change in ("Press Enter to start.", "Press Enter to start or retry.",
                       "Use only X. Press Y to start. Hold X to drop. Press X to retry.",
                       "Press Space to start. Tap Z to boost. Press Space to restart.",
                       "Press Space to start. [Tap] Go. Press Space to restart.",
                       "Release X to begin. Hold X to accelerate. Press X to retry.",
                       "Tap Z to begin. Tap Z to spin. Hold Z to restart.",
                       BRIEF + ". Click to begin.", BRIEF + ". Use the arrows to steer.",
                       BRIEF + ". Press Y to exit.", BRIEF.replace("bounce", "wait"),
                       BRIEF.replace("restart", "pause"), BRIEF.replace("[Tap]", "[Left]"),
                       BRIEF.replace("Enter to", "Space to"), BRIEF.replace("start or ", ""),
                       BRIEF.replace("Enter to", "Enter only once to"),
                       BRIEF.replace("float", "float after the flash")):
            with self.subTest(brief=change):
                self.assertIsNone(agent.single_key_play(change.lower(), GOAL.lower()))
        for restriction in ("Never hold.", "Do not press Enter yet.", "Restart if the gate opens.",
                            "Tap only after the dot appears.", "Mouse required.", "Press R to reset."):
            with self.subTest(goal=restriction):
                self.assertIsNone(agent.single_key_play(BRIEF.lower(), restriction.lower()))

    def test_controls_or_pixels_missing(self):
        for defect in ("held", "button", "busy", "program", "jpeg", "time", "frames", "tools", "size"):
            with self.subTest(defect=defect):
                game = Game(self.agent)
                obs = game.observe()
                if defect == "held":
                    obs.held["keys"] = ["a"]
                if defect == "button":
                    obs.held["buttons"] = ["left"]
                if defect == "busy":
                    obs.program_left_s = .1
                if defect == "program":
                    obs.program = [dict(keys=["a"], buttons=[])]
                if defect == "jpeg":
                    obs.frames[1] = (.1, b"damaged")
                if defect == "time":
                    obs.frames[1] = (.15, obs.image)
                if defect == "frames":
                    obs.frames.pop(0)
                if defect == "size":
                    obs.info["height"] = 500
                catalog = [tool for tool in controls if tool.name != "press_key"] if defect == "tools" else controls
                self.assertEqual(game.reply(obs, catalog), "skip")

    def test_failed_or_incomplete_delivery(self):
        for update in (dict(ok=False), dict(error="failure"), dict(dropped=[dict(code="input_failed")]),
                       dict(refused=True), dict(replaced=True), dict(received_frame=4),
                       dict(frame=9), dict(tool="skip"), dict(notice="timeout")):
            with self.subTest(receipt=update):
                game = Game(self.agent)
                self.assertEqual(game.step(), "press_key")
                obs = game.observe()
                obs.last_action.update(update)
                self.assertEqual(game.reply(obs), "skip")
                self.assertEqual(game.step(True), "skip")
                self.assertFalse(game.bot.unfamiliar.timing.history)

    def test_no_animation(self):
        game = Game(self.agent)
        self.assertEqual(game.step(), "press_key")
        for _ in range(25):
            self.assertEqual(game.step(), "skip")
        self.assertFalse(game.bot.unfamiliar.timing.history)

    def test_shot_timing(self):
        from types import SimpleNamespace

        def screen(x):
            image = Image.new("RGB", (640, 400), "#ededed")
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 340, 639, 399), fill="#777777")
            draw.rectangle((304, 308, 335, 339), fill="#3b3b3b")
            if x is not None:
                draw.rectangle((x - 13, 112, x + 12, 138), fill="#e13f18")
            out = BytesIO()
            image.save(out, "JPEG")
            return out.getvalue()

        for before, after, expected in ((None, None, False), (400, 380, False),
                                        (363, 345, True), (360, 377, False)):
            obs = SimpleNamespace(frames=[(0, screen(before))], image=screen(after))
            self.assertIs(agent.shot_alignment(obs), expected)

    def test_same_velocity_different_altitudes(self):
        def movement(offset, tap):
            tracker = agent.JumpTiming()
            for tick, y in enumerate((90, 94, 106, 128, 159, 150), 1):
                canvas = Image.new("RGB", (640, 400), "#eeeeee")
                draw = ImageDraw.Draw(canvas)
                draw.rectangle((190, y + offset, 221, y + offset + 31), fill="#00b382")
                out = BytesIO()
                canvas.save(out, "JPEG")
                if tick == 6 and tap:
                    tracker.response = tick * 4
                suggestion = tracker.observe(out.getvalue(), 4 * tick)
                if tick < 6:
                    self.assertIsNone(suggestion)
            self.assertIsNone(tracker.observe(picture(1), 28))
            self.assertFalse(tracker.taps)
            return suggestion

        self.assertIs(movement(0, True), False)
        self.assertIs(movement(120, True), True)
        self.assertIsNone(movement(120, False))

    def test_interrupted_picture_strip(self):
        game = Game(self.agent)
        game.step()
        game.step()
        obs = game.observe(True)
        game.reply(obs)
        state = game.bot.unfamiliar.timing
        self.assertEqual(state.decide(obs, controls), ("skip", {}))
        missing = game.observe(True)
        missing.frames.pop(1)
        self.assertEqual(game.reply(missing), "skip")
        self.assertTrue(state.interrupted)
        self.assertFalse(state.history)

    def test_learning_and_reset(self):
        a = Game(self.agent)
        first = a.play([72, 44, 56])
        self.assertEqual(list(first.history), list(zip(first.plans[:3], (72, 44, 56))))
        self.assertEqual(first.plan, first.plans[0])
        b = Game(self.agent)
        second = b.play([44, 72, 56])
        self.assertIsNot(first, second)
        self.assertEqual(second.plan, first.plans[1])
        self.assertEqual(second.count, 3)
        again = Game(self.agent)
        third = again.play([72, 44, 56])
        self.assertEqual(first.plan, third.plan)
        self.assertEqual(a.sent, again.sent)
        self.assertNotEqual(a.sent, b.sent)

    def test_bad_retry(self):
        game = Game(self.agent)
        game.step()
        game.step()
        for _ in range(12):
            game.step(True)
        for _ in range(5):
            game.step(False)
        timing = game.bot.unfamiliar.timing
        self.assertTrue(timing.pending)
        obs = game.observe()
        obs.last_action["ok"] = False
        self.assertEqual(game.reply(obs), "skip")
        self.assertEqual(game.step(True), "skip")
        self.assertFalse(timing.history)

    def test_late_first_press_loses_credit(self):
        game = Game(self.agent, "Tap X to start. Tap X to spin. Tap X to retry.")
        game.step()
        game.step()
        game.step(True)
        game.step(True)
        for _ in range(6):
            game.step(False)
        game.step(True)
        timing = self.agent.unfamiliar.timing
        self.assertEqual(list(timing.history), [(timing.plans[0], 0)])
        self.assertEqual(timing.plan, timing.plans[1])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "report"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga import protocol

    controls = protocol.tools(640, 400)
    assert Path(agent.__file__).parent.resolve() == args.modules and Path(protocol.__file__).parents[1] == args.kit
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(TimingTests)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    report = dict(passed=True, tests=result.testsRun, modules={"agent.py": sha256(Path(agent.__file__).read_bytes()).hexdigest()})
    with args.report.open("x") as output:
        print(json.dumps(report, indent=2), file=output)
