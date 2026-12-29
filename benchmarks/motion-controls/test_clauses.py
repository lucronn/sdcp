"""Check that non-action clauses preserve both the click and the exclusions."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


GOAL = ("Hit eight moving cyan orbs in 30 seconds. Each hit lights one dot and moves the orb. "
        "A red mine costs three seconds. First click starts the clock.")
CONTROLS = "Click the moving cyan circle. Aim slightly ahead of its motion. Avoid red mines marked with an X."


def action(goal, controls, *, crossing=False, backdrop=False):
    size = (320, 200)
    frames = []
    for tick in range(4):
        image = Image.new("RGB", size, "#202835")
        draw = ImageDraw.Draw(image)
        if backdrop:
            draw.rectangle((0, 88, 319, 136), fill="#12545a")
        x = 80 + tick * 4
        draw.ellipse((x - 15, 85, x + 15, 115), fill="#20d6df")
        x, y = (102, 50 + tick * 10) if crossing else (215, 105)
        draw.ellipse((x - 10, y - 10, x + 10, y + 10), fill="#eb3030")
        stream = BytesIO()
        image.save(stream, format="JPEG", quality=95)
        frames.append(((tick + 1) / 20, stream.getvalue()))
    info = dict(width=size[0], height=size[1], controls=controls, description=goal,
                grid_frames=4, fps=20)
    packet = Observation(frame=4, elapsed_s=.2, image=frames[-1][1], frames=frames, info=info)
    answer = Agent().step(packet, tools(*size))
    validate(answer.tool, answer.params, *size)
    return answer


class MotionClauses(unittest.TestCase):
    def test_target_overlapping_same_hue_scenery(self):
        hit = action(GOAL, CONTROLS, backdrop=True)
        self.assertEqual(hit.tool, "click")
        self.assertLessEqual(abs(hit.params["y"] - 100), 2)
        self.assertLessEqual(abs(hit.params["x"] - 102), 3)
        self.assertEqual(action(GOAL, CONTROLS, backdrop=True, crossing=True).tool, "skip")

    def test_order_and_scoring(self):
        for controls, goal in ((CONTROLS, GOAL), (GOAL, CONTROLS)):
            with self.subTest(controls=controls):
                self.assertEqual(target_colors(controls, goal, COLOR_NAME), ("cyan", "red"))
                answer = action(goal, controls)
                self.assertEqual(answer.tool, "click")
                self.assertAlmostEqual(answer.params["x"], 102, delta=2)
                self.assertAlmostEqual(answer.params["y"], 100, delta=2)

    def test_marking_and_penalty_each_keep_hazard(self):
        plain = "Hit moving cyan orbs. The clock begins on the first shot."
        for rule in ("Avoid red traps marked by a cross.", "Hitting a red dot costs you 2.5 seconds.",
                     "Clicking a red circle marked with an X freezes your aim for one second."):
            with self.subTest(rule=rule):
                goal = plain + " " + rule
                self.assertEqual(action(goal, "Click to fire.").tool, "click")
                self.assertEqual(action(goal, "Click to fire.", crossing=True).tool, "skip")

    def test_reordered_hints_and_multiple_hazards(self):
        controls = "Aim just ahead of the ball. Left-click a ball. Each hit fills a lamp and moves it."
        goal = "Avoid green and pink mines marked with X. Pop five bouncing blue balls within ten seconds."
        self.assertEqual(target_colors(controls, goal, COLOR_NAME), ("blue", ("green", "pink")))

    def test_extra_conditions_cannot_disappear(self):
        for extra in ("Ignore cyan orbs.", "A cyan disc costs you 5 seconds.", "Hit green stars.",
                      "Aim ahead of the balloon.", "Shoot only when the dot lights up.",
                      "Aim ahead unless the orb is green.", "Avoid red mines marked with X except on top.",
                      "Each hit moves the orb and disables shooting.", "The first click begins play after a beep.",
                      "Right-click the circle.", "Press Space to start."):
            with self.subTest(extra=extra):
                self.assertEqual(action(GOAL, CONTROLS + " " + extra).tool, "skip")

    def test_descriptive_click_is_not_a_binding(self):
        for text in ("A click lights a dot.", "Avoid red mines.", "Aim ahead.", "First click starts play.",
                     "Clicking a red target costs a life.", "Do not click blue circles."):
            self.assertEqual(target_colors(text, "Hit moving green stars.", COLOR_NAME), (None, None))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("modules", type=Path)
    parser.add_argument("kit", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent, COLOR_NAME
    from gga.protocol import Observation, tools, validate
    from targeting import target_colors
    unittest.main(argv=sys.argv[:1], verbosity=2)
