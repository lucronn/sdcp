"""Check coordinated delivery instructions, release, and a separately recorded landing."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image


def add_enter(image):
    """Insert the other printed key from a captured camera into a negative control."""
    folder = args.lab / "pairs" / "field-proof"
    key = json.loads((folder / "pictures.json").read_text())[0]["image"]
    data = (folder / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == key
    box, = agent.key_prompt(data, "Enter", positions=True)
    with Image.open(BytesIO(data)) as source:
        bounds = tuple(round((x + (-.02 if i < 2 else .02)) * source.size[i % 2])
                       for i, x in enumerate(box))
        image.paste(source.crop(bounds), (2 * image.width // 5, 2 * image.height // 5))


def step(player, obs):
    return player.step(obs, tools(obs.info["width"], obs.info["height"]))


class DeliveryTests(unittest.TestCase):
    def test_opening_prefix(self):
        for role in ("trial", "proof"):
            with self.subTest(role=role):
                first, held, active = opening(role, 3)
                self.assertEqual(held.held["keys"], ["Space"])
                self.assertTrue(held.last_action["ok"])
                self.assertFalse(active.held["keys"])
                self.assertTrue(agent.key_prompt(first.image, "Space"))
                self.assertEqual(agent.key_prompt(active.image, "Space", positions=True), frozenset())
                self.assertEqual(endpoints(first.image), endpoints(active.image))
                # The recorded reply at frame 12 is skip. End this replay here.
                start, wait, move = replies([first, held, active])
                self.assertEqual((start.tool, start.params), ("press_key", {"key": "Space"}))
                self.assertEqual((wait.tool, move.tool), ("skip", "drag"))
                self.assertEqual(move.params, dict(x=164, y=238, x2=464, y2=188))

    def test_competing_key(self):
        for index in (0, 2):
            with self.subTest(index=index):
                packets = opening("proof", index + 1)
                edit_opening(packets[index], add_enter)
                self.assertIs(agent.key_prompt(packets[index].image, "Space", positions=True), False)
                self.assertEqual(replies(packets)[-1].tool, "skip")

    def test_rejected_or_unreleased_launch(self):
        for fault in ("refused", "stale", "held", "queued", "missing", "frozen", "mixed"):
            with self.subTest(fault=fault):
                first, held, active = opening("proof", 3)
                if fault == "refused":
                    held.last_action["ok"] = False
                elif fault == "stale":
                    held.last_action["frame"] -= 4
                elif fault == "held":
                    active.held["keys"] = ["Space"]
                elif fault == "queued":
                    active.program = held.program
                elif fault == "missing":
                    active.frames.pop(1)
                elif fault == "frozen":
                    active.image = first.image
                    active.frames = [(t, first.image) for t, _ in active.frames]
                else:
                    active.frames[0] = (active.frames[0][0], first.image)
                self.assertEqual(replies([first, held, active])[-1].tool, "skip")

    def test_conflicting_start(self):
        for old, change in (("Space", "Enter"), ("Space", "Space or Enter"),
                            ("Press", "Never press"), ("Press", "After the bell, press")):
            with self.subTest(change=change):
                first, = opening("trial", 1)
                first.info["controls"] = first.info["controls"].replace(old, change)
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_conflicting_endpoints_or_conditions(self):
        for field, old, change in (
            ("description", "red ball to the blue square", "blue square to the red ball"),
            ("description", "red ball", "red gem"),
            ("description", "blue square", "green square"),
            ("description", "reveals", "forbids"),
            ("description", "positions.", "positions only after the bell."),
            ("controls", "left", "right"),
            ("controls", "inside", "outside"),
            ("controls", "release.", "release when the light flashes."),
        ):
            with self.subTest(change=change):
                packets = opening("proof", 3)
                player = agent.Agent()
                for packet in packets:
                    self.assertIn(old, packet.info[field])
                    packet.info[field] = packet.info[field].replace(old, change)
                    move = step(player, packet)
                    if packet.frame == 4 and move.tool == "skip":
                        break
                    self.assertEqual(move.tool, "press_key" if packet.frame == 4 else "skip")

    def test_effects_in_either_order_and_field(self):
        control = "hold the primary button on the orange pebble, drag it onto the purple nook and release"
        goal = "the purple nook receives the orange pebble"
        for effect in ("each successful transfer awards a point and both objects move to new locations",
                       "every placement creates a fresh pair and gives you a point",
                       "each delivery reveals the next pair of positions and scores one point"):
            for fields in ((control, effect + ". " + goal), (control + ". " + effect, goal)):
                with self.subTest(fields=fields):
                    pair = directed.requested_pair(*agent.pointer_phrases(*fields), agent.COLOR_NAME)
                    self.assertEqual(pair, ("orange", "purple"))

    def landing(self, packets):
        # Independent suffix test. Seed the attempt from the proof's actual
        # held program, without evaluating the earlier divergent frame 12.
        player = agent.Agent()
        self.assertEqual(step(player, packets[0]).tool, "press_key")
        self.assertEqual(step(player, packets[1]).tool, "skip")
        program = packets[4].program
        self.assertEqual(packets[4].last_action["tool"], "drag")
        player.unfamiliar.drag.attempt = tuple((p["x"], p["y"]) for p in (program[0], program[-2]))
        for packet in packets[4:10]:
            self.assertEqual(step(player, packet).tool, "skip")
        return step(player, packets[10])

    def test_follow_recorded_release(self):
        packets = opening("proof", 11)
        self.assertTrue(all(p.held["buttons"] == ["left"] for p in packets[4:9]))
        self.assertEqual(packets[9].held["buttons"], [])
        self.assertNotEqual(endpoints(packets[9].frames[0][1]), endpoints(packets[9].image))
        move = self.landing(packets)
        self.assertEqual(move.tool, "drag")
        self.assertEqual(move.params, dict(x=492, y=254, x2=123, y2=149))

    def test_landing_requires_receipt_release_and_change(self):
        for fault in ("refused", "stale", "button", "pointer", "queued", "missing", "same pair"):
            with self.subTest(fault=fault):
                packets = opening("proof", 11)
                accepted, active = packets[4], packets[10]
                if fault == "refused":
                    accepted.last_action["ok"] = False
                elif fault == "stale":
                    accepted.last_action["frame"] -= 4
                elif fault == "button":
                    active.held["buttons"] = ["left"]
                elif fault == "pointer":
                    active.held["pointer"] = accepted.held["pointer"]
                elif fault == "queued":
                    active.program_left_s = .05
                elif fault == "missing":
                    active.frames.pop()
                else:
                    active.image = accepted.image
                    active.frames = [(t, accepted.image) for t, _ in active.frames]
                self.assertEqual(self.landing(packets).tool, "skip")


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

    suite = Path(__file__).resolve().parents[1]
    replay = run_path(str(suite / "visible/test_drop.py"), init_globals=dict(
        args=args, Observation=Observation, tools=tools, agent=agent, directed=directed))
    opening, replies, endpoints = replay["opening"], replay["replies"], replay["endpoints"]
    edit_opening = run_path(str(suite / "recovery/test_delivery.py"))["edit_opening"]
    result = unittest.main(argv=["drag"], verbosity=2, exit=False).result
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
