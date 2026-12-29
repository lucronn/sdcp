"""Check that a delivery follows the controls when the goal and screen vary independently."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


EXPECTED = [dict(x=164, y=238, x2=464, y2=188), dict(x=182, y=250, x2=432, y2=176)]
START = ("press_key", {"key": "Space"})
SKIP = ("skip", {})


def decide(screen, goal, controls, fault=None):
    """Stop at the first difference. Only the first two inputs can be carried forward."""
    player = agent.Agent()
    frames = deepcopy(packets[screen])
    if fault:
        fault(*frames)
    for expected, obs in zip([START, SKIP, None], frames):
        obs.info.update(controls=controls, description=goal)
        reply = player.step(obs, tools(obs.info["width"], obs.info["height"]))
        choice = reply.tool, reply.params
        if choice != expected:
            return obs.frame, choice


def matrix():
    rows = []
    for screen, goal, controls in product(range(2), repeat=3):
        frame, action = decide(screen, goals[goal], commands[controls])
        assert frame == 12 and action in (SKIP, ("drag", EXPECTED[screen]))
        rows.append(dict(screen=screen, goal=goal, controls=controls,
                         frame=frame, action=action[0], params=action[1]))
    return rows


class DeliveryTests(unittest.TestCase):
    def test_eight_crosses(self):
        self.assertEqual(sum(row["action"] == "drag" for row in measured), 8)

    def test_read_endpoints(self):
        for i, (_, _, active) in enumerate(packets):
            a, b = replay["endpoints"](active.image)
            self.assertEqual(dict(x=a[0], y=a[1], x2=b[0], y2=b[1]), EXPECTED[i])

    def test_effects_independently(self):
        lines = goals[1].split(". ")
        for show_score, show_next in product((True, False), repeat=2):
            parts = [lines[0]]
            if show_score:
                parts.append(lines[1])
            if show_next:
                parts.append(lines[2])
            goal = ". ".join(parts).rstrip(".") + "."
            self.assertEqual(decide(1, goal, commands[1]), (12, ("drag", EXPECTED[1])))

    def test_new_reward_prose(self):
        for goal in (
            "Each red ball placed in the blue square earns three stars. Both pieces respawn.",
            "Collect points with deliveries. The pieces reappear in different locations.",
            "Every red ball inside the blue square adds to your score.",
            "Find both objects again after a successful delivery. Maximize your score.",
        ):
            with self.subTest(goal=goal):
                self.assertEqual(decide(1, goal, commands[1]), (12, ("drag", EXPECTED[1])))

    def test_color_and_object_roles(self):
        for a, b in [("orange", "purple"), ("green", "yellow")]:
            goal = f"Every {a} marble inside the {b} tray earns two points."
            action = f"Hold the left button on the {a} marble, drag it into the {b} tray and release."
            pair = agent.pointer_phrases(action.lower(), goal.lower())
            self.assertEqual(directed.requested_pair(*pair, agent.COLOR_NAME), (a, b))

    def test_mismatched_roles(self):
        for screen in range(2):
            for goal in (
                "Each blue square placed on a red ball wins a point.",
                "Each red coin inside the blue square earns a point.",
                "Each red ball inside the green square earns a point.",
                "Drop the square onto the ball for points.",
                "Deliver the red ball to the blue square or the green square.",
                "Each red ball outside the blue square earns a point.",
            ):
                with self.subTest(screen=screen, goal=goal):
                    self.assertNotEqual(decide(screen, goal, commands[1])[1][0], "drag")

    def test_restrictions(self):
        for screen in range(2):
            for constraint in (
                " Do not drag until instructed.",
                " You score only after the bell.",
                " Wait for a signal before scoring.",
                " The red ball costs two points.",
                " Hold the right button for points.",
                " If the gate is open, score as many points as possible.",
                " Each successful delivery forbids scoring.",
            ):
                with self.subTest(screen=screen, constraint=constraint):
                    choice = decide(screen, goals[1] + constraint, commands[1])[1]
                    self.assertNotEqual(choice[0], "drag")

    def test_release_and_feedback(self):
        for fault in ("missing", "denied", "held", "stale", "frozen", "queued"):
            def edit(first, mid, active):
                if fault == "missing":
                    active.frames.pop(1)
                elif fault == "denied":
                    mid.last_action["ok"] = False
                elif fault == "held":
                    active.held["keys"] = ["Space"]
                elif fault == "stale":
                    mid.last_action["run_frame"] -= 4
                elif fault == "queued":
                    active.program_left_s = .2
                else:
                    active.image = first.image
                    active.frames = [(n, first.image) for n, _ in active.frames]
            with self.subTest(fault=fault):
                self.assertEqual(decide(1, goals[1], commands[1], edit)[1], SKIP)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output", "prior"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("--baseline", action="store_true")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation, tools

    helper = Path(__file__).resolve().parents[1] / "visible/test_drop.py"
    replay = run_path(str(helper), init_globals=dict(
        args=args, Observation=Observation, agent=agent, directed=directed, tools=tools))
    packets = []
    current = args.lab
    for folder in (args.prior, current):
        args.lab = folder
        lines = (folder / "pairs/drag-trial/turns.jsonl").read_text().splitlines()
        rows = [json.loads(line) for line in lines[:3]]
        assert [(row["tool"], row["params"]) for row in rows[:2]] == [START, SKIP]
        sequence = replay["opening"]("trial", 3)
        assert [sha256(p.image).hexdigest() for p in sequence] == [r["image_sha256"] for r in rows]
        packets.append(sequence)

    goals = [s[0].info["description"] for s in packets]
    commands = [s[0].info["controls"] for s in packets]
    assert goals[0] != goals[1] and commands[0] != commands[1]
    measured = matrix()
    hashes = {n: sha256((args.modules / n).read_bytes()).hexdigest()
              for n in ("agent.py", "directed.py", "targeting.py")}
    record = dict(modules=hashes, matrix=measured, matched=sum(x["action"] == "drag" for x in measured))
    print(record["matched"], "of", len(measured))
    if not args.baseline:
        result = unittest.main(argv=["delivery"], verbosity=2, exit=False).result
        if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
            sys.exit(1)
        record.update(tests=result.testsRun, passed=True)
    with args.output.open("x") as stream:
        print(json.dumps(record, indent=2), file=stream)
