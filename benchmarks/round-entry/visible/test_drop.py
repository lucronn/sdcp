"""Replay a guarded delivery from the idle trial and accepted control packets."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image


def opening(role, count):
    folder = args.lab / "pairs" / ("drag-" + role)

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    pictures = json.loads((folder / "pictures.json").read_text())
    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    observations = []
    for index in range(count):
        pic, request = pictures[index], json.loads(requests[index])
        assert pic["frame"] == request["frame"] == 4 * (index + 1) and not request["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert frames[-1][1] == jpeg(pic["image"])
        observations.append(Observation(frame=pic["frame"], elapsed_s=pic["seconds"],
                                        image=frames[-1][1], frames=frames,
                                        held=pic["held"], **request["fields"]))
    return observations


def replies(observations):
    player = agent.Agent()
    return [player.step(obs, tools(obs.info["width"], obs.info["height"])) for obs in observations]


def endpoints(image):
    return directed.locate(image, (640, 400), ("red", "blue"), agent.hue_mask, agent.component_boxes)


class DropTests(unittest.TestCase):
    def test_idle_trial_has_one_documented_opening(self):
        first, pending, unchanged = opening("trial", 3)
        self.assertTrue(agent.key_prompt(first.image, "Space"))
        self.assertFalse(agent.key_prompt(first.image, "Enter"))
        answers = replies([first, pending, unchanged])
        self.assertEqual([a.tool for a in answers], ["press_key", "skip", "skip"])
        self.assertEqual(answers[0].params, {"key": "Space"})

    def test_control_packet_through_first_drop(self):
        first, held, active = opening("proof", 3)
        self.assertEqual(held.held["keys"], ["Space"])
        self.assertTrue(held.last_action["ok"])
        self.assertFalse(active.held["keys"])
        self.assertFalse(agent.key_prompt(active.image, "Space"))
        answers = replies([first, held, active])
        self.assertEqual([a.tool for a in answers], ["press_key", "skip", "drag"])
        self.assertEqual(answers[0].params, {"key": "Space"})
        self.assertEqual(answers[2].params, dict(x=160, y=227, x2=458, y2=184))

    def test_requires_receipt_release_and_transition(self):
        for reason in ("rejected", "held", "pending", "frozen"):
            with self.subTest(reason=reason):
                first, pending, active = opening("proof", 3)
                if reason == "rejected":
                    pending.last_action["ok"] = False
                elif reason == "held":
                    active.held["keys"] = ["Space"]
                elif reason == "pending":
                    active.program_left_s = .05
                else:
                    active.frames = [(t, first.image) for t, _ in active.frames]
                    active.image = first.image
                self.assertEqual(replies([first, pending, active])[-1].tool, "skip")

    def test_waits_for_stable_endpoints(self):
        # After the control drop, the frame-40 packet straddles relocation.
        changing, stable = opening("proof", 11)[-2:]
        self.assertNotEqual(endpoints(changing.frames[0][1]), endpoints(changing.image))
        drag = directed.DirectedDrag()
        for obs in (changing, stable):
            obs.info.update(controls="drag the red ball onto the blue square", description="")
        args = agent.COLOR_NAME, agent.hue_mask, agent.component_boxes
        self.assertEqual(drag.decide(changing, *args), ("skip", {}))
        self.assertEqual(drag.decide(stable, *args), ("drag", dict(x=495, y=262, x2=200, y2=178)))

    def test_reject_duplicate_objects_and_broken_rows(self):
        active = opening("proof", 3)[-1]
        self.assertEqual(endpoints(active.image), ((160, 227), (458, 184)))
        for region in ((127, 193, 193, 260), (412, 138, 504, 230), (42, 83, 69, 102)):
            with self.subTest(region=region), Image.open(BytesIO(active.image)) as image:
                if region[1] < 100:
                    image.paste(image.crop((74, 83, 101, 102)), region)
                else:
                    image.paste(image.crop(region), (260, 158))
                out = BytesIO()
                image.save(out, "JPEG", quality=95)
                self.assertIsNone(endpoints(out.getvalue()))

    def test_release_must_be_geometric(self):
        for phrase in ("the bell rings", "the center of the ball is outside",
                       "the center of the square is inside", "the center of the ball is inside after the signal"):
            with self.subTest(phrase=phrase):
                first, = opening("trial", 1)
                first.info["controls"] = first.info["controls"].split("when")[0] + "when " + phrase + "."
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_no_conflicting_launch_or_delivery(self):
        for old, new in (("Space", "Enter"), ("Space", "Space or Enter"), ("Press", "Never press"),
                         ("Press", "When ready, press"), ("post office", "settings menu"),
                         ("red balls", "green balls"), ("blue square", "blue ring"),
                         ("red balls to the blue square", "blue squares to the red ball")):
            with self.subTest(new=new):
                first, = opening("trial", 1)
                first.info["description"] = first.info["description"].replace(old, new)
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_different_order_and_work_area(self):
        controls = ("hold the primary button on the purple gem and drag it into the yellow ring. "
                    "let go when its centre lies within.")
        goal = "tap enter to open the sorting station. move as many purple gems into the yellow ring as possible."
        play, objective, command = agent.entry_brief(*agent.game_instructions(controls, goal))
        self.assertEqual(command, (("press_key", "Enter"), True))
        gameplay = agent.pointer_gameplay(play, objective, command[0])
        self.assertEqual(directed.requested_pair(gameplay, objective, agent.COLOR_NAME), ("purple", "yellow"))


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

    result = unittest.main(argv=["drop"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
