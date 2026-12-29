"""Replay delivery instructions with the same recorded camera packets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


class DirectionTests(unittest.TestCase):
    def test_active_gesture_after_release(self):
        packets = opening("trial", 8)
        moves = replies(packets)
        self.assertEqual([a.tool for a in moves], ["press_key", "skip", "drag"] + ["skip"] * 5)
        self.assertEqual(moves[0].params, {"key": "Space"})
        self.assertTrue(packets[1].last_action["ok"])
        self.assertEqual(packets[1].held["keys"], ["Space"])
        self.assertFalse(packets[2].held["keys"])
        self.assertEqual(moves[2].params, dict(x=149, y=259, x2=454, y2=166))

    def test_camera_relocation(self):
        packets = opening("proof", 14)
        moves = replies(packets)
        drags = [(obs.frame, move.params) for obs, move in zip(packets, moves) if move.tool == "drag"]
        self.assertEqual(drags, [
            (12, dict(x=149, y=259, x2=454, y2=166)),
            (44, dict(x=526, y=294, x2=184, y2=177)),
        ])

    def test_order_of_mentions(self):
        for goal in (
            "Each successful delivery is worth one point. The blue square receives the red ball.",
            "The blue square is the destination for the red ball. Both pieces move after each drop.",
            "Complete as many deliveries as possible. The red ball must land on the blue square.",
            "Carry the ball to the square. Every drop earns a point.",
            "Send the red ball into the blue square. The square receives the ball.",
        ):
            with self.subTest(goal=goal):
                packets = opening("trial", 3)
                for packet in packets:
                    packet.info["description"] = goal
                move = replies(packets)[2]
                self.assertEqual(move.tool, "drag")
                self.assertEqual(move.params, dict(x=149, y=259, x2=454, y2=166))

    def test_other_palette_and_object_order(self):
        for control in (
            "use the left button to drag and drop the gem",
            "with the primary mouse button, drag the purple gem onto the orange pad and release",
            "hold the primary button on the purple gem, drag it to the pad and release it",
        ):
            with self.subTest(control=control):
                wording = agent.pointer_phrases(control, "the orange pad receives the purple gem")
                self.assertEqual(directed.requested_pair(*wording, agent.COLOR_NAME), ("purple", "orange"))

    def test_goal_inside_the_controls(self):
        packets = opening("trial", 3)
        for packet in packets:
            packet.info.update(
                controls="Press Space to start. Use the left mouse button to drag and drop. "
                         "Drag the red ball onto the blue square.",
                description="",
            )
        moves = replies(packets)
        self.assertEqual([move.tool for move in moves], ["press_key", "skip", "drag"])
        self.assertEqual(moves[2].params, dict(x=149, y=259, x2=454, y2=166))

    def test_conflicting_roles(self):
        for goal in (
            "Move the blue square to the red ball.",
            "The red ball receives the blue square.",
            "Move the red gem onto the blue square.",
            "Move the red ball to the blue ring.",
            "Send the red ball to the green square.",
            "The blue square receives the red ball. Carry the blue square to the red ball.",
            "The blue square is the destination for the blue ball.",
        ):
            with self.subTest(goal=goal):
                packets = opening("trial", 4)
                for packet in packets:
                    packet.info["description"] = goal
                self.assertFalse(any(move.tool == "drag" for move in replies(packets)))

    def test_conditions(self):
        for goal in (
            "Move the red ball to the blue square. Only if the gate is open.",
            "Send the ball to the square when the light changes.",
            "Wait for the signal. The square receives the ball.",
            "Never send the red ball to the blue square.",
            "Carry the ball to the square. Complete as many deliveries as possible unless time runs out.",
        ):
            with self.subTest(goal=goal):
                packets = opening("trial", 4)
                for packet in packets:
                    packet.info["description"] = goal
                self.assertFalse(any(move.tool == "drag" for move in replies(packets)))

    def test_unconfirmed_or_stale(self):
        for reason in ("held", "pending", "declined", "early", "changed"):
            with self.subTest(reason=reason):
                initial, receipt, active = opening("trial", 3)
                if reason == "held":
                    active.held["buttons"] = ["left"]
                elif reason == "pending":
                    active.program_left_s = .15
                elif reason == "declined":
                    receipt.last_action["ok"] = False
                elif reason == "early":
                    active.frames = initial.frames
                else:
                    relocated = opening("proof", 11)[-1]
                    self.assertNotEqual(endpoints(active.image), endpoints(relocated.image))
                    active.frames[0] = (active.frames[0][0], relocated.image)
                self.assertEqual(replies([initial, receipt, active])[-1].tool, "skip")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation, tools

    prior = Path(__file__).resolve().parents[1] / "visible/test_drop.py"
    replay = run_path(str(prior), init_globals=dict(
        args=args, Observation=Observation, tools=tools, agent=agent, directed=directed))
    opening, replies = replay["opening"], replay["replies"]
    endpoints = replay["endpoints"]
    result = unittest.main(argv=["direction"], verbosity=2, exit=False).result
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
