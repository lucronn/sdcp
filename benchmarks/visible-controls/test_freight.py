"""Exercise crate-delivery instructions, camera evidence and input timing via Agent.step."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = (478, 342)
CONTROLS = "Use arrow keys to move one square and push boxes."
GOAL = "Guide the blue worker to push the yellow box onto the red pad."


def picture(player=(2, 3), box=(3, 3), pad=(5, 3), *, pitch=42, barriers=(), extra=None):
    image = Image.new("RGB", SIZE, "#0f1522")
    draw = ImageDraw.Draw(image)
    for row in range(7):
        for col in range(9):
            x, y = 34 + col * pitch, 28 + row * pitch
            wall = row in (0, 6) or col in (0, 8) or (col, row) in barriers
            color = "#6c7285" if wall else "#263547"
            draw.rectangle((x, y, x + pitch - 4, y + pitch - 4), fill=color)
            inset = pitch // 5
            face = x + inset, y + inset, x + pitch - inset, y + pitch - inset
            if (col, row) in (player, extra):
                draw.ellipse(face, fill="#3058fa")
            elif (col, row) == box:
                draw.rectangle(face, fill="#ffee14")
            elif (col, row) == pad:
                draw.ellipse(face, outline="#ff1520", width=5)
    out = BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue()


def play(data, controls=CONTROLS, goal=GOAL, *, keys=(), pending=0, agent=None, frame=4):
    obs = Observation(data, frame / 20, frame=frame, frames=[(i / 20, data) for i in range(frame - 3, frame + 1)],
                      held=dict(keys=list(keys), buttons=[], pointer=None), program_left_s=pending,
                      info=dict(controls=controls, description=goal, fps=20, grid_frames=4,
                                max_steps=200, width=SIZE[0], height=SIZE[1], remaining_s=20))
    action = (agent or Agent()).step(obs, tools(*SIZE))
    validate(action.tool, action.params, *SIZE)
    return action.tool, action.params


class Freight(unittest.TestCase):
    def test_pictured_route(self):
        for pitch in (36, 42):
            with self.subTest(pitch=pitch):
                self.assertEqual(play(picture(pitch=pitch)), ("press_key", {"key": "ArrowRight"}))
                self.assertEqual(play(picture((3, 4), (3, 3), (3, 1), pitch=pitch)),
                                 ("press_key", {"key": "ArrowUp"}))

    def test_approach_from_behind(self):
        # The worker must first walk around the box. A direct push would trap it.
        data = picture((4, 3), (3, 3), (5, 3), barriers=((4, 4), (1, 3)))
        self.assertEqual(play(data), ("press_key", {"key": "ArrowUp"}))

    def test_shorter_single_box_route(self):
        # Both orders take three pushes. Going up first saves two walking steps.
        data = picture((3, 4), (3, 3), (5, 2))
        self.assertEqual(play(data), ("press_key", {"key": "ArrowUp"}))

    def test_cross_a_known_pad(self):
        obstacles = tuple((x, 3) for x in range(4, 8))
        opening = picture((4, 2), (3, 3), (3, 2), barriers=obstacles)
        covered = picture((3, 2), (3, 3), (3, 2), barriers=obstacles)
        self.assertEqual(play(covered), ("skip", {}))
        agent = Agent()
        left = ("press_key", {"key": "ArrowLeft"})
        self.assertEqual(play(opening, agent=agent), left)
        self.assertEqual(play(covered, agent=agent, frame=8, keys=["ArrowLeft"]), ("skip", {}))
        self.assertEqual(play(covered, agent=agent, frame=12), left)

        agent = Agent()
        self.assertEqual(play(opening, agent=agent), left)
        changed = picture((3, 2), (3, 3), (3, 2), barriers=obstacles[1:])
        self.assertEqual(play(changed, agent=agent, frame=8), ("skip", {}))

    def test_missing_or_ambiguous_evidence(self):
        for settings in (dict(player=None), dict(box=None), dict(pad=None),
                         dict(extra=(6, 2)), dict(box=(1, 1)),
                         dict(barriers=tuple((4, row) for row in range(1, 6)))):
            with self.subTest(settings=settings):
                self.assertEqual(play(picture(**settings)), ("skip", {}))

    def test_conflicts(self):
        data = picture()
        for controls, goal in (
            ("Click to move.", GOAL),
            ("Never use arrow keys to move.", GOAL),
            (CONTROLS, GOAL.replace("push", "never push")),
            (CONTROLS, GOAL.replace("push", "pull")),
            (CONTROLS, GOAL.replace("red", "green")),
            (CONTROLS, GOAL + " Avoid the red pad."),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assertEqual(play(data, controls, goal), ("skip", {}))

    def test_pending_input(self):
        data = picture()
        self.assertEqual(play(data, pending=.1), ("skip", {}))
        self.assertEqual(play(data, keys=["ArrowLeft"]), ("skip", {}))

    def test_previous_rule(self):
        self.assertTrue(crate_rule(CONTROLS, "Place all boxes on marked destinations."))
        self.assertFalse(crate_rule(CONTROLS, "Keep boxes away from the designated zones."))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from crate_puzzle import crate_rule
    from gga.protocol import Observation, tools, validate

    unittest.main(argv=[sys.argv[0]], verbosity=2)
