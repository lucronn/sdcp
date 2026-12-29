"""Check an explicit press and release followed by a confirmed delivery."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


def instructions(start, gesture=None):
    packets = opening("proof", 3)
    for packet in packets:
        action = gesture or packet.info["controls"].split(". ", 1)[1]
        packet.info["controls"] = start + ". " + action
    return packets


class ReleasedLaunchTests(unittest.TestCase):
    def assert_started(self, packets):
        first, held, active = replies(packets)
        self.assertEqual((first.tool, first.params), ("press_key", {"key": "Space"}))
        self.assertEqual(held.tool, "skip")
        self.assertEqual(active.tool, "drag")
        self.assertEqual(active.params, dict(x=157, y=240, x2=461, y2=184))

    def test_no_repeated_press_on_idle_trial(self):
        packets = opening("trial", 6)
        self.assertTrue(all(packet.image == packets[0].image for packet in packets))
        moves = replies(packets)
        self.assertEqual([move.tool for move in moves], ["press_key"] + ["skip"] * 5)
        self.assertEqual(moves[0].params, {"key": "Space"})

    def test_camera_sequence_and_relocation(self):
        packets = opening("proof", 14)
        self.assertEqual(packets[1].held["keys"], ["Space"])
        self.assertTrue(packets[1].last_action["ok"])
        self.assertFalse(packets[2].held["keys"])
        self.assert_started(packets[:3])
        events = [(packet.frame, move.tool, move.params)
                  for packet, move in zip(packets, replies(packets)) if move.tool != "skip"]
        self.assertEqual(events, [
            (4, "press_key", {"key": "Space"}),
            (12, "drag", dict(x=157, y=240, x2=461, y2=184)),
            (40, "drag", dict(x=516, y=293, x2=243, y2=163)),
        ])

    def test_complete_release_phrases(self):
        for start in (
            "To begin, press the Space key and release it",
            "Press the space bar, then release the key to begin",
            "Press, then release Space to launch",
            "To start, press and release Space",
            "Press and release the Space key once to open the round",
        ):
            with self.subTest(start=start):
                self.assert_started(instructions(start))
        self.assertEqual(agent.launch_phrase("press and release return to play"),
                         (("press_key", "Enter"), True))

    def test_launch_in_description(self):
        packets = opening("proof", 3)
        for packet in packets:
            start, gesture = packet.info["controls"].split(". ", 1)
            packet.info["controls"] = gesture
            packet.info["description"] = start + ". " + packet.info["description"]
        self.assert_started(packets)

    def test_other_gesture_phrases(self):
        for gesture in (
            "Hold the primary mouse button on the red ball. Move it to the blue square and release it there.",
            "Grab the red ball with the left button, drag it into the blue square and release.",
            "Left-click and hold the red ball, drag it to the blue square then release it.",
        ):
            with self.subTest(gesture=gesture):
                self.assert_started(instructions("Press and release Space to begin", gesture))

    def test_ambiguous_or_restricted_launch(self):
        for start in (
            "Wait for a signal. Press and release Space to start",
            "Press and release Space to begin if the light is green",
            "Press and release Space to start. Press Enter to begin",
            "Press and release Space or Enter to start",
            "Press and release Enter to start",
            "Do not press and release Space to start",
            "Press and hold Space to start",
            "Press Space and release Enter to start",
            "Press Space, then release it to start after the bell",
            "Press Space and release the button to start",
        ):
            with self.subTest(start=start):
                self.assertTrue(all(move.tool == "skip" for move in replies(instructions(start))))

    def test_incomplete_or_conflicting_direction(self):
        for goal in (
            "Move the blue square onto the red ball.",
            "Deliver the red ball to the blue square only if the gate opens.",
            "Drag the red ball to the green square.",
            "Deliver the red gem to the blue square.",
        ):
            with self.subTest(goal=goal):
                packets = opening("proof", 3)
                for packet in packets:
                    packet.info["description"] = goal
                self.assertFalse(any(move.tool == "drag" for move in replies(packets)))
        incomplete = instructions("Press and release Space to start",
                                  "Hold the left button on the red ball, drag it to the square and let go.")
        self.assertFalse(any(move.tool == "drag" for move in replies(incomplete)))

    def test_stale_or_pending_input(self):
        for fault in ("held", "busy", "rejected", "old receipt", "old pictures", "moving"):
            with self.subTest(fault=fault):
                first, held, active = opening("proof", 3)
                if fault == "held":
                    active.held["keys"] = ["Space"]
                elif fault == "busy":
                    active.program_left_s = .15
                elif fault == "rejected":
                    held.last_action["ok"] = False
                elif fault == "old receipt":
                    held.last_action["frame"] -= 4
                elif fault == "old pictures":
                    active.frames = first.frames
                else:
                    shifted = opening("proof", 11)[-1]
                    self.assertNotEqual(endpoints(active.image), endpoints(shifted.image))
                    active.frames[0] = (active.frames[0][0], shifted.image)
                self.assertEqual(replies([first, held, active])[-1].tool, "skip")

    def test_start_caption_must_appear_and_clear(self):
        first, held, active = opening("proof", 3)
        self.assertTrue(agent.key_prompt(first.image, "Space"))
        self.assertFalse(agent.key_prompt(active.image, "Space"))
        self.assertEqual(endpoints(first.image), endpoints(active.image))
        active.image = first.image
        active.frames = [(t, first.image) for t, _ in active.frames]
        self.assertEqual(replies([first, held, active])[-1].tool, "skip")
        first, _, active = opening("proof", 3)
        first.image = active.image
        first.frames = [(t, active.image) for t, _ in first.frames]
        self.assertEqual(replies([first])[0].tool, "skip")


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

    reader = Path(__file__).resolve().parents[1] / "visible/test_drop.py"
    replay = run_path(str(reader), init_globals=dict(
        args=args, Observation=Observation, tools=tools, agent=agent, directed=directed))
    opening, replies, endpoints = replay["opening"], replay["replies"], replay["endpoints"]
    result = unittest.main(argv=["drag"], verbosity=2, exit=False).result
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    passed = result.wasSuccessful() and result.testsRun == 9 and not result.skipped
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
