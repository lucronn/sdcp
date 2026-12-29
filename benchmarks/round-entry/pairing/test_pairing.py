"""Exercise the normal SDK entry point up to the first changed gameplay action."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


STUDY = Path(__file__).resolve().parents[1]
ORIGINAL = "81511754553d6c864f4580391150d40d0894c9f5a5af2c575d0a92973070b362"
SKIP = "skip", {}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def history(name, end):
    folder = args.lab / "pairs" / (name + "-trial")
    pins = results["games"][name]["players"]["trial"]["evidence"]
    for file in ("pictures.json", "camera-requests.jsonl", "turns.jsonl"):
        assert digest(folder / file) == pins[file]
    rows = (folder / "turns.jsonl").read_bytes().splitlines()
    packets = []
    for frame in range(4, end + 1, 4):
        obs = camera["packet"](name, frame, "trial")
        row = json.loads(rows[frame // 4 - 1])
        assert row["frame"] == frame and sha256(obs.image).hexdigest() == row["image_sha256"]
        assert obs.last_action == row["previous"]
        if frame > 4:
            assert row["tool"] == "skip"
        packets.append(obs)
    return packets


def replay(packets, *, controls=None, goal=None):
    player = agent.Agent()
    for obs in deepcopy(packets):
        if controls is not None:
            obs.info["controls"] = controls
        if goal is not None:
            obs.info["description"] = goal
        reply = camera["step"](player, obs)
        if obs.frame == 4:
            if reply == SKIP:
                return 4, SKIP
            if packets[1].held["pointer"]:
                assert reply == ("click", {"x": 320, "y": 245})
            else:
                assert reply == ("press_key", {"key": "Space"})
        elif reply != SKIP:
            return obs.frame, reply
    return obs.frame, SKIP


def recode(jpeg, paint):
    with Image.open(BytesIO(jpeg)) as source:
        image = source.convert("RGB")
    paint(image)
    data = BytesIO()
    image.save(data, format="JPEG", quality=90)
    return data.getvalue()


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets = history("drag", 12)
        goal = cls.packets[0].info["description"]
        cls.rule, cls.movement = goal.rsplit(". ", 1)
        turns = args.lab / "pairs/drag-proof/turns.jsonl"
        assert digest(turns) == "c456c839c546a1dd2ffce055c13dde6834be38f5d46b6fa7a8ec9a5eedc7d607"
        proof = json.loads(turns.read_bytes().splitlines()[2])
        assert proof["tool"] == "drag" and proof["frame"] == 12
        assert proof["image_sha256"] == sha256(cls.packets[-1].image).hexdigest()
        cls.expected = proof["params"]

    def delivery(self, **changes):
        frame, (tool, point) = replay(self.packets, **changes)
        self.assertEqual((frame, tool), (12, "drag"))
        for keys in (("x", "y"), ("x2", "y2")):
            self.assertLessEqual(dist([point[k] for k in keys], [self.expected[k] for k in keys]), 3)
        return point

    def test_movement_does_not_reverse_the_drag(self):
        first = self.delivery()
        for move in ("The square and ball move after every delivery.",
                     "After each successful placement, the blue square and the red ball reappear at new spots.",
                     "The ball and the blue square both shift to different locations after a drop."):
            self.assertEqual(self.delivery(goal=self.rule + ". " + move), first)
            self.assertEqual(self.delivery(goal=move + " " + self.rule), first)

    def test_names_are_bound_by_role(self):
        command = self.packets[0].info["controls"].replace("ball", "parcel").replace("square", "bin")
        self.delivery(controls=command, goal="Get a point for each red parcel you place in the blue bin. "
                      "The bin and parcel move after every placement.")
        self.delivery(controls=command, goal="Deliver the red parcel to the blue bin. "
                      "Every successful drop scores a point and gives you a new pair of positions.")

    def test_contradiction_vetoes_the_gesture(self):
        for move in ("The ball and ball move after every delivery.", "The green ball and square move after a drop.",
                     "The blue ball and red square shift after every delivery.", "The square and box move after a drop.",
                     "After every drop the ball and square move if the lamp is lit.",
                     "The ball and square move after a drop. Wait for the signal.",
                     "Each blue square dropped on the red ball earns a point."):
            self.assertEqual(replay(self.packets, goal=self.rule + ". " + move)[1], SKIP, move)

    def test_two_distinct_roles_are_required(self):
        command = self.packets[0].info["controls"].replace("square", "ball")
        goal = self.rule.replace("square", "ball") + ". The ball and the ball move after each drop."
        self.assertEqual(replay(self.packets, controls=command, goal=goal)[1], SKIP)

    def test_receipt_and_release(self):
        for fault in ("rejected", "absent", "held", "queued", "stale"):
            packets = deepcopy(self.packets)
            if fault == "rejected":
                packets[1].last_action["ok"] = False
            elif fault == "absent":
                packets[1].last_action.clear()
            elif fault == "held":
                packets[-1].held["buttons"] = ["left"]
            elif fault == "queued":
                packets[-1].program_left_s = .05
            else:
                packets[-1].frames = packets[-1].frames[1:]
            self.assertEqual(replay(packets), (12, SKIP), fault)

    def test_competing_destination_or_pickup(self):
        for x, y in (("x", "y"), ("x2", "y2")):
            def paint(image):
                ink = image.getpixel((self.expected[x], self.expected[y]))
                ImageDraw.Draw(image).rectangle((275, 112, 329, 166), fill=ink)

            packets = deepcopy(self.packets)
            obs = packets[-1]
            obs.image = recode(obs.image, paint)
            obs.frames = [(t, obs.image) for t, _ in obs.frames]
            self.assertEqual(replay(packets), (12, SKIP))


class Aiming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets = history("aim", 16)
        cls.control = cls.packets[0].info["controls"]
        cls.goal = cls.packets[0].info["description"]
        cls.grader = run_path(str(STUDY / "caption/aim_transfer.py"))["AimCamera"](args.lab)

    def hit(self, **changes):
        frame, (tool, point) = replay(self.packets, **changes)
        reply = dict(frame=frame, tool=tool, params=point)
        self.assertEqual(self.grader.verify_shot(reply), [20, 22])
        return point

    def test_delayed_hit_on_the_recorded_camera(self):
        self.hit()

    def test_referents_and_plural_subjects(self):
        expected = self.hit()
        for obj in ("objects", "targets"):
            for name in ("rafts", "drones", "lanterns"):
                command = self.control.replace("targets", obj)
                for warning in ("ones", name):
                    goal = self.goal.replace("buoys", name).replace("green ones", "green " + warning)
                    with self.subTest(command=command, goal=goal):
                        self.assertEqual(self.hit(controls=command, goal=goal), expected)

    def test_conflicting_subjects_and_exclusions(self):
        for old, new in (("ones", "stars"), ("Each red", "Each green"), ("moving ", ""),
                         ("buoys", "buttons"), ("green", "red"), ("buoys", "bombs"),
                         ("hit is worth", "hit costs")):
            self.assertEqual(replay(self.packets, goal=self.goal.replace(old, new))[1], SKIP, new)
        for old, new in (("targets", "target"), ("red", "blue"), ("targets", "ships"),
                         ("Left-click", "Right-click"), ("moving ", "")):
            self.assertEqual(replay(self.packets, controls=self.control.replace(old, new))[1], SKIP, new)
        for extra in ("Never click the buoys.", "Hit the moving red rafts.", "All firing is suspended.",
                      "Only when directed.", "Click a red buoy.", "Avoid blue buoys."):
            self.assertEqual(replay(self.packets, goal=self.goal + " " + extra)[1], SKIP, extra)

    def test_receipts_and_motion(self):
        for fault in ("rejected", "absent", "held", "queued", "missing", "out of order", "static"):
            packets = deepcopy(self.packets)
            obs = packets[-1]
            if fault == "rejected":
                packets[1].last_action["ok"] = False
            elif fault == "absent":
                packets[1].last_action.clear()
            elif fault == "held":
                obs.held["buttons"] = ["left"]
            elif fault == "queued":
                obs.program_left_s = .1
            elif fault == "missing":
                obs.frames = obs.frames[1:]
            elif fault == "out of order":
                obs.frames[0], obs.frames[1] = obs.frames[1], obs.frames[0]
            else:
                obs.frames = [(t, obs.image) for t, _ in obs.frames]
            self.assertEqual(replay(packets)[1], SKIP, fault)

    def scene(self, *, crossing=False, dim=(), gone=False):
        # At frame 20 the red center reaches x=195. The second green disk
        # crosses x=197 then, four pictures after the last observation.
        packets = deepcopy(self.packets)
        obs = packets[-1]
        for index, (timestamp, jpeg) in enumerate(obs.frames):
            def paint(image):
                image.paste((27, 31, 39), (0, 0, *image.size))
                draw = ImageDraw.Draw(image)
                x = 160 + index * 5
                draw.ellipse((x - 19, 191, x + 19, 229), fill=(240, 36, 36))
                draw.ellipse((62, 85, 102, 125), fill=(60, 240, 36))
                if not gone or index < 3:
                    u, v = 260 - index * 9, 210 if crossing else 310
                    ink = (36, 240, 156) if index in dim else (60, 240, 36)
                    draw.ellipse((u - 20, v - 20, u + 20, v + 20), fill=ink)
            obs.frames[index] = timestamp, recode(jpeg, paint)
        obs.image = obs.frames[-1][1]
        return replay(packets)

    def test_blocked_at_application_time(self):
        for dim in ((), (0, 3)):
            frame, (tool, point) = self.scene(dim=dim)
            self.assertEqual((frame, tool), (16, "click"))
            self.assertLessEqual(dist((point["x"], point["y"]), (195, 210)), 3)
            self.assertEqual(self.scene(crossing=True, dim=dim), (16, SKIP))

    def test_partial_masks_need_two_complete_observations(self):
        self.assertEqual(self.scene(gone=True), (16, SKIP))
        self.assertEqual(self.scene(dim=(1, 2, 3)), (16, SKIP))

    def test_wider_mask_must_preserve_each_original_exclusion(self):
        from targeting import complete_exclusions

        first, second = (100, 60, 30), (190, 60, 30)
        strict = [[first], [first, second], [first, second], [second]]
        broader = [[(102, 60, 32), second]] * 4
        result = complete_exclusions(strict, broader)
        self.assertEqual(result[1], [(100, 60, 36), second])
        for bad in ([first], [first, first], [(170, 60, 29), second], [first, (190, 60, 50)]):
            self.assertIsNone(complete_exclusions(strict, [broader[0], bad, *broader[2:]]))
        self.assertIsNone(complete_exclusions([[first], [first, first], *strict[2:]], broader))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    assert digest(args.lab / "results.json") == ORIGINAL
    results = json.loads((args.lab / "results.json").read_bytes())
    camera = run_path(str(STUDY / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    result = unittest.main(argv=["pairing"], verbosity=2, exit=False).result
    success = result.wasSuccessful() and result.testsRun == 13 and not result.skipped
    files = {name: digest(args.modules / name) for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=files, tests=result.testsRun, successful=success), indent=2), file=stream)
    if not success:
        raise SystemExit(1)
