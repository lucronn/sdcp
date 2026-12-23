import unittest

from hexagon import group_clearance, group_steering, steering


class LandingGroupTests(unittest.TestCase):
    def test_second_incoming_block_completes_a_group_across_the_seam(self):
        stacks = [[0], [], [], [], [], []]
        near = [(5, 0, 0), (6, 4, 0)]
        self.assertEqual(steering(stacks, 0, 0), 1)
        self.assertEqual(group_steering(stacks, near, 3), -1)
        self.assertEqual(group_clearance(stacks, [(0, 0), (4, 0)], -1), 3)
        self.assertEqual(stacks, [[0], [], [], [], [], []])

    def test_same_color_group_is_counted_once_and_separate_groups_both_count(self):
        stacks = [[], [5], [], [], [7], []]
        self.assertEqual(group_clearance(stacks, [(0, 5), (2, 5), (3, 7), (5, 7)], 0), 6)
        self.assertEqual(group_clearance([[] for _ in range(6)], [(0, 5), (1, 5), (2, 5)], 0), 3)

    def test_only_participating_arrivals_can_clear(self):
        stacks = [[2,2,2], [], [], [], [], []]
        self.assertEqual(group_clearance(stacks, [(3,5), (4,7)], 0), 0)

    def test_distant_or_ineffective_second_piece_retains_the_original_turn(self):
        stacks = [[0], [], [], [], [], []]
        for incoming in ([(5,0,0)], [(5,0,0),(9,4,0)], [(5,0,0),(6,4,7)]):
            self.assertEqual(group_steering(stacks, incoming, 3), steering(stacks,0,0))
