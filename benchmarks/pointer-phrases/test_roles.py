"""Check role direction, prohibition scope and explicit button usage in the packaged player."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys
import unittest


def bind(controls, goal):
    player = agent.UnfamiliarGame()
    player.configure(*agent.game_instructions(controls.lower(), goal.lower()))
    pointer = getattr(player, 'pointer_start', None)
    if not pointer or not pointer.controls:
        return None
    text = (pointer.controls, player.brief[1], agent.COLOR_NAME)
    return player.opening, requested_pair(*text) or target_colors(*text)


class PointerRoles(unittest.TestCase):
    drag = "Press Space to begin. Use the left mouse button to drag and drop."
    shoot = "Click to begin. Left click to shoot."
    object_goal = "Drag the red disc onto the purple box."
    target_goal = "Hit the moving red targets while avoiding the green ones."

    def test_all_ordered_color_pairs(self):
        for source, target in permutations(agent.HUES, 2):
            for command in (
                f"Move the {source} token to the {target} box by dragging it.",
                f"Onto the {target} box, drag the {source} token.",
                f"Grab the {source} token and drop it on the {target} box.",
                f"Drag the {source} token over to the {target} box.",
            ):
                self.assertEqual(bind(self.drag, command), (('press_key','Space'), (source, target)), command)
            for command in (
                f"Hit moving {source} targets while avoiding the {target} ones.",
                f"Try to shoot the {source} balls. Leave the {target} ones alone.",
                f"Ignore {target} balls. Go for the {source} balls as they move around.",
            ):
                self.assertEqual(bind(self.shoot, command), (('click', None), (source, target)), command)

    def test_unambiguous_first_gesture(self):
        for command in ("Tap the space bar first.", "First, press Space."):
            self.assertEqual(bind(command + " Hold the left mouse button to drag, release to drop.",
                                  self.object_goal), (('press_key','Space'), ('red','purple')))
        self.assertEqual(bind("Give the screen a click to begin. Fire with the left mouse button.",
                              self.target_goal), (('click',None), ('red','green')))

    def test_competing_roles(self):
        for goal in (
            "Drop the purple box or the red disc.",
            "Drag either the red disc or the purple box.",
            "Move the red disc around the purple box.",
            "Grab the red disc and place it on the red box.",
            "Drag the red disc onto the purple box. Reverse them.",
            "Drag the red disc via the blue square onto the purple box.",
        ):
            self.assertIsNone(bind(self.drag, goal), goal)

    def test_exclusion_requires_an_antecedent_and_distinct_color(self):
        for goal in (
            "Leave the green ones alone. Hit red targets.",
            "Shoot red balls and avoid the red ones.",
            "Avoid the green targets while dodging red enemies.",
            "Shoot red targets while avoiding green ones unless they flash.",
            "Hit red targets. Avoid green targets. Shoot green targets.",
            "Go for red targets or green targets.",
            "Never shoot blue targets. Leave red ones alone.",
        ):
            self.assertIsNone(bind(self.shoot, goal), goal)

    def test_conflicting_launch_or_action(self):
        for controls, goal in ((self.drag, self.object_goal), (self.shoot, self.target_goal)):
            for extra in ("Wait for a signal before starting.", "Never start the game.",
                          "Do not start.", "Press Enter to start.", "Start only if a bell rings.",
                          "Use the right mouse button instead.", "The start button is disabled."):
                self.assertIsNone(bind(controls + " " + extra, goal), extra)
            self.assertIsNone(bind(controls.replace("left","secondary").replace("Left","Secondary"), goal))

    def test_distinguish_a_prerequisite_from_the_next_step(self):
        self.assertIsNone(bind(self.drag + " Click to begin.", self.object_goal))
        self.assertIsNone(bind(self.drag.replace("begin.", "begin once the countdown ends."), self.object_goal))
        self.assertIsNone(bind(self.shoot.replace("begin.", "begin when the lamp is lit."), self.target_goal))
        self.assertIsNone(bind("After a signal, " + self.shoot, self.target_goal))
        self.assertEqual(bind("Once you've clicked to begin, left click to shoot.", self.target_goal),
                         (('click', None), ('red','green')))

    def test_narration_is_not_an_instruction(self):
        for opening in ("The host will click to start.", "A click would start the game.",
                        "Just watch. Click to start.", "Click to begin. No input allowed."):
            self.assertIsNone(bind(opening + " Left click to shoot.", self.target_goal), opening)

    def test_roles_survive_reordering_and_motion_modifiers(self):
        for source, target in permutations(agent.HUES, 2):
            for goal in (
                f"Could you move the {source} puck so it lands in the {target} box?",
                f"The {target} box is where you should put the {source} token.",
                f"The {source} token must be dropped onto the {target} box.",
            ):
                self.assertEqual(bind(self.drag, goal), (('press_key', 'Space'), (source, target)), goal)
            for goal in (
                f"Hit the {source} targets as they move without hitting the {target} ones.",
                f"The {source} targets should be hit. Steer clear of the {target} targets.",
            ):
                self.assertEqual(bind(self.shoot, goal), (('click', None), (source, target)), goal)

    def test_destination_as_a_goal(self):
        goal = "The yellow puck needs to end up on the violet box."
        self.assertIsNone(bind(self.drag, goal))
        self.assertEqual(bind(self.drag, goal.replace("violet", "pink")),
                         (('press_key', 'Space'), ('yellow','pink')))

    def test_multiple_hazards(self):
        goal = "Hit blue targets while avoiding green and purple targets."
        self.assertEqual(bind(self.shoot, goal), (('click', None), ('blue', ('green','purple'))))


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('build', type=Path)
    cli.add_argument('kit', type=Path)
    args = cli.parse_args()
    root = args.build.resolve() / 'modules'
    for name, pin in json.loads((root.parent / 'build.json').read_bytes())['files'].items():
        assert sha256((root / name).read_bytes()).hexdigest() == pin
    sys.path[:0] = [str(root), str(args.kit.resolve())]
    import agent
    from directed import requested_pair
    from targeting import target_colors
    assert Path(agent.__file__).parent == root
    unittest.main(argv=sys.argv[:1])
