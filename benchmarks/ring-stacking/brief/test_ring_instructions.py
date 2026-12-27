"""Protect setup requests that also describe the initial count or a move limit."""
from unittest import TestCase

from ring_stack import requested_count


class RingInstructionTests(TestCase):
    def test_only_the_target_sets_the_size(self):
        for brief, count in (
            ("The board starts with three rings. Use + to start with four rings.", 4),
            ("You begin with three disks, but set up 5 discs before playing.", 5),
            ("There are three rings. Click + until there are 5 rings.", 5),
            ("The board has three rings. Click + until the board has five rings.", 5),
            ("Increase from 3 to 5 rings.", 5),
            ("Raise the stack from three rings to six rings.", 6),
            ("Start with a FIVE-RING stack. The puzzle initially has 3 rings.", 5),
            ("Three disks are on the left peg. Select 4 disks.", 4),
            ("The board has 3 rings. Use 6 disks. Never lift two rings at once.", 6),
        ):
            with self.subTest(brief=brief):
                self.assertEqual(requested_count(brief), count)

    def test_move_limits_are_not_stack_sizes(self):
        for rule in ("Never lift two rings at once.", "Do not pick up two disks.",
                     "You cannot move two discs together.", "Never move more than 2 rings.",
                     "The board starts with three rings. Move one ring at a time."):
            with self.subTest(rule=rule):
                self.assertIsNone(requested_count(rule))
                self.assertEqual(requested_count("Start with four rings. " + rule), 4)

    def test_unresolved_choices_still_abstain(self):
        for phrase in ("Use four rings or five rings.", "Choose three or four rings.",
                       "Use a 12-ring stack.", "Set up thirteen disks."):
            with self.subTest(phrase=phrase):
                self.assertEqual(requested_count("The game starts with three rings. " + phrase), 0)

    def test_imperative_start_and_repeated_requests(self):
        self.assertEqual(requested_count("Start with six rings. Move all 6 rings."), 6)
        self.assertEqual(requested_count("Use the plus to start with\nFOUR discs."), 4)
        self.assertEqual(requested_count("Choose a 5-disk stack."), 5)
