"""A verified start and a grounded next move have separate evidence requirements."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


class Handoff(unittest.TestCase):
    def act(self, obs):
        reply = self.player.step(obs, tools(640, 400))
        validate(reply.tool, reply.params, 640, 400)
        return reply.tool, reply.params

    def setUp(self):
        self.player = Agent()

    def test_unresolved_drop_does_not_hide_a_printed_start(self):
        controls = "Press Space to start. Drag using the mouse."
        goal = "Get the yellow parcel home."
        self.assertEqual(self.act(obs(controls=controls, goal=goal)), ("press_key", {"key": "Space"}))
        for frame in (8, 12, 16):
            picture_after = picture("", marker=140) if frame >= 12 else picture()
            receipt = accepted() if frame == 8 else {}
            self.assertEqual(self.act(obs(frame, controls, goal, image=picture_after, receipt=receipt)), ("skip", {}))

    def test_unknown_gesture_does_not_justify_a_key(self):
        controls = "Press Space to start. Drag using the mouse."
        for prompt in ("Press Enter to start", "Ready", ""):
            self.setUp()
            request = obs(controls=controls, goal="Get the yellow parcel home.", image=picture(prompt))
            self.assertEqual(self.act(request), ("skip", {}))

    def test_vague_click_cannot_override_a_prohibition(self):
        for restriction in ("Ignore blue targets.", "Hit white targets.", "Ignore cyan targets if moving."):
            self.setUp()
            request = obs(controls="Click to start. Left click to shoot. " + restriction,
                          goal="Hit moving blue targets. Avoid orange targets.",
                          image=picture("", buttons=[300]))
            self.assertEqual(self.act(request), ("skip", {}))

    def test_objective_first_still_requires_the_pictured_key(self):
        request = obs(controls="To start, press Space. Drag with the left mouse button and release to drop.",
                      goal="Move the orange ball onto the blue square.")
        self.assertEqual(self.act(request), ("press_key", {"key": "Space"}))

    def test_repeated_mention_of_a_directed_drop(self):
        for source, target in (("green ball", "orange square"), ("blue disc", "red ring")):
            text = f"hold the left mouse button on the {source}, drag it onto the {target} and release."
            goal = f"deliver the {source} to the {target}. score as many deliveries as possible."
            self.assertEqual(requested_pair(text, goal, COLOR_NAME), (source.split()[0], target.split()[0]))

    def test_conflicting_or_qualified_drop(self):
        text = "hold the left mouse button on the blue ball, drag it onto the red pad and release."
        goal = "deliver the blue ball to the red pad."
        for other in ("deliver the red pad to the blue ball.", "deliver the green ball to the red pad.",
                      goal + " avoid moving the ball.", goal + " only if the bell rings.",
                      "deliver the blue ball to the red triangle."):
            self.assertIsNone(requested_pair(text, other, COLOR_NAME))
        self.assertIsNone(requested_pair("if ready, " + text, goal, COLOR_NAME))

    def test_first_piece_is_the_opening_turn(self):
        goal = "Play the first purple disc against the white computer. Connect four in a line, including diagonally."
        controls = "Click a column to drop a disc into the lowest empty row"
        self.assertTrue(column_rules(controls, goal))
        for other in (goal.replace("first", "second"), "Never " + goal, goal + " The opponent moves first."):
            self.assertFalse(column_rules(controls, other))

    def test_explicit_moving_target_and_penalty(self):
        controls = "aim the pointer at a moving blue comet and left-click to shoot."
        goal = "hit moving blue targets. avoid the orange comets, which cost a point."
        self.assertEqual(target_colors(*pointer_phrases(controls, goal), COLOR_NAME), ("blue", "orange"))
        for other in ("never " + goal, goal + " hit the orange comets instead.", goal.replace("blue", "red")):
            self.assertEqual(pointer_phrases(controls, other), (controls, other))


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent, COLOR_NAME, pointer_phrases
    from column_game import column_rules
    from directed import requested_pair
    from targeting import target_colors
    from gga.protocol import Observation, tools, validate

    fixtures = run_path(str(Path(__file__).resolve().parents[1] / "test_entry.py"), init_globals={"Observation": Observation})
    obs, picture, accepted = (fixtures[key] for key in ("obs", "picture", "accepted"))
    result = unittest.main(argv=["handoff"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    hashes = {name: sha256((modules / name).read_bytes()).hexdigest()
              for name in ("agent.py", "column_game.py", "directed.py")}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=hashes, tests=result.testsRun, passed=True), indent=2), file=stream)
