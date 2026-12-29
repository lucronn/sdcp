"""Require a complete work-area command and a consistent visible launch key."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


START = ("press_key", {"key": "Space"})
WAIT = ("skip", {})


def first(area=None, command=None):
    obs = deepcopy(opening)
    text = obs.info["description"]
    if area is not None:
        text = text.replace("sewing table", area)
    if command is not None:
        text = command + " " + text.split(". ", 1)[1]
    obs.info["description"] = text
    return step(agent.Agent(), obs)


class ActivityTests(unittest.TestCase):
    def test_original(self):
        self.assertEqual(first(), START)

    def test_activity_name_varies(self):
        for area in ("drafting desk", "weaving room", "repair bench", "pottery station"):
            with self.subTest(area=area):
                self.assertEqual(first(area), START)

    def test_other_screen_purposes(self):
        for area in ("settings desk", "tutorial room", "profile area", "inventory table",
                     "preview station", "next room", "saved desk", "red station", "exit room"):
            with self.subTest(area=area):
                self.assertEqual(first(area), WAIT)

    def test_incomplete_and_deferred_start(self):
        for cmd in ("Press Space.", "Wait. Press Space to open the work table.",
                    "Press Space to open the work table after the bell.",
                    "Never press Space to open the work table."):
            with self.subTest(cmd=cmd):
                self.assertEqual(first(command=cmd), WAIT)

    def test_wrong_key(self):
        self.assertEqual(first(command="Press Enter to open the drafting desk."), WAIT)

    def test_ambiguous_action(self):
        for suffix in (" Wait for the bell.", " Never move the red ball.",
                       " Deliver the blue square to the red ball."):
            obs = deepcopy(opening)
            obs.info["description"] += suffix
            self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_changing_title(self):
        obs = deepcopy(opening)
        obs.frames[0] = obs.frames[0][0], packet("drag", 16, "proof").image
        self.assertNotEqual(obs.frames[0][1], obs.image)
        self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_playing_screen_is_not_a_start(self):
        obs = packet("drag", 16, "proof")
        self.assertEqual(step(agent.Agent(), obs), WAIT)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    camera = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    packet, step = camera["packet"], camera["step"]
    opening = packet("drag", 4, "trial")
    assert "sewing table" in opening.info["description"]
    result = unittest.main(argv=["launch"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
