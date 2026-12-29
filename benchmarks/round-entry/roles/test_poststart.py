"""Check control reading and first moves on the previous independent camera archive."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


class RoleTests(unittest.TestCase):
    def first_play(self, game, role="trial"):
        player = agent.Agent()
        obs = requests(game, role, 7)
        for index, frame in enumerate(obs):
            action = player.step(frame, tools(640, 400))
            if index == 0:
                if game == "aim":
                    self.assertEqual(action.tool, "click")
                    self.assertLess(dist((action.params["x"], action.params["y"]), (320, 217)), 4)
                else:
                    expected = "Enter" if game == "field" else "Space"
                    self.assertEqual((action.tool, action.params), ("press_key", {"key": expected}))
            elif index == 1:
                self.assertEqual(action.tool, "skip")
            elif action.tool != "skip":
                self.assertIn(action.tool, ("click", "drag"))
                return action, obs[index + 1]
        self.fail("No move after entry")

    def test_caption(self):
        drag = requests("drag", "proof", 3)
        field = requests("field", "trial", 3)
        for frames, key, other in ((drag, "Space", "Enter"), (field, "Enter", "Space")):
            self.assertTrue(agent.key_prompt(frames[0].image, key))
            self.assertFalse(agent.key_prompt(frames[0].image, other))
            self.assertFalse(agent.key_prompt(frames[2].image, key))

    def test_reveal(self):
        move, following = self.first_play("field")
        self.assertEqual(move.tool, "click")
        self.assertGreaterEqual(following.frame, 16)

    def test_game_side(self):
        info = requests("discs", "trial", 1)[0].info
        goal, controls = info["description"], info["controls"]
        self.assertEqual(disc_side(controls, goal), "black")
        for conflict in ("You play white.", "The computer plays black.", "Never play black."):
            self.assertIsNone(disc_side(controls, goal + " " + conflict))

    def test_legal_square_on_dim_grid(self):
        action, after = self.first_play("discs")
        self.assertEqual(after.frame, 16)
        self.assertTrue(any(dist((action.params["x"], action.params["y"]), p) < 4
                            for p in ((180, 156), (140, 196), (260, 236), (220, 276))))

    def test_moving_shot(self):
        action, after = self.first_play("aim")
        shot = action.params["x"], action.params["y"]
        for color, expected in (("red", True), ("green", False)):
            objects = centers(after.image, (640, 400), color, agent.hue_mask, agent.component_boxes)
            self.assertTrue(objects)
            self.assertEqual(any(dist((x, y), shot) < d * .4 for x, y, d in objects), expected)

    def test_novel_subject_requires_consensus(self):
        goal = "hit as many drifting blue lanterns as possible and leave the orange lanterns alone"
        click = "aim using your mouse and left-click a blue lantern to score a point"
        result = target_intent(*agent.pointer_phrases(click, goal), agent.COLOR_NAME)
        self.assertIsNotNone(result)
        self.assertEqual((result.color, result.excluded, result.moving), ("blue", ("orange",), True))
        for other in ("blue lanterns", "orange apples", "orange switches or lanterns"):
            altered = goal.replace("orange lanterns", other)
            self.assertEqual(agent.pointer_phrases(click, altered), (click, altered))
        for word in ("hazard", "button", "mine", "penalty"):
            pair = (click.replace("lantern", word), goal.replace("lantern", word))
            self.assertEqual(agent.pointer_phrases(*pair), pair)

    def test_direction_and_release(self):
        action, _ = self.first_play("drag", "proof")
        self.assertEqual(action.tool, "drag")
        for key, expected in zip(("x", "y", "x2", "y2"), (145, 228, 481, 228)):
            self.assertAlmostEqual(action.params[key], expected, delta=3)

    def test_ambiguous_interior(self):
        frame = requests("drag", "proof", 3)[2].image
        for color in ("red", "blue"):
            image = Image.open(BytesIO(frame)).convert("RGB")
            ImageDraw.Draw(image).ellipse((275, 160, 315, 200), fill=color)
            out = BytesIO()
            image.save(out, "JPEG", quality=94)
            self.assertIsNone(locate(out.getvalue(), image.size, ("red", "blue"),
                                     agent.hue_mask, agent.component_boxes))

    def test_drop_conditions(self):
        info = requests("drag", "proof", 1)[0].info
        move = info["controls"].split(". ", 1)[1].lower()
        text = info["description"].lower()
        for other in (text.replace("blue", "purple"), text.replace("red", "green"),
                      text + " Wait for a bell.", text.replace("earns", "sometimes earns"),
                      text.replace("each successful", "only the first")):
            self.assertEqual(agent.pointer_phrases(move, other), (move, other))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from directed import locate
    from disc_board import disc_side
    from gga.protocol import Observation, tools
    from targeting import centers, target_intent

    helpers = Path(__file__).resolve().parents[1] / "scope/test_mouse.py"
    requests = run_path(str(helpers), init_globals={"args": args, "Observation": Observation})["requests"]
    result = unittest.main(argv=["roles"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 9 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "disc_board.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
