"""Check primary firing instructions and conditional shots with the same four pictures."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys
import unittest


ACTIONS = (
    "Aim with the mouse and left-click to fire your dart",
    "Left click to fire the cannon",
    "Left-click to fire your laser at the cursor",
    "Left click the yellow orb to shoot it",
)
GOAL = "Shoot the moving yellow orbs. Avoid red mines."


class FiringConditions(unittest.TestCase):
    def test_primary_shot(self):
        for command in ACTIONS:
            with self.subTest(command=command):
                reply = play(packet(command + ".", GOAL, hue=42))
                self.assertEqual(reply.tool, "click")
                self.assertEqual(reply.params.get("button", "left"), "left")
                self.assertAlmostEqual(reply.params["x"], 119, delta=2)
                self.assertAlmostEqual(reply.params["y"], 102, delta=2)

    def test_conditional_shots(self):
        for command in ACTIONS:
            for condition in ("once for each whistle", "once per bell", "three times per chime",
                              "after the buzzer", "when the gate opens"):
                with self.subTest(command=command, condition=condition):
                    self.assertEqual(play(packet(f"{command} {condition}.", GOAL, hue=42)).tool, "skip")

    def test_conflicts_and_crossings(self):
        for command in ACTIONS:
            with self.subTest(command=command):
                wrong = command.replace("Left", "Right").replace("left", "right")
                self.assertEqual(play(packet(wrong + ".", GOAL, hue=42)).tool, "skip")
                contrast = GOAL + " Only shoot blue orbs."
                self.assertEqual(play(packet(command + ".", contrast, hue=42)).tool, "skip")
                self.assertEqual(play(packet(command + ".", GOAL, hue=42, crossing=True)).tool, "skip")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(path).resolve()) for path in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    fixture = Path(sys.argv[3]) / "motion-tracks/test_tracks_aim.py"
    assert sha256(fixture.read_bytes()).hexdigest() == "6aac4e05bc6797b54e5d2bbcdb0783871fd91c0118db9677cae5607e99cf21d5"
    camera = run_path(str(fixture), init_globals=dict(Agent=Agent, Observation=Observation,
                                                     tools=tools, validate=validate))
    packet, play = camera["packet"], camera["play"]
    unittest.main(argv=sys.argv[:1], verbosity=2)
