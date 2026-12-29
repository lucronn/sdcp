"""Check delivery language on the first active picture after a recorded Space launch."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys
import unittest


def binding(controls, goal):
    brief = agent.entry_brief(*agent.game_instructions(controls.lower(), goal.lower()))
    if brief and brief[2]:
        command, objective, opening = brief
        assert opening[0] == ("press_key", "Space")
        gesture = agent.pointer_gameplay(command, objective, opening[0])
        if gesture:
            return gesture, objective


class DeliveryLanguage(unittest.TestCase):
    def assert_drop(self, controls, goal):
        # The proof already launched the game. Check only the play phase here.
        action = binding(controls, goal)
        self.assertIsNotNone(action)
        obs = deepcopy(active)
        obs.info.update(controls=action[0], description=action[1])
        tool, params = directed.DirectedDrag().decide(obs, agent.COLOR_NAME, agent.hue_mask, agent.component_boxes)
        self.assertEqual(tool, "drag")
        validate(tool, params, obs.info["width"], obs.info["height"])
        for keys in (("x", "y"), ("x2", "y2")):
            self.assertLessEqual(dist([params[k] for k in keys], [expected[k] for k in keys]), 2)

    def test_recorded_instructions(self):
        self.assert_drop(command, description)

    def test_independent_wording(self):
        for center, purpose, effect, tally in product(
                ("its center", "the ball’s centre"), ("", " to drop it"),
                ("", " Both objects relocate to new places after every successful transfer."),
                ("", " Make as many as possible.")):
            with self.subTest(center=center, purpose=purpose, effect=effect, tally=tally):
                release = f"Release with {center} inside the square{purpose}."
                self.assert_drop(pickup + release, direction + effect + tally)

    def test_named_release(self):
        for center in ("the red ball's center", "the centre of the red ball", "its centre"):
            with self.subTest(center=center):
                self.assert_drop(pickup + f"Let go when {center} lies within the blue square to deliver it.",
                                 description)

    def test_different_pairs(self):
        for first, last in (("green", "orange"), ("yellow", "purple")):
            controls = (f"Press Space to begin. Grab the {first} marble with the primary mouse button, "
                        "carry it into the tray and release with the marble’s centre inside the tray to drop it.")
            goal = (f"The {last} tray receives the marble. Complete as many as possible. "
                    "The two pieces move to random spots after every placement.")
            action = binding(controls, goal)
            self.assertIsNotNone(action)
            self.assertEqual(directed.requested_pair(*action, agent.COLOR_NAME), (first, last))

    def test_release_must_agree_with_both_endpoints(self):
        for original, conflict in (("ball's", "square's"), ("ball's", "green ball’s"),
                                   ("ball's", "red ring’s"), ("ball's", "other ball's"),
                                   ("inside the square", "inside the red square"),
                                   ("inside the square", "inside the blue tray")):
            with self.subTest(conflict=conflict):
                self.assertIsNone(binding(command.replace(original, conflict), description))

    def test_purpose_cannot_hide_another_instruction(self):
        for ending in ("to deliver the square", "to drop it after the signal", "to lose a point",
                       "to deliver it only when ready", "to drop it and press Enter"):
            with self.subTest(ending=ending):
                self.assertIsNone(binding(command.replace("to deliver it", ending), description))

    def test_consequences_and_restrictions(self):
        for detail in ("Both move to fresh positions after the buzzer.",
                       "Both move to fresh positions after each delivery if the gate is open.",
                       "Move to fresh positions after each delivery.",
                       "Both move to the green square after each delivery.",
                       "Complete as many penalties as possible.",
                       "Complete as many as you can unless the clock stops.",
                       "Deliver the square to the ball for a point."):
            with self.subTest(detail=detail):
                self.assertIsNone(binding(command, description + " " + detail))
                self.assertIsNone(binding(command + " " + detail, description))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation, validate

    folder = args.lab / "pairs/drag-proof"
    for name, pin in (
        ("turns.jsonl", "a33f08627f3c8249ac68fa975edf6746c8e8e4b4bca66ce8f78cb0b8fca42cd1"),
        ("camera-requests.jsonl", "5a0c09fad1dc4139b69f7d4d8b3012ee4ab4c8f849e12249bf46204b4321140e"),
        ("pictures.json", "b268e226eaeca43edbd2a7ab0e3fc8682068240dcf0420cfddb28798e4c01706"),
    ):
        assert sha256((folder / name).read_bytes()).hexdigest() == pin
    root = Path(__file__).resolve().parents[1]
    camera = run_path(str(root / "ground/test_board.py"), init_globals=dict(args=args, Observation=Observation))
    active = camera["packet"]("drag", 12)
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()[:4]]
    assert [row["tool"] for row in turns] == ["press_key", "skip", "skip", "drag"]
    assert turns[0]["params"]["key"] == "Space" and turns[1]["previous"]["ok"]
    assert turns[2]["image_sha256"] == sha256(active.image).hexdigest() == turns[3]["image_sha256"]
    expected = turns[3]["params"]
    command, description = active.info["controls"], active.info["description"]
    pickup = command.split("Release ", 1)[0]
    direction = description.split(". ", 1)[0] + "."
    result = unittest.main(argv=["drag"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 7 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
