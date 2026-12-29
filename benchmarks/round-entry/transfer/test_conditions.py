"""Check launch instructions against the ordinary camera and action interface."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


SHOT = "Left-click to shoot."
RANGE = "Hit red targets. Avoid the green targets."
TURN = "Click a column to drop a disc."
GOAL = "Line up four discs before the computer does."


class StartConditions(unittest.TestCase):
    def step(self, controls, goal, label="Press Enter to start", **picture):
        jpeg = scenarios["picture"](label, **picture)
        request = scenarios["obs"](controls=controls, goal=goal, image=jpeg)
        result = Agent().step(request, tools(640, 400))
        return result.tool, validate(result.tool, result.params, 640, 400)

    def test_settings_apply_to_initial_play(self):
        for setup in ("Leave the default options in place and hit Enter to play.",
                      "Press Return to start with the current defaults.",
                      "With the default settings, press Enter to begin the match.",
                      "Open the game by pressing Enter."):
            with self.subTest(setup=setup):
                self.assertEqual(self.step(setup + " " + TURN, GOAL), ENTER)

    def test_opponent_turn_is_after_my_drop(self):
        later = "Click a column to drop a disc, then wait for the computer to play."
        self.assertEqual(self.step(later, "Tap Enter to open play against the computer. " + GOAL), ENTER)

    def test_command_and_first_move(self):
        for launch in ("Press Enter to get the match underway.",
                       "Start a new board by tapping Return, then click a column.",
                       "A single tap of Return opens the round."):
            with self.subTest(launch=launch):
                self.assertEqual(self.step(TURN, GOAL + " " + launch), ENTER)

    def test_direction_belongs_to_symbol(self):
        for gesture in ("Tap the white, right-facing play symbol to start.",
                        "A click on the bright play triangle pointing right begins play.",
                        "To begin, left-click the rightward-pointing white play triangle.",
                        "Start by clicking the triangular Play icon facing right."):
            with self.subTest(gesture=gesture):
                tool, point = self.step(gesture + " " + SHOT, RANGE, "", buttons=[305])
                self.assertEqual(tool, "click")
                self.assertTrue(287 < point["x"] < 324 and 151 < point["y"] < 201)

    def test_opposite_symbol_or_action(self):
        for command in ("Click the white left-facing play triangle to start.",
                        "Right-click the white play triangle to begin.",
                        "Tap the white play triangle to open a preview.",
                        "Double-click the play triangle pointing right to start.",
                        "A click on the white play triangle opens the settings.",
                        "The white play triangle fires a shot."):
            with self.subTest(command=command):
                self.assertEqual(self.step(command + " " + SHOT, RANGE, "", buttons=[305]), SKIP)

    def test_timing_and_competing_assignments(self):
        for guard in ("Wait for the bell.", "Never hit Return.", "Only Space can open the game.",
                      "The round begins with Space.", "Press Space to get the game underway.",
                      "Do not use the Enter key.", "Wait until the other player is ready.",
                      "Do not start yet.", "The round cannot begin until the buzzer sounds.",
                      "Never use Return.", "Starting is disabled.", "Only start after the flag goes up."):
            with self.subTest(guard=guard):
                self.assertEqual(self.step("Tap Enter to begin. " + TURN, guard + " " + GOAL), SKIP)

    def test_no_key_for_other_purposes(self):
        for gesture in ("Press Enter to start the preview.", "Press Enter to open the rules.",
                        "Press Enter to open the next round.", "Tap Enter to begin the timer.",
                        "Press Enter to start a rematch.", "Hit Enter to open a new window.",
                        "Only after you see blue, press Enter to start a new board.",
                        "Enter opens play against the computer once permission arrives."):
            with self.subTest(gesture=gesture):
                self.assertEqual(self.step(gesture + " " + TURN, GOAL), SKIP)

    def test_automatic_motion_and_shared_jump(self):
        goal = "Run straight ahead automatically. Time your jumps to avoid the barriers."
        for gesture in ("Space starts the sprint and doubles as the jump key.",
                        "Use the space bar to set off. Tap Space again to jump.",
                        "Give Space a tap to get going. Use it to jump."):
            with self.subTest(gesture=gesture):
                self.assertEqual(self.step(gesture, goal, "Press Space to start"), SPACE)

    def test_control_timing_stays_with_the_key(self):
        for instruction in ("Don't start the run yet.", "Wait for the flag.",
                            "Space is disabled.", "Do not use the space bar.", "Only start on green."):
            with self.subTest(instruction=instruction):
                self.assertEqual(self.step("Press Space to start the run. Use Space to jump.",
                                           instruction + " You run automatically. Jump over obstacles.",
                                           "Press Space to start"), SKIP)

    def test_explain_gameplay_without_launching(self):
        controls = "To play, press and hold the left mouse button on the red ball. Drag it to the blue square."
        self.assertEqual(self.step(controls, "Drop the red ball in the blue square."), SKIP)
        self.assertEqual(self.step(controls, "Hit Enter to start. Drop the red ball in the blue square."), ENTER)


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    scenarios = run_path(str(Path(__file__).resolve().parents[1] / "test_entry.py"),
                         init_globals={"Observation": Observation})
    ENTER = "press_key", {"key": "Enter"}
    SPACE = "press_key", {"key": "Space"}
    SKIP = "skip", {}
    result = unittest.main(argv=["conditions"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((modules / "agent.py").read_bytes()).hexdigest()}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
