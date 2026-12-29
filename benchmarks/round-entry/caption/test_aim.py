"""Check consistent warnings, withheld shots and scheduled pixels on recorded observations."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock


class AimTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = AimCamera(args.lab)
        info = cls.camera.packets[0].info
        cls.controls, cls.goal = info["controls"], info["description"]
        launch, _, cls.control = cls.controls.partition(". ")
        cls.start = launch + ". "
        cls.objective, _, cls.warning = cls.goal.partition(". ")
        assert cls.warning == "Let the green lanterns float past."

    def shot(self, control, goal):
        reply = self.camera.first_change(self.start + control, goal)
        self.assertIsNotNone(reply)
        self.assertEqual(self.camera.verify_shot(reply), [20, 22])
        return reply

    def withheld(self, control, goal):
        # A qualified instruction may veto the launch itself.
        reply = self.camera.first_change(self.start + control, goal)
        if reply is not None:
            self.assertEqual(reply, dict(frame=4, tool="skip", params={}))

    def test_first_visible_hit(self):
        self.shot(self.control, self.goal)

    def test_same_prohibition_in_either_field_or_both(self):
        expected = self.shot(self.control, self.goal)
        command = self.control.partition(" and avoid")[0] + "."
        for control, goal in ((command, self.goal), (self.control, self.objective + "."),
                              (command + " " + self.warning, self.objective + "."),
                              (self.control, self.warning + " " + self.objective + "."),
                              (self.control + " Ignore green lanterns.", self.goal)):
            with self.subTest(control=control, goal=goal):
                self.assertEqual(self.shot(control, goal), expected)

    def test_multiple_types_of_passing_motion(self):
        expected = self.shot(self.control, self.goal)
        for phrase in ("go by", "pass by", "pass", "glide past", "drift past", "fly by", "slide past"):
            with self.subTest(phrase=phrase):
                self.assertEqual(self.shot(self.control, self.goal.replace("float past", phrase)), expected)

    def test_new_colors_and_nouns(self):
        command = "left-click each blue kite and avoid the orange ones"
        goal = "catch the flying blue kites for one point each. let the orange kites drift by"
        self.assertEqual(agent.shot_roles(command, goal),
                         ("left click to shoot", "hit moving blue targets. avoid orange targets."))
        for replacement in ("blue kites", "purple kites", "orange dots"):
            self.assertIsNone(agent.shot_roles(command, goal.replace("orange kites", replacement)))

    def test_explicit_gestures_across_fields(self):
        for command, goal in (
            ("Use the left mouse button to hit a target.",
             "The targets are on the move. Each red one you hit earns a point. Let green ones glide by."),
            ("Left-click a red target for a point.",
             "Try to hit as many drifting red targets as you can without touching a green one."),
            ("Follow the moving targets with the mouse and click the red ones with the primary button.",
             "A hit on green counts as a miss."),
            ("Use the left mouse button for each shot.",
             "Shoot as many red targets as you can while they move. Let the green targets go by."),
            ("Left-click the red targets as they cross the screen.",
             "Every red target you hit earns a point. Keep clear of the moving green ones."),
        ):
            with self.subTest(command=command, goal=goal):
                self.shot(command, goal)

    def test_repeated_prohibitions_require_agreement(self):
        for noun in ("lantern", "target"):
            control = self.control.replace("lantern", noun)
            goal = self.goal.replace("lantern", noun)
            for replacement in ("red " + noun + "s", "blue " + noun + "s", "green stars",
                                "green ones and red ones"):
                with self.subTest(noun=noun, replacement=replacement):
                    self.withheld(control, goal.replace("green " + noun + "s", replacement))

    def test_rewards_and_penalties_must_match(self):
        for rule in ("Each green hit earns a point.", "A red hit counts as a miss.",
                     "Green lanterns are worth one hit apiece.", "A hit on red counts as a miss.",
                     "Avoid blue lanterns.", "Click blue lanterns."):
            with self.subTest(rule=rule):
                self.withheld(self.control, self.goal + " " + rule)

    def test_conditions_and_extra_actions(self):
        for suffix in (" when lit.", " after the timer starts.", " unless marked.", " if they turn blue.",
                       " and shoot them.", ". Click a red lantern.", ". Hold the button down.",
                       ". Never click red lanterns.", ". Right-click green lanterns."):
            with self.subTest(suffix=suffix):
                self.withheld(self.control, self.goal.rstrip(".") + suffix)

    def test_uncolored_input_prohibitions_in_either_field(self):
        for rule in ("All input is prohibited.", "All actions are banned.", "Firing is prohibited.",
                     "All input is suspended.", "The referee prohibits firing.", "All input is blocked.",
                     "All play has been suspended.", "All activity has been halted.",
                     "The game bans any input.", "Firing has been disallowed."):
            with self.subTest(rule=rule):
                self.withheld(self.control, self.goal + " " + rule)
                self.withheld(self.control + " " + rule, self.goal)

    def test_motion_must_apply_to_the_selected_objects(self):
        for phrase in ("green", "moving green", "green moving"):
            with self.subTest(phrase=phrase):
                self.withheld(self.control, self.goal.replace("moving ", "").replace("green", phrase))
        self.withheld("Left-click the red targets.",
                      "Each red target you hit earns a point. Let the moving green targets drift by.")

    def test_no_gesture_or_unresolved_reference(self):
        for control in ("Avoid green lanterns.", "Move the pointer.", self.control.replace("Left", "Right"),
                        self.control.replace("Left", "Double"), "Never " + self.control):
            with self.subTest(control=control):
                self.withheld(control, self.goal)
        self.withheld("Use the left mouse button for each shot.",
                      "Moving red targets are worth one hit apiece. Avoid green targets.")
        self.withheld("Left-click the moving red target.",
                      "Each red target you hit earns a point. Avoid green targets.")

    def test_failed_or_missing_launch_and_motion_evidence(self):
        for fault in ("failed", "missing", "held", "stale", "incomplete", "static"):
            with self.subTest(fault=fault):
                packets = deepcopy(self.camera.packets[:4])
                current = packets[-1]
                if fault == "failed":
                    packets[1].last_action["ok"] = False
                elif fault == "missing":
                    packets[1].last_action = {}
                elif fault == "held":
                    current.held["buttons"] = ["left"]
                elif fault == "stale":
                    current.frames[-1] = (0, current.image)
                elif fault == "incomplete":
                    current.frames.pop()
                else:
                    current.frames = [(t, current.image) for t, _ in current.frames]
                self.assertIsNone(self.camera.first_change(self.controls, self.goal, packets))

    def test_replay_stops_on_any_changed_launch(self):
        # A different launch cannot inherit the original click's receipt.
        camera = AimCamera(args.lab)
        for tool, params in (("skip", {}), ("click", {"x": 320, "y": 240})):
            with self.subTest(tool=tool):
                camera.step = Mock(return_value=(tool, params))
                self.assertEqual(camera.first_change(self.controls, self.goal),
                                 dict(frame=4, tool=tool, params=params))
                camera.step.assert_called_once()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(Path(__file__).resolve().parent)]
    import agent
    from aim_transfer import AimCamera

    result = unittest.main(argv=["aim"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 13 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as out:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=passed), indent=2), file=out)
    if not passed:
        sys.exit(1)
