"""Read complete start instructions through the player's two-field brief reader."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


TURN = "Click a column to place a disc."
LINE = "Get four discs in a row."
FIRE = "Left-click to shoot."
HIT = "Hit the red targets. Avoid green targets."
SPACE = ("press_key", "Space")
ENTER = ("press_key", "Enter")
TRIANGLE = ("click", None)


def parse(controls, description):
    return agent.entry_brief(*agent.game_instructions(controls.lower(), description.lower()))


class LaunchLanguage(unittest.TestCase):
    def check_both_fields(self, launch, expected, play=TURN, objective=LINE):
        for fields in ((launch + " " + play, objective), (play, objective + " " + launch)):
            with self.subTest(fields=fields):
                result = parse(*fields)
                self.assertTrue(result and result[2])
                controls, goal, (opening, _) = result
                self.assertEqual(opening, expected)
                self.assertIn(play.lower().rstrip("."), controls)
                self.assertIn(objective.lower().rstrip("."), goal)

    def test_key_before_purpose(self):
        self.check_both_fields("Tap the space-bar once to launch the expedition.", SPACE)
        self.check_both_fields("Press Return to begin the contest.", ENTER)

    def test_purpose_before_key(self):
        self.check_both_fields("To start, hit the Return key once.", ENTER)
        self.check_both_fields("Start the challenge by tapping Space.", SPACE)
        self.check_both_fields("To begin the session, press Enter one time.", ENTER)

    def test_key_as_subject(self):
        self.check_both_fields("A single press of Return begins the match.", ENTER)
        self.check_both_fields("A tap on the space bar launches the contest.", SPACE)
        self.check_both_fields("A tap on Space begins.", SPACE)

    def test_default_options_and_turn_instruction(self):
        self.check_both_fields("Press Enter to start with the default options.", ENTER,
                               "To play a turn, click the column where a disc should land.")

    def test_symbol_and_label_are_distinct(self):
        for command in ("Left-click the white play triangle once to begin the session.",
                        "Launch the challenge by clicking on the play triangle.",
                        "To begin, click the triangular play icon."):
            self.check_both_fields(command, TRIANGLE, FIRE, HIT)
        self.check_both_fields("Click the Play button to begin.", ("click", "play"), FIRE, HIT)
        self.check_both_fields("Click the white play triangle to launch.", TRIANGLE, FIRE,
                               "Hit red targets. Do not hit green targets.")

    def test_shared_jump(self):
        for launch in ("Space starts the course and makes the skater hop on later presses.",
                       "Press Space to begin the dash and jump."):
            for fields in ((launch, "The skater runs downhill. Leap over rocks."),
                           ("The skater runs downhill. Leap over rocks.", launch)):
                with self.subTest(fields=fields):
                    result = parse(*fields)
                    self.assertTrue(result and result[2])
                    self.assertEqual(result[2][0], SPACE)
                    self.assertRegex(result[0], r"space to (?:jump|hop)")

    def check_no_start(self, controls, goal):
        result = parse(controls, goal)
        self.assertFalse(result and result[2])

    def test_conflicting_and_restricted_inputs(self):
        for extra in ("Only Space can begin the contest.", "Start the match by pressing Space.",
                      "Click the white play triangle to start.", "Do not press Enter.",
                      "Wait until the light turns green."):
            with self.subTest(extra=extra):
                self.check_no_start("Press Enter to start. " + TURN, extra + " " + LINE)
        for follow in ("click the Play button", "hit Space first", "tap Space to begin"):
            with self.subTest(follow=follow):
                self.check_no_start(f"Press Enter to start, then {follow}. " + TURN, LINE)

    def test_alternate_gestures_and_targets(self):
        for gesture in ("Right-click", "Middle-click", "Double-click", "Hold", "Do not click"):
            with self.subTest(gesture=gesture):
                self.check_no_start(FIRE, f"{gesture} the white play triangle to begin. " + HIT)
        for obj in ("red triangle", "red play triangle", "triangular target", "white triangle",
                    "play triangle or the Start button", "play triangles"):
            with self.subTest(obj=obj):
                self.check_no_start(f"Click the {obj} to start. " + FIRE, HIT)

    def test_pending_and_future_launches(self):
        for command in ("To begin, press Enter once the gate opens.", "To begin, tap Space twice.",
                        "Start the game by tapping Enter after the horn.", "Press Enter to restart.",
                        "Never tap Space to launch the contest.", "Press Enter to start the next game.",
                        "Only when ready, click the play triangle to begin.", "Tap Enter or Space to begin."):
            with self.subTest(command=command):
                self.check_no_start(command + " " + TURN, LINE)

    def test_gameplay_is_not_a_launch(self):
        for command in ("Press Space to start the jump.", "Space starts the timer.",
                        "Click the play triangle to change modes.", "Click a square to start a move.",
                        "Press Enter to start the countdown.", "Press Space to shoot.",
                        "Tap Enter to start the attack.", "Space starts the scoring."):
            with self.subTest(command=command):
                self.check_no_start(command + " " + FIRE, HIT)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent

    assert Path(agent.__file__).resolve() == args.modules / "agent.py"
    result = unittest.main(argv=["language"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    hashes = {name: sha256((args.modules / name).read_bytes()).hexdigest()
              for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=hashes, tests=result.testsRun, passed=True), indent=2), file=stream)
