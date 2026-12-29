"""Cross directional instructions and scoring clauses on a recorded delivery opening."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


def replay(goal=None, controls=None, fault=None):
    """Use the trial history only up to its first changed request."""
    player = agent.Agent()
    observations = deepcopy(packets)
    if fault:
        fault(*observations)
    for obs, old in zip(observations, recorded, strict=True):
        if goal is not None:
            obs.info["description"] = goal
        if controls is not None:
            obs.info["controls"] = controls
        reply = step(player, obs)
        if reply != (old["tool"], old["params"]):
            break
    return obs.frame, reply


class DeliveryRoles(unittest.TestCase):
    def assert_drop(self, *args):
        frame, (tool, params) = replay(*args)
        self.assertEqual((frame, tool), (12, "drag"))
        for key, value in endpoints.items():
            self.assertAlmostEqual(params[key], value, delta=2)

    def test_recorded_direction_and_independent_qualifiers(self):
        self.assert_drop()
        for verb, detail, scene in product(("Move", "Return"), ("", "relay "), ("", " on the map")):
            with self.subTest(verb=verb, detail=detail, scene=scene):
                self.assert_drop(f"{verb} the red {detail}ball to the blue square{scene}.")

    def test_named_roles_across_fields(self):
        for control, goal in (
            ("Primary mouse drag.", "Drag the red ball onto the blue square."),
            ("Hold down the primary button on the ball, drag it to the square and let go.",
             "The blue landing square receives the red courier ball."),
            ("Grab the red seed ball with the left button, carry it to the square and release.",
             "The ball must be delivered into the blue square in the arena."),
            ("Use the primary mouse button to drag the ball and release it over the square.",
             "Each red ball you leave on the blue square counts as one delivery."),
            ("Pick up and drag with the left mouse button, then release to drop.",
             "Score by dropping the red ball on the blue square."),
        ):
            with self.subTest(control=control):
                self.assert_drop(goal, "Press Space to begin. " + control)

    def test_other_objects_and_palettes(self):
        for src, dst in (("orange", "green"), ("purple", "yellow"), ("pink", "cyan")):
            control = f"hold the left button on the {src} pebble and drag it onto the {dst} tray, then release"
            for goal in (f"the {dst} wooden tray is the destination for the {src} river pebble",
                         f"transport the {src} pebble to the {dst} tray on the board",
                         "each pebble placed in the tray earns three stars"):
                with self.subTest(goal=goal):
                    phrases = agent.pointer_phrases(control, goal)
                    self.assertEqual(directed.requested_pair(*phrases, agent.COLOR_NAME), (src, dst))

    def test_score_and_relocation_order(self):
        for effect in ("Every delivery awards a point and another pair appears elsewhere.",
                       "Each drop reveals a new pair and gives you two points.",
                       "Both pieces respawn. Each ball inside the square adds to your score."):
            for goal in (effect + " " + move, move + " " + effect):
                with self.subTest(goal=goal):
                    self.assert_drop(goal)

    def test_reversed_or_conflicting_names(self):
        for goal in ("The ball receives the square.", "The square inside the ball earns points.",
                     "Route the red courier token to the blue square.",
                     "Return the red green ball to the blue square.",
                     "Return the red ball to the blue square or the tray.",
                     "The red ball must be placed in the violet square.",
                     "The blue square is the destination for the red pebble."):
            with self.subTest(goal=goal):
                self.assertEqual(replay(goal)[1], WAIT)
        controls = command.replace("red ball", "red cargo ball")
        self.assertEqual(replay("Move the red river ball to the blue square.", controls)[1], WAIT)

    def test_non_scoring_geometry(self):
        for relation in ("far from", "beside", "outside", "behind", "near", "under"):
            with self.subTest(relation=relation):
                goal = f"Each red ball {relation} the blue square earns a point."
                self.assertEqual(replay(goal)[1], WAIT)

    def test_penalties_and_conditions(self):
        for effect in ("Each successful delivery subtracts a point.", "Deliveries are suspended.",
                       "Score only when the buzzer sounds.", "The red ball in the blue square deducts points.",
                       "Each drop scores a point and locks the controls.", "You earn points during a pause.",
                       "Both pieces respawn before you may drag.", "The next pair appears after a signal."):
            with self.subTest(effect=effect):
                self.assertEqual(replay(move + " " + effect)[1], WAIT)

    def test_fallback_checks_the_entire_instruction(self):
        simple = "Drag the red ball onto the blue square."
        repeated = "Hold the left button on the red ball, drag it to the blue square and release."
        for control, goal in (
            (simple, "You score only when the bell rings."),
            (simple, "The square inside the ball earns points."),
            (repeated, move + " Each delivery loses a point."),
            ("Hold the left button on the square, drag it onto the ball and release.", simple),
            ("Use the left mouse button to drag and drop.", simple + " Wait for permission."),
            ("Use the primary button to drag and drop. Deliveries are suspended.", simple),
        ):
            with self.subTest(control=control, goal=goal):
                self.assertEqual(replay(goal, "Press Space to begin. " + control)[1], WAIT)

    def test_inconsistent_or_restricted_gesture(self):
        for old, replacement in (("left", "right"), ("red ball", "red mine"), ("onto", "beside"),
                                 ("release it there", "release it there if the lights flash"),
                                 ("blue square", "blue triangle")):
            with self.subTest(replacement=replacement):
                self.assertIn(old, command)
                self.assertEqual(replay(controls=command.replace(old, replacement))[1], WAIT)

    def test_receipt_release_and_frame_evidence(self):
        for fault in ("pending", "held", "denied", "stale", "incomplete", "frozen"):
            def edit(first, held, live):
                if fault == "pending":
                    live.program_left_s = .1
                elif fault == "held":
                    live.held["keys"] = ["Space"]
                elif fault == "denied":
                    held.last_action["ok"] = False
                elif fault == "stale":
                    held.last_action["run_frame"] -= 4
                elif fault == "incomplete":
                    live.frames.pop(1)
                else:
                    live.image = first.image
                    live.frames = [(t, first.image) for t, _ in live.frames]
            with self.subTest(fault=fault):
                self.assertEqual(replay(fault=edit), (12, WAIT))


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

    helper = Path(__file__).resolve().parents[1] / "ground/test_board.py"
    camera = run_path(str(helper), init_globals=dict(args=args, Observation=Observation,
                                                    tools=tools, validate=validate))
    step, WAIT = camera["step"], camera["WAIT"]
    packets = [camera["packet"]("drag", n, "trial") for n in (4, 8, 12)]
    command = packets[0].info["controls"]
    move = "Move the red ball to the blue square."
    folder = args.lab / "pairs"
    recorded = [json.loads(line) for line in (folder / "drag-trial/turns.jsonl").read_bytes().splitlines()[:3]]
    assert [sha256(p.image).hexdigest() for p in packets] == [r["image_sha256"] for r in recorded]
    assert [(r["tool"], r["params"]) for r in recorded] == [("press_key", {"key": "Space"}), WAIT, WAIT]
    proof = json.loads((folder / "drag-proof/turns.jsonl").read_bytes().splitlines()[3])
    assert (proof["frame"], proof["tool"]) == (16, "drag")
    endpoints = proof["params"]
    assert endpoints.keys() == {"x", "y", "x2", "y2"}

    result = unittest.main(argv=["roles"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 10 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
