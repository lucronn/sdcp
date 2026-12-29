"""Check physical constraints on organizer camera requests and a second board."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest


def checked(relative, expected):
    source = args.benchmarks / relative
    assert sha256(source.read_bytes()).hexdigest() == expected, relative
    return source


def warehouse():
    archive = checked("rewritten-objectives/openings.tar.xz",
                      "9198e966830142ae2f0eeaf5166087323f6d73d0891528c79227eced85c22389")
    record = checked("rewritten-objectives/transfer.py",
                     "339e7b34513b03be06c64b08826f327d9ea79835f35019b79e261fdc9cf54134")
    camera = checked("unfamiliar-paddle/camera_replay.py",
                     "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb")
    with TemporaryDirectory() as directory, tarfile.open(archive) as files:
        files.extractall(directory, filter="data")
        packets, wire, moves = run_path(str(record))["recorded"](
            "walk", Path(directory) / "openings/walk", run_path(str(camera))["camera_turns"])
    assert len(packets) == 40 and moves > 1
    return packets, wire


def response(packet, controls, description, **updates):
    original, catalog, _ = packet
    fields = deepcopy(original)
    fields["info"].update(controls=controls, description=description)
    fields.update(updates)
    obs = Observation(**fields)
    action = Agent().step(obs, [ToolSpec(**tool) for tool in catalog])
    params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
    return action.tool, params


class Warehouse(unittest.TestCase):
    def test_title_and_board(self):
        for wording in (
            "Crates cannot be pulled or pushed through walls or other crates.",
            "You can’t pull a box or push it through another box or a wall.",
            "You can neither pull crates nor push them into walls.",
            "Pulling crates is forbidden, and neither walls nor other crates can be pushed through.",
            "Do not pull. Never push a crate through another crate.",
            "You can push but never pull.",
        ):
            with self.subTest(rule=wording):
                self.assertEqual(response(title, keys, objective + wording), ("press_key", {"key": "Space"}))
                self.assertEqual(response(board, keys, objective + wording), ("press_key", {"key": "ArrowRight"}))

    def test_obstacle_does_not_cancel_another_ban(self):
        for ban in (
            "Never pull or push.", "Crates cannot be pushed.", "Avoid the marked goal squares.",
            "Do not push crates through walls or onto goals.", "Never pull or push left.",
            "Pushing is not allowed.", "The arrow keys are disabled.", "Do not push until the bell.",
            "Wait for the light.", "Do not use the arrow keys.", "Pull the crates onto the goal.",
            "You cannot push crates through walls and must not use the right arrow.",
            "Do not push a crate through a wall or into a goal square.",
        ):
            for packet in (title, board):
                with self.subTest(ban=ban, frame=packet[0]["frame"]):
                    self.assertEqual(response(packet, keys, rules + " " + ban), ("skip", {}))
                    self.assertEqual(response(packet, keys + " " + ban, rules), ("skip", {}))

    def test_negative_language_cannot_supply_the_goal(self):
        controls = "Press Space to begin. Use the arrow keys to walk."
        for text in (
            "Collect crates on the way to the goal. Crates cannot be pushed through walls.",
            "The crates are on marked goal squares. Never push a crate through a wall.",
            "There are two boxes and two targets. Do not push a box into a wall.",
        ):
            with self.subTest(description=text):
                self.assertFalse(crate_rule(controls, text))
                self.assertEqual(response(title, controls, text), ("skip", {}))

    def test_backpressure(self):
        for packet in (title, board):
            for update in (dict(held={"buttons": ["left"]}), dict(held={"keys": ["ArrowLeft"]}),
                           dict(program_left_s=0.1)):
                with self.subTest(frame=packet[0]["frame"], update=update):
                    self.assertEqual(response(packet, keys, rules, **update), ("skip", {}))
        self.assertEqual(response(title, keys, rules, frames=title[0]["frames"][-1:]), ("skip", {}))

    def test_visible_evidence_for_move(self):
        goal = fixture["GOAL"] + " Crates cannot be pulled or pushed through walls."
        play, picture = fixture["play"], fixture["picture"]
        self.assertEqual(play(picture(), goal=goal), ("press_key", {"key": "w"}))
        for condition in (dict(blocked=True), dict(extra=(2, 2)), dict(target=None), dict(box=None)):
            with self.subTest(case=condition):
                self.assertEqual(play(picture(**condition), goal=goal), ("skip", {}))
        self.assertEqual(play(picture(), goal=goal + " Never push the crate."), ("skip", {}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build", "output"):
        cli.add_argument(field, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    modules = args.build / "modules"
    manifest = json.loads((args.build / "build.json").read_bytes())
    for name, pin in manifest["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == pin
    sys.path[:0] = [str(modules), str(args.kit)]
    from agent import Agent
    from crate_puzzle import crate_rule
    from gga.protocol import Observation, ToolSpec, tools, validate

    packets, wire = warehouse()
    title, board = packets[0], packets[2]
    keys = title[0]["info"]["controls"]
    rules = title[0]["info"]["description"]
    objective = rules.split(". ")[0] + ". "
    source = checked("first-moves/test_open_edges.py",
                     "5d55e469bcd189517b755c65692184439ad851cb6f9c318e16adc00a67a5c54b")
    fixture = run_path(str(source), init_globals=dict(Agent=Agent, Observation=Observation,
                                                     tools=tools, validate=validate))
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Warehouse)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = result.wasSuccessful() and not result.skipped and result.testsRun == 5
    report = dict(notebook=manifest["notebook"], test=sha256(Path(__file__).read_bytes()).hexdigest(),
                  opening=wire, tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                  passed=passed)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    sys.exit(0 if passed else 1)
