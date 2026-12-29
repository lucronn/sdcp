"""Check the shared launch and jump against a recorded moving obstacle."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


def packets(description, controls):
    folder = args.lab / "pairs/runner-trial"
    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    photos = json.loads((folder / "pictures.json").read_bytes())
    for index, photo in enumerate(photos[:9]):
        request = json.loads(requests[index])
        assert request["frame"] == photo["frame"] == 4 * (index + 1)
        assert not request["history"] and photo["image"] == photo["recent"][-1][1]
        frames = []
        for timestamp, key in photo["recent"]:
            raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            frames.append((timestamp, raw))
        fields = request["fields"]
        fields["info"].update(description=description, controls=controls)
        yield Observation(frame=request["frame"], elapsed_s=photo["seconds"], frames=frames,
                          image=frames[-1][1], held=photo["held"], **fields)


class RunningStart(unittest.TestCase):
    def assert_pulse(self, goal, controls):
        player = agent.Agent()
        observed = []
        for obs in packets(goal, controls):
            action = player.step(obs, tools(640, 400))
            move = action.tool, validate(action.tool, action.params, 640, 400)
            if obs.frame == 4:
                self.assertEqual(move, ("press_key", {"key": "Space"}))
            elif obs.frame < 36:
                self.assertEqual(move, ("skip", {}))
            else:
                self.assertEqual(move[0], "sequence")
                observed.extend(move[1]["steps"])
        self.assertEqual(observed, [{"keys": [], "duration_frames": 2},
                                    {"keys": ["Space"], "duration_frames": 2},
                                    {"keys": [], "duration_frames": 0}])

    def test_split_role(self):
        self.assert_pulse("You run automatically. Press Space to start your timed race.",
                          "As each obstacle approaches, give Space another tap to jump.")

    def test_launch_causes_motion(self):
        self.assert_pulse("The first press of Space sets your character moving automatically. Clear each barrier.",
                          "Use later taps of Space to hop over the obstacles.")

    def test_declarative(self):
        self.assert_pulse("The runner advances on her own. Cover as much ground as possible.",
                          "Space starts the run. Tap it again for each jump.")

    def test_prompt_does_not_override_condition(self):
        for start in ("When the signal appears, press Space to begin your timed race.",
                      "Do not press Space to start your timed race.",
                      "After the bell, the first tap of Space starts the runner moving automatically.",
                      "Press Space to start your timed race only when ready."):
            first = next(packets("You run automatically.", start + " Use Space to jump obstacles."))
            self.assertEqual(agent.Agent().step(first, tools(640, 400)).tool, "skip")

    def test_conflicting_or_sustained_commands(self):
        for text in ("hold space to jump higher", "tap space to pause and use x to jump",
                     "press space twice for each jump", "do not tap space to jump",
                     "tap space for each jump if the lamp flashes", "press space to duck before a jump",
                     "use space to jump for 20 frames", "press space to wait for a jump"):
            self.assertEqual(agent.shared_jump_instructions(text, "run automatically"), text)

    def test_missing_or_denied_start(self):
        goal = "Run automatically and clear each obstacle."
        controls = "Press Space to begin the timed race. Give Space another tap to jump."
        observations = list(packets(goal, controls))
        for failure in ("lost", "held", "failed"):
            stream = deepcopy(observations)
            if failure == "lost":
                stream[0].frames.pop(0)
            elif failure == "held":
                stream[0].held["keys"] = ["Space"]
            else:
                stream[1].last_action["ok"] = False
            player = agent.Agent()
            if failure == "failed":
                self.assertEqual(player.step(stream[0], tools(640, 400)).tool, "press_key")
                self.assertTrue(all(player.step(obs, tools(640, 400)).tool == "skip" for obs in stream[1:]))
            else:
                self.assertEqual(player.step(stream[0], tools(640, 400)).tool, "skip")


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

    results = unittest.main(argv=["runner"], verbosity=2, exit=False).result
    if not results.wasSuccessful() or results.testsRun != 6 or results.skipped:
        sys.exit(1)
    modules = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=modules, tests=results.testsRun, passed=True), indent=2), file=stream)
