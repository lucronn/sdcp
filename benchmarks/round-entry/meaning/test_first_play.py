"""Offline camera test of the first released gameplay decision and SDK program."""
from argparse import ArgumentParser
from hashlib import sha256
from math import hypot
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import unittest


def opening(name, role="proof"):
    folder = args.fresh / "pairs" / f"{name}-{role}"

    def image(key):
        buf = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(buf).hexdigest() == key
        return buf

    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    result = []
    for line, pic in zip(requests[:6], pictures[:6], strict=True):
        req = json.loads(line)
        assert req["frame"] == pic["frame"] and not req["history"]
        frames = [(t, image(key)) for t, key in pic["recent"]]
        result.append(Observation(image=image(pic["image"]), elapsed_s=pic["seconds"], frames=frames,
                                  held=pic["held"], frame=pic["frame"], **req["fields"]))
    return result


def schedule_reply(action, obs):
    sdk = Inputs(SimpleNamespace(viewport=(obs.info["width"], obs.info["height"])))
    sdk.check_static(action.tool, action.params)
    steps = sdk.steps(action.tool, action.params)
    starts, end, _ = schedule(steps, obs.frame + obs.info["grid_frames"], set(), set())
    assert not steps[-1]["buttons"]
    return starts, end


class FirstPlay(unittest.TestCase):
    def test_drop_on_both_recordings(self):
        for role in ("proof", "trial"):
            with self.subTest(role=role):
                obs = opening("drag", role)
                player = agent.Agent()
                start, wait, drop = (player.step(o, []) for o in obs[:3])
                self.assertEqual((start.tool, start.params["key"], wait.tool, drop.tool),
                                 ("press_key", "Space", "skip", "drag"))
                point = drop.params
                self.assertLessEqual(hypot(point["x"] - 150, point["y"] - 248), 3)
                self.assertLessEqual(hypot(point["x2"] - 474, point["y2"] - 168), 3)
                starts, end = schedule_reply(drop, obs[2])
                self.assertEqual((starts[0], len(starts), end), (16, 19, 35))

    def test_no_drop_without_confirmed_transition(self):
        for condition in ("unchanged", "mixed", "rejected", "held", "old"):
            with self.subTest(condition=condition):
                first, pending, live = opening("drag")[:3]
                if condition == "unchanged":
                    live.image = first.image
                    live.frames = [(t, first.image) for t, _ in live.frames]
                if condition == "mixed":
                    live.frames[0] = live.frames[0][0], first.image
                if condition == "rejected":
                    pending.last_action["ok"] = False
                if condition == "held":
                    live.held["keys"] = ["Space"]
                if condition == "old":
                    live.frames[0] = first.frames[0]
                player = agent.Agent()
                self.assertEqual([player.step(o, []).tool for o in (first, pending, live)],
                                 ["press_key", "skip", "skip"])

    def test_shot_after_play_symbol(self):
        obs = opening("aim")
        player = agent.Agent()
        start, pending, waiting, shot = (player.step(o, []) for o in obs[:4])
        self.assertEqual([start.tool, pending.tool, waiting.tool, shot.tool], ["click", "skip", "skip", "click"])
        self.assertLess(hypot(start.params["x"] - 320, start.params["y"] - 213), 4)
        starts, end = schedule_reply(shot, obs[3])
        self.assertEqual((starts[0], end), (20, 22))
        # The proof picked a different lane. Check the candidate's own point from
        # the photographed center at application through button release.
        for _, image in [obs[4].frames[-1], *obs[5].frames[:2]]:
            red = centers(image, (640, 400), "red", agent.hue_mask, agent.component_boxes)
            self.assertTrue(any(hypot(shot.params["x"] - x, shot.params["y"] - y) < d / 4
                                for x, y, d in red))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "fresh", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation
    from targeting import centers

    result = unittest.main(argv=["first_play"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 3 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
