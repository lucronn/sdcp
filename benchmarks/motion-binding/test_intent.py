"""Bind score feedback, moving targets and adjacent danger clauses through the SDK."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = (320, 200)
CONTROL = "Click the orbiting mint beacon to fill a slot. Avoid red mines marked with a white X. Each costs one slot."
GOAL = "Fill all six slots within 20 seconds. Each hit sends the mint beacon to another lane."


def packet(controls=CONTROL, description=GOAL, *, color="#43eab8", crossing=False, stationary=False, double=False):
    frames = []
    for frame in range(1, 5):
        image = Image.new("RGB", SIZE, "#242c44")
        draw = ImageDraw.Draw(image)
        # A static score indicator is larger than the moving target.
        draw.ellipse((209, 6, 257, 54), fill=color)
        x = 88 if stationary else 72 + frame * 4
        draw.ellipse((x - 12, 88, x + 12, 112), fill=color)
        if double:
            other = 230 - frame * 3
            draw.ellipse((other - 12, 152, other + 12, 176), fill=color)
        hx, hy = (104, 20 + 14 * frame) if crossing else (184, 136)
        draw.ellipse((hx - 13, hy - 13, hx + 13, hy + 13), fill="#ed282f")
        for direction in (-1, 1):
            draw.line((hx - 6, hy - 6 * direction, hx + 6, hy + 6 * direction), fill="white", width=2)
        stream = BytesIO()
        image.save(stream, format="JPEG", quality=95, subsampling=0)
        frames.append((frame / 20, stream.getvalue()))
    info = dict(controls=controls, description=description, fps=20, grid_frames=4,
                width=SIZE[0], height=SIZE[1])
    return Observation(frame=4, elapsed_s=.2, image=frames[-1][1], frames=frames, info=info)


def play(observation):
    action = Agent().step(observation, tools(*SIZE))
    validate(action.tool, action.params, *SIZE)
    return action


class MotionIntent(unittest.TestCase):
    def test_unfamiliar_name_needs_a_single_track_and_agreement(self):
        for name, many in (("moth", "moths"), ("butterfly", "butterflies"), ("comet", "comets")):
            controls = f"Click the moving mint {name}. Avoid red mines."
            goal = f"Catch eight mint {many}."
            for first, second in ((controls, goal), (goal, controls)):
                hit = play(packet(first, second))
                self.assertEqual(hit.tool, "click")
                self.assertAlmostEqual(hit.params["x"], 104, delta=2)
                for mode in ("stationary", "crossing", "double"):
                    self.assertEqual(play(packet(first, second, **{mode: True})).tool, "skip")
                missing = packet(first, second)
                missing.frames = missing.frames[1:]
                self.assertEqual(play(missing).tool, "skip")

    def test_local_name_never_swallows_a_condition(self):
        controls = "Click the moving mint comet. Avoid red mines."
        for goal in ("Catch six mint moths.", "Catch eight blue comets.", "Catch six mint comets if safe.",
                     "Catch six mint comets. Avoid mint targets.", "Catch six mint comets. Press Enter to start."):
            self.assertEqual(play(packet(controls, goal)).tool, "skip")
        self.assertEqual(play(packet("Click the moving mint mine.", "Hit four mint mines.")).tool, "skip")

    def test_motion_selects_the_smaller_object(self):
        for controls, goal in ((CONTROL, GOAL), (GOAL, CONTROL)):
            with self.subTest(controls=controls):
                action = play(packet(controls, goal))
                self.assertEqual(action.tool, "click")
                self.assertAlmostEqual(action.params["x"], 104, delta=2)
                self.assertAlmostEqual(action.params["y"], 100, delta=2)
                self.assertEqual(play(packet(controls, goal, crossing=True)).tool, "skip")

    def test_position_description_binds_its_subject(self):
        command = "Left click the drifting green balloon near its centre. Avoid red mines."
        goal = "Pop six green balloons. Every hit shifts the balloon to a different altitude."
        action = play(packet(command, goal, color="#22e165"))
        self.assertEqual(action.tool, "click")
        for other in ("a drone", "the green drone", "the blue balloon"):
            with self.subTest(other=other):
                text = goal.replace("the balloon", other)
                self.assertEqual(target_colors(command, text, COLOR_NAME), (None, None))

    def test_switching_paths_preserves_exclusions(self):
        command = "Click the center of the moving violet sphere. Avoid red and blue traps. They cost one light."
        goal = ("Light all seven lights in 15 seconds. Each hit adds a light and shifts the sphere "
                "to the next path, which turns in the opposite direction.")
        self.assertEqual(target_colors(command, goal, COLOR_NAME), ("violet", ("red", "blue")))
        self.assertEqual(play(packet(command, goal, color="#a133ef")).tool, "click")
        self.assertEqual(play(packet(command, goal, color="#a133ef", crossing=True)).tool, "skip")

    def test_dangling_loss_clause_is_ambiguous(self):
        for command in ("Click the mint beacon. Each costs one lamp.",
                        "Avoid red traps. Click the mint beacon. It costs a point.",
                        "Each costs a light. Click the mint beacon. Avoid red traps."):
            with self.subTest(command=command):
                self.assertEqual(target_colors(command, GOAL, COLOR_NAME), (None, None))

    def test_feedback_cannot_override_controls(self):
        for extra in ("unless it blinks", "if the wall is green", "and disables clicks",
                      "while avoiding red objects except circles", "only after a signal"):
            with self.subTest(extra=extra):
                self.assertEqual(play(packet(CONTROL, GOAL[:-1] + " " + extra)).tool, "skip")
        for extra in ("Never hit mint targets.", "Click a blue sphere.", "Press Enter to start.",
                      "A mint beacon costs a lamp.", "Right click to fire."):
            with self.subTest(extra=extra):
                first = GOAL + " First click starts the round."
                self.assertEqual(play(packet(CONTROL + " " + extra, first)).tool, "skip")
        self.assertEqual(target_colors("Avoid red mines. Each costs one light.", GOAL, COLOR_NAME), (None, None))

    def test_hold_and_incomplete_evidence(self):
        self.assertEqual(play(packet(stationary=True)).tool, "skip")
        for field, value in (("held", {"buttons": ["left"]}), ("program_left_s", .2),
                             ("program", [{"keys": ["a"]}]), ("frames", []), ("frame", 8)):
            with self.subTest(field=field):
                obs = packet()
                setattr(obs, field, value)
                self.assertEqual(play(obs).tool, "skip")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(path).resolve()) for path in sys.argv[1:3]]
    from agent import Agent, COLOR_NAME
    from gga.protocol import Observation, tools, validate
    from targeting import target_colors
    unittest.main(argv=sys.argv[:1], verbosity=2)
