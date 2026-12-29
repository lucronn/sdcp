"""Replay recorded pointer launches and check proposed first actions against later pictures."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest


def requests(game, role, count):
    folder = args.lab / "pairs" / f"{game}-{role}"

    def jpeg(key):
        image = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(image).hexdigest() == key
        return image

    packets = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    result = []
    for index in range(count):
        req, pic = json.loads(packets[index]), pictures[index]
        assert req["frame"] == pic["frame"] == 4 * (index + 1) and not req["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        result.append(Observation(frame=pic["frame"], image=jpeg(pic["image"]), held=pic["held"],
                                  elapsed_s=pic["seconds"], frames=frames, **req["fields"]))
    return result


def program(obs, action):
    sdk = Inputs(SimpleNamespace(viewport=(obs.info["width"], obs.info["height"])))
    sdk.check_static(action.tool, action.params)
    steps = sdk.steps(action.tool, action.params)
    start = obs.frame + obs.info["grid_frames"]
    starts, end, _ = schedule(steps, start, set(), set())
    assert not steps[-1]["buttons"]
    return starts[0], end


class PointerLaunch(unittest.TestCase):
    def test_drag_opening(self):
        for role in ("proof", "trial"):
            obs = requests("drag", role, 3)
            player = agent.Agent()
            first, held, next_move = (player.step(o, tools(640, 400)) for o in obs)
            self.assertEqual((first.tool, first.params), ("press_key", {"key": "Space"}))
            self.assertEqual(held.tool, "skip")
            if role == "trial":
                self.assertEqual(obs[1].last_action["tool"], "skip")
                self.assertEqual(next_move.tool, "skip")
                continue
            self.assertEqual(next_move.tool, "drag")
            for key, value in zip(("x", "y", "x2", "y2"), (164, 248, 476, 188)):
                self.assertAlmostEqual(next_move.params[key], value, delta=2)
            self.assertEqual(program(obs[2], next_move), (16, 34))

    def test_activity_and_print_must_agree(self):
        first, _, active = requests("drag", "proof", 3)
        goal = "Make as many deliveries as possible by dropping the red ball on the blue square."
        for phrase in ("Tap Space to open your packing bench.", "Hit Space to open the delivery station."):
            first.info["description"] = phrase + " " + goal
            self.assertEqual(agent.Agent().step(first, []).tool, "press_key")
            active.info["description"] = first.info["description"]
            self.assertEqual(agent.Agent().step(active, []).tool, "skip")
            first.info["description"] = phrase.replace("Space", "Enter") + " " + goal
            self.assertEqual(agent.Agent().step(first, []).tool, "skip")

    def test_reject_nonplay_or_uncertain_launch(self):
        first = requests("drag", "trial", 1)[0]
        goal = first.info["description"]
        for other in ("help", "settings", "preview", "tutorial", "inventory", "sorting menu",
                      "next sorting desk", "desk", "packing station only when ready"):
            first.info["description"] = goal.replace("sorting desk", other)
            self.assertEqual(agent.Agent().step(first, []).tool, "skip", other)
        for other in ("Never " + goal, "After the signal, " + goal, goal.replace("blue", "purple"),
                      goal + " Press Enter to open the packing desk.", goal + " Wait for the bell."):
            first.info["description"] = other
            self.assertEqual(agent.Agent().step(first, []).tool, "skip", other)

    def test_unambiguous_score(self):
        click = "left-click a blue star to tag it. a miss or a yellow hit ends your combo"
        goal = "earn a point for each blue star you catch in motion. spare yellow stars and keep your combo going"
        result = target_intent(*agent.pointer_phrases(click, goal), agent.COLOR_NAME)
        self.assertIsNotNone(result)
        self.assertEqual((result.color, result.excluded, result.moving), ("blue", ("yellow",), True))
        for other in (goal.replace("yellow", "blue"), goal.replace("yellow", "pink"),
                      goal.replace("blue", "purple"), "if ready, " + goal,
                      goal.replace("blue", "blue or purple"), goal + ". shoot only when ready"):
            self.assertEqual(agent.pointer_phrases(click, other), (click, other))

    def test_shot_at_application(self):
        for role, launch_frame in (("trial", 16), ("proof", 20)):
            player = agent.Agent()
            index = launch_frame // 4 - 1
            obs = requests("aim", role, index + 3)
            actions = [player.step(o, tools(640, 400)) for o in obs[:index + 1]]
            self.assertEqual([a.tool for a in actions], ["click"] + ["skip"] * (index - 1) + ["click"])
            self.assertLess(hypot(actions[0].params["x"] - 468, actions[0].params["y"] - 206), 3)
            shot = actions[-1]
            start, end = program(obs[index], shot)
            self.assertEqual((start, end), (launch_frame + 4, launch_frame + 6))
            for _, image in [obs[index+1].frames[-1], *obs[index+2].frames[:2]]:
                targets = centers(image, (640, 400), "red", agent.hue_mask, agent.component_boxes)
                self.assertTrue(any(hypot(x-shot.params["x"], y-shot.params["y"]) < diameter * .35
                                    for x, y, diameter in targets))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools
    from targeting import centers, target_intent

    result = unittest.main(argv=["mouse"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 5 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
