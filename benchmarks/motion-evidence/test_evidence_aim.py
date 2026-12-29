"""Check scoring, aiming and hazard language on four fresh organizer pictures."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = 320, 210
GESTURE = "Left-click the drifting mint lantern to score a hit. Avoid the red X mines."
GOAL = "Light all seven lights by hitting the moving mint lantern. Red traps marked X briefly jam your aim."
MARK = "Left-click the mint bullseye. A red X jams your clicks for two seconds."
TRACK = "Track the drifting mint drone among the red X mines. Every direct hit fills a slot."


def packet(controls, goal, *, stationary=False, second=False, crossing=False, color="#43eab8"):
    frames = []
    for tick in range(1, 5):
        image = Image.new("RGB", SIZE, "#24263b")
        draw = ImageDraw.Draw(image)
        # The stationary score indicator is bigger than the moving target.
        draw.ellipse((210, 7, 250, 47), fill=color)
        x = 96 if stationary else 76 + 5 * tick
        draw.ellipse((x - 10, 90, x + 10, 110), fill=color)
        if second:
            draw.ellipse((182 - tick * 3, 155, 202 - tick * 3, 175), fill=color)
        hx, hy = (116, 10 + tick * 15) if crossing else (225, 125)
        draw.ellipse((hx - 11, hy - 11, hx + 11, hy + 11), fill="#ed2534")
        for sign in (-1, 1):
            draw.line((hx - 5, hy - sign * 5, hx + 5, hy + sign * 5), fill="white", width=2)
        stream = BytesIO()
        image.save(stream, format="JPEG", quality=95, subsampling=0)
        frames.append((tick / 20, stream.getvalue()))
    info = dict(controls=controls, description=goal, width=SIZE[0], height=SIZE[1], fps=20, grid_frames=4)
    return Observation(frame=4, elapsed_s=.2, image=frames[-1][1], frames=frames, info=info)


def play(obs):
    answer = Agent().step(obs, tools(*SIZE))
    validate(answer.tool, answer.params, *SIZE)
    return answer


class ShotEvidence(unittest.TestCase):
    def check_shot(self, controls, goal, **options):
        answer = play(packet(controls, goal, **options))
        self.assertEqual(answer.tool, "click")
        self.assertEqual(answer.params.get("button", "left"), "left")
        self.assertAlmostEqual(answer.params["x"], 116, delta=2)
        self.assertAlmostEqual(answer.params["y"], 100, delta=2)
        self.assertEqual(play(packet(controls, goal, crossing=True, **options)).tool, "skip")

    def test_score_before_and_after_action_in_either_field(self):
        for name in ("kite", "lantern", "moth"):
            command = GESTURE.replace("lantern", name)
            goal = GOAL.replace("lantern", name)
            with self.subTest(name=name):
                self.check_shot(command, goal)
                self.check_shot(goal, command)

    def test_control_narration_and_multiple_ways_to_score(self):
        for controls in ("Move the mouse to aim, then left-click to fire.",
                         "A left click fires a shot.", "Use your mouse to aim. Click to shoot."):
            for goal in ("Earn one point by popping the bouncing cyan balloon.",
                         "To fill all five slots, pop the cyan balloon.",
                         "Hitting the cyan balloon lights one lamp.",
                         "Pop the drifting cyan balloon to light all five lamps."):
                with self.subTest(controls=controls, goal=goal):
                    self.check_shot(controls, goal + " A red X-marked circle jams your clicks.", color="#18ddea")

    def test_sight_mark_and_named_subject(self):
        for tracking in ("Track", "Follow", "Aim at"):
            for name in ("drone", "balloon", "spark"):
                with self.subTest(tracking=tracking, name=name):
                    goal = TRACK.replace("Track", tracking).replace("drone", name)
                    self.check_shot(MARK, goal)
                    self.check_shot(goal, MARK)

    def test_context_and_penalty_each_exclude_their_objects(self):
        for goal in ("Track the mint drone amid red traps.",
                     "Follow the mint drone between red X mines and blue bombs.",
                     "Track the moving mint drone. Clicking a red X jams your clicks briefly.",
                     "Track the mint drone. Avoid red mines and blue X-marked discs."):
            with self.subTest(goal=goal):
                self.check_shot("Click the mint bullseye.", goal)
        self.assertEqual(target_colors(MARK, "Follow the mint drone among red and blue X mines.", COLOR_NAME),
                         ("mint", ("red", "blue")))

    def test_two_action_objects_are_a_conflict(self):
        for goal in ("Hit the moving mint drone.", "Click the moving mint balloon.",
                     "Follow the mint balloon. Track the mint drone.",
                     "Follow the mint balloon. Hit the moving mint drone.",
                     "Track the moving blue drone.", "Track the mint drone among mint traps.",
                     "Track the mint drone among red and blue circles."):
            with self.subTest(goal=goal):
                self.assertEqual(play(packet(MARK, goal)).tool, "skip")
        for extra in ("Avoid mint mines.", "A mint drone jams your clicks.",
                      "Click the red mine.", "The blue drone drifts."):
            self.assertEqual(play(packet(MARK, TRACK + " " + extra)).tool, "skip")

    def test_descriptions_and_outcomes_cannot_bind_a_click(self):
        for controls in ("Aim with the mouse.", "Never click a red mine.", "Each direct hit fills one lamp.",
                         "Move the mouse to aim.", "A click earns a point.", "Clicking a red X jams your aim.",
                         "Right-click to fire.", "Hold the left button to fire."):
            self.assertEqual(play(packet(controls, TRACK)).tool, "skip")

    def test_qualified_goals_and_controls(self):
        for extra in (" only if safe", " unless it flashes", " while lit", " after the beep",
                      " except near the edge", " and press Space", " or click the blue dot"):
            for command, goal in ((GESTURE, GOAL), (MARK, TRACK)):
                with self.subTest(extra=extra, command=command):
                    self.assertEqual(play(packet(command.replace(".", extra + ".", 1), goal)).tool, "skip")
                    self.assertEqual(play(packet(command, goal.replace(".", extra + ".", 1))).tool, "skip")

    def test_visible_confirmation_required(self):
        for command, goal in ((GESTURE, GOAL), (MARK, TRACK),
                              ("Left click fires.", "Earn a point by hitting the mint targets.")):
            for option in (dict(stationary=True), dict(second=True), dict(color="#386def")):
                self.assertEqual(play(packet(command, goal, **option)).tool, "skip")
            missing = packet(command, goal)
            missing.frames.pop(1)
            self.assertEqual(play(missing).tool, "skip")
            for key, value in (("held", {"buttons": ["left"]}), ("program_left_s", .1),
                               ("program", [{"keys": ["a"]}]), ("frame", 8)):
                obs = packet(command, goal)
                setattr(obs, key, value)
                self.assertEqual(play(obs).tool, "skip")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(path).resolve()) for path in sys.argv[1:3]]
    from agent import Agent, COLOR_NAME
    from gga.protocol import Observation, tools, validate
    from targeting import target_colors
    unittest.main(argv=sys.argv[:1], verbosity=2)
