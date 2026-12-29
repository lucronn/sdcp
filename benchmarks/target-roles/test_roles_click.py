"""Check split click instructions against a moving subject and a crossing hazard."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys
import unittest


CONTROLS = "Left-click the round body of a moving buoy."
GOAL = "Hit the green buoy eight times. Red buoys block your clicks for one second."
BRIEFS = (
    (CONTROLS, GOAL),
    ("Aim with the mouse and left-click the green kite to fire your dart.",
     "Catch six green kites as they drift past. Shooting a red balloon jams your launcher for a second."),
    ("Use the left mouse button to shoot the moving green kite.",
     "Collect six green kites. A hit on a red balloon disables firing for one second."),
)


class ClickRoles(unittest.TestCase):
    def test_positive_and_crossing_hazard(self):
        for controls, goal in BRIEFS:
            for offset in (0, 38):
                with self.subTest(controls=controls, offset=offset):
                    reply = play(packet(controls, goal, offset=offset))
                    self.assertEqual(reply.tool, "click")
                    self.assertEqual(reply.params.get("button", "left"), "left")
                    self.assertAlmostEqual(reply.params["x"], 119 + offset, delta=2)
                    self.assertAlmostEqual(reply.params["y"], 102, delta=2)
                    blocked = packet(controls, goal, offset=offset, crossing=True)
                    self.assertEqual(play(blocked).tool, "skip")

    def test_matching_delay_and_conflict(self):
        for controls, goal in BRIEFS:
            for restriction in ("Do not click until the countdown ends.", "Only hit the blue target."):
                with self.subTest(controls=controls, restriction=restriction):
                    self.assertEqual(play(packet(controls, goal + " " + restriction)).tool, "skip")

    def test_conditions_on_the_gesture(self):
        for condition in ("after the bell", "only when it glows", "unless it flashes", "once per whistle",
                          "to shoot the blue", "to shoot the decoy"):
            with self.subTest(condition=condition):
                self.assertEqual(play(packet(CONTROLS[:-1] + " " + condition + ".", GOAL)).tool, "skip")

    def test_feedback_does_not_hide_a_prohibition(self):
        for prefix in ("Ignore", "Dodge", "You cannot click", "No shooting"):
            goal = GOAL + f" {prefix} the green buoy that moves after each hit."
            with self.subTest(goal=goal):
                self.assertEqual(play(packet(CONTROLS, goal)).tool, "skip")
        goal = GOAL[:-1] + ", so stop shooting."
        self.assertEqual(play(packet(CONTROLS, goal)).tool, "skip")

    def test_wrong_or_negated_gesture(self):
        for action in ("Right-click", "Double-click", "Click and drag", "Click and hold", "Do not click"):
            with self.subTest(action=action):
                self.assertEqual(play(packet(CONTROLS.replace("Left-click", action), GOAL)).tool, "skip")

    def test_penalty_or_competing_subject(self):
        for goal in (
            "Hitting a green buoy costs one point. Red buoys block your clicks for one second.",
            "Hit the green buoy eight times. Green buoys disable firing for one second.",
            GOAL.replace("green buoy", "green kite"),
            GOAL + " Hit the green kite too.",
        ):
            with self.subTest(goal=goal):
                self.assertEqual(play(packet(CONTROLS, goal)).tool, "skip")

    def test_insufficient_or_ambiguous_motion(self):
        for change in (dict(stationary=True), dict(second=110), dict(absent=4)):
            with self.subTest(change=change):
                self.assertEqual(play(packet(CONTROLS, GOAL, **change)).tool, "skip")

    def test_held_or_pending_action(self):
        for key, value in (("held", {"buttons": ["left"]}), ("held", {"keys": ["a"]}),
                           ("program_left_s", .2), ("program", [{"buttons": ["right"]}])):
            with self.subTest(key=key, value=value):
                observation = packet(CONTROLS, GOAL)
                setattr(observation, key, value)
                self.assertEqual(play(observation).tool, "skip")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(path).resolve()) for path in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    root = Path(__file__).resolve().parents[1]
    folder = "kaggle_motion_tracks" if root.name == "experiments" else "motion-tracks"
    fixture = root / folder / "test_tracks_aim.py"
    assert sha256(fixture.read_bytes()).hexdigest() == "6aac4e05bc6797b54e5d2bbcdb0783871fd91c0118db9677cae5607e99cf21d5"
    camera = run_path(str(fixture), init_globals=dict(Agent=Agent, Observation=Observation,
                                                     tools=tools, validate=validate))
    packet, play = camera["packet"], camera["play"]
    unittest.main(argv=sys.argv[:1], verbosity=2)
