"""Replay a confirmed launch to check the direction, release and consequences of delivery."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys
import unittest


class DeliveryContext(unittest.TestCase):
    def assert_drop(self, goal, controls):
        frame, (tool, params) = replay(goal, controls)
        self.assertEqual((frame, tool), (12, "drag"))
        for keys in (("x", "y"), ("x2", "y2")):
            self.assertLessEqual(dist([params[k] for k in keys], [endpoints[k] for k in keys]), 2)

    def test_recorded_instructions_except_launch(self):
        self.assert_drop(description, command)

    def test_independent_clauses(self):
        for effect, purpose in product((False, True), repeat=2):
            with self.subTest(effect=effect, purpose=purpose):
                goal = description if effect else direction
                controls = command if purpose else command.replace(" to complete the drop", "")
                self.assert_drop(goal, controls)

    def test_consequences_in_either_field_or_order(self):
        for effect in ("After every successful placement, both objects reappear elsewhere.",
                       "Another pair spawns in a different spot after each transfer.",
                       "The next pair appears after a clean drop. Each delivery earns one point."):
            for goal, controls in ((direction + " " + effect, command),
                                   ("Press Space to start. " + effect + " " + move, command),
                                   (direction, command + " " + effect)):
                with self.subTest(goal=goal, controls=controls):
                    self.assert_drop(goal, controls)

    def test_purpose_bound_to_release(self):
        for ending in ("Let go there to finish the delivery.",
                       "Release the left button there to score one point.",
                       "Release with its center inside the square to complete the placement."):
            with self.subTest(ending=ending):
                self.assert_drop(description, pickup + ". " + ending)

    def test_different_names_and_palettes(self):
        for first, second in (("green", "orange"), ("purple", "yellow")):
            control = (f"grab the {first} pebble with the primary button and carry it into the tray, "
                       "then release to finish the transfer")
            goal = (f"the {second} tray receives the pebble. "
                    "both pieces respawn after every successful placement")
            pair = directed.requested_pair(*agent.pointer_phrases(control, goal), agent.COLOR_NAME)
            self.assertEqual(pair, (first, second))

    def test_unresolved_or_reversed_roles(self):
        for old, change in (("red ball", "red gem"), ("blue square", "green square"),
                            ("red ball", "red or yellow ball"), ("blue square", "blue square or tray"),
                            ("red ball to the blue square", "blue square to the red ball")):
            with self.subTest(change=change):
                self.assertEqual(replay(description.replace(old, change), command)[1], WAIT)

    def test_incompatible_release(self):
        for ending in ("Release there only when the bell rings.", "Release to cancel the delivery.",
                       "Release the right button there to finish the drop.",
                       "Release the button there to lose a point.", "Release outside the square.",
                       "Release to complete the transfer after the signal."):
            with self.subTest(ending=ending):
                self.assertEqual(replay(description, pickup + ". " + ending)[1], WAIT)

    def test_every_repeated_consequence_must_agree(self):
        for effect in ("A new pair appears after the buzzer.", "After every delivery, do not drag again.",
                       "A new pair appears after each drop only if the gate opens.",
                       "Each successful transfer deducts points.", "The square inside the ball scores.",
                       "A new pair appears after each delivery and you must wait."):
            for goal, controls in ((description + " " + effect, command), (description, command + " " + effect)):
                with self.subTest(goal=goal, controls=controls):
                    self.assertEqual(replay(goal, controls)[1], WAIT)

    def test_launch_and_observation_evidence(self):
        for fault in ("held", "rejected", "stale", "unchanged"):
            def edit(first, mid, live):
                if fault == "held":
                    live.held["keys"] = ["Space"]
                elif fault == "rejected":
                    mid.last_action["ok"] = False
                elif fault == "stale":
                    mid.last_action["run_frame"] -= 4
                else:
                    live.image = first.image
                    live.frames = [(t, first.image) for t, _ in live.frames]
            with self.subTest(fault=fault):
                self.assertEqual(replay(description, command, edit), (12, WAIT))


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
    from gga.protocol import Observation, tools, validate

    root = Path(__file__).resolve().parents[1]
    camera = run_path(str(root / "ground/test_board.py"), init_globals=dict(
        args=args, Observation=Observation, tools=tools, validate=validate))
    WAIT = camera["WAIT"]
    packets = [camera["packet"]("drag", n, "trial") for n in (4, 8, 12)]
    folder = args.lab / "pairs"
    recorded = [json.loads(line) for line in (folder / "drag-trial/turns.jsonl").read_bytes().splitlines()[:3]]
    assert [sha256(p.image).hexdigest() for p in packets] == [r["image_sha256"] for r in recorded]
    assert [(r["tool"], r["params"]) for r in recorded] == [("press_key", {"key": "Space"}), WAIT, WAIT]
    assert packets[1].last_action["ok"] and not packets[2].held["keys"]
    proof = json.loads((folder / "drag-proof/turns.jsonl").read_bytes().splitlines()[3])
    assert (proof["frame"], proof["tool"]) == (16, "drag")
    endpoints = proof["params"]
    replay = run_path(str(root / "contrast/test_roles.py"), init_globals=dict(
        agent=agent, step=camera["step"], packets=packets, recorded=recorded))["replay"]

    data = (root / "contrast/independent/games/drag.json").read_bytes()
    assert sha256(data).hexdigest() == "061bcdd3545bee15139e1513733ecd24ab6da65133ada4bea5252d864b09a0ea"
    original = json.loads(data)
    command = original["controls"]
    pickup = command.split(". ", 1)[0]
    _, move, consequence = original["description"].split(". ")
    move += "."
    direction = "Press Space to start. " + move
    description = direction + " " + consequence

    result = unittest.main(argv=["delivery"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 9 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
