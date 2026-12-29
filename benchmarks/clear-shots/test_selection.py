"""Exercise moving alternatives through the notebook's SDK entry point."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


def scene(*, alternate=True, crossing=True, block_second=False, distract=False, visible=True):
    from test_targeting import request

    obs = request()
    obs.info["description"] = "Hit the red targets. Avoid the green targets."
    obs.frames = []
    for tick in range(-3, 1):
        image = Image.new("RGB", (320, 180), "#202835")
        draw = ImageDraw.Draw(image)
        if visible:
            # The large target reaches (128, 60) at +4. A passing obstacle
            # covers it at +2 even though both endpoints are clear.
            x = 96 + 8*tick
            if distract and tick == -1:
                x += 32
            draw.ellipse((x-13, 47, x+13, 73), fill="#e63535")
            if alternate:
                x = 220 - 4*tick
                draw.ellipse((x-8, 118, x+8, 134), fill="#e63535")
        x = 128 if crossing else 272
        y = 60 + (2-tick)*11
        draw.ellipse((x-8, y-8, x+8, y+8), fill="#25ce53")
        if block_second:
            x = 176 + 7*tick
            draw.ellipse((x-8, 118, x+8, 134), fill="#25ce53")
        data = BytesIO()
        image.save(data, "JPEG", quality=92)
        obs.frames.append(((tick+4)/20, data.getvalue()))
    obs.image = obs.frames[-1][1]
    return obs


def decide(obs):
    from agent import Agent
    from gga.protocol import tools, validate

    reply = Agent().step(obs, tools(320, 180))
    validate(reply.tool, reply.params, 320, 180)
    return reply


class SelectionTests(unittest.TestCase):
    def assert_shot(self, obs, x, y):
        reply = decide(obs)
        self.assertEqual(reply.tool, "click")
        self.assertEqual(reply.params.get("button", "left"), "left")
        self.assertAlmostEqual(reply.params["x"], x, delta=2)
        self.assertAlmostEqual(reply.params["y"], y, delta=2)

    def test_clear_first_choice(self):
        self.assert_shot(scene(crossing=False), 128, 60)

    def test_choose_alternate_during_crossing(self):
        self.assert_shot(scene(), 204, 126)

    def test_only_target_temporarily_blocked(self):
        self.assertEqual(decide(scene(alternate=False)).tool, "skip")

    def test_two_obstacles_cover_both_options(self):
        self.assertEqual(decide(scene(block_second=True)).tool, "skip")

    def test_ambiguous_path_cannot_supply_a_shot(self):
        self.assertEqual(decide(scene(distract=True, crossing=False, alternate=False)).tool, "skip")
        self.assert_shot(scene(distract=True, crossing=False), 204, 126)

    def test_no_target(self):
        self.assertEqual(decide(scene(visible=False)).tool, "skip")

    def test_missing_and_stale_evidence(self):
        for issue in ("one picture", "stale", "image mismatch", "unreadable"):
            obs = scene(crossing=False)
            if issue == "one picture":
                obs.frames = obs.frames[-1:]
            elif issue == "stale":
                obs.frame += 4
            elif issue == "image mismatch":
                obs.image = obs.frames[0][1]
            else:
                obs.frames[0] = (.05, b"corrupt")
            with self.subTest(issue=issue):
                self.assertEqual(decide(obs).tool, "skip")

    def test_active_input_even_without_a_color_restriction(self):
        for changes in (dict(held={"buttons": ["left"]}), dict(held={"keys": ["a"]}),
                        dict(program_left_s=.15), dict(program=[{"buttons": ["left"]}]),
                        dict(program=[{"keys": ["a"]}])):
            for goal in ("Hit the red targets.", "Hit the red targets. Avoid green targets."):
                obs = scene(crossing=False)
                obs.info["description"] = goal
                for name, value in changes.items():
                    setattr(obs, name, value)
                with self.subTest(goal=goal, inputs=changes):
                    self.assertEqual(decide(obs).tool, "skip")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("build", "kit", "benchmarks"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.build.resolve() / "modules"), str(args.kit.resolve()),
                    str(args.benchmarks.resolve() / "unfamiliar-game-coverage")]
    unittest.main(argv=[sys.argv[0]], verbosity=2)
