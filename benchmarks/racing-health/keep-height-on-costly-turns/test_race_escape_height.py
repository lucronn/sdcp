import unittest
from types import SimpleNamespace
from PIL import Image
import agent


class SideContactTimeTest(unittest.TestCase):
    def setUp(self):
        self.mask = Image.new('L', (256, 256))
        self.player = (100, 100, .8)
        self.obs = SimpleNamespace(info={'grid_frames': 2}, frame=20, program=[])

    def clear(self, plan=(2, 0), speed=6):
        return agent.racing_side_contacts(self.mask, self.player, self.obs, speed, plan)[0]

    def test_no_contact_allows_the_whole_program(self):
        self.assertEqual(self.clear(), 2)

    def test_contact_can_begin_on_either_tick(self):
        self.mask.putpixel((115, 68), 255)
        self.assertEqual(self.clear(), 1)
        self.mask.putpixel((97, 82), 255)
        self.assertEqual(self.clear(), 0)

    def test_already_committed_keys_move_the_footprint(self):
        self.mask.putpixel((115, 82), 255)
        self.obs.program = [dict(start_frame=20, end_frame=21, keys=['ArrowLeft'])]
        self.assertEqual(self.clear(), 2)

    def test_later_body_contact_disqualifies_an_earlier_graze(self):
        self.mask.putpixel((115, 82), 255)
        self.mask.putpixel((106, 68), 255)
        self.assertEqual(self.clear(), -1)

    def test_straight_alternative_can_avoid_a_lateral_contact(self):
        self.mask.putpixel((115, 82), 255)
        self.assertEqual(self.clear((2, 0)), 0)
        self.assertEqual(self.clear((0, 0)), 2)

    def test_unchanged_time_does_not_buy_a_tick(self):
        self.mask.putpixel((115, 82), 255)
        self.assertEqual(self.clear((2, 0)), self.clear((2, 3)))

    def test_no_evidence_is_distinct_from_four_clear_ticks(self):
        for plan, speed in ((None, 6), ([], 6), ((2,), 6), ((2, 0), 0), ((2, 0), float('nan'))):
            self.assertEqual(self.clear(plan, speed), -1)

class RacingTurnOrderTest(unittest.TestCase):
    def test_idle_vertical_and_repeated_side_ticks_preserve_a_turn(self):
        self.assertEqual(agent.racing_turn_order([0, 2, 3, 2, 4, 1, 0, 1]), [2, 1])
        self.assertEqual(agent.racing_turn_order([0, 3, 4]), [])

    def test_dropped_added_and_reversed_turns_remain_distinct(self):
        release = agent.racing_turn_order([0, 2, 2, 1])
        for wider in ([2, 2, 0, 4], [1, 3, 2, 0], [2, 1, 0, 2], [4, 3, 0, 3]):
            self.assertNotEqual(release, agent.racing_turn_order(wider))


class RacingScoredTicksTest(unittest.TestCase):
    def test_one_extra_lateral_tick_leaves_the_stripe(self):
        self.assertEqual(agent.racing_scored_ticks(128, [0, 3, 2, 3], 127.5), 4)
        self.assertEqual(agent.racing_scored_ticks(128, [0, 3, 2, 2], 127.5), 3)

    def test_delaying_the_return_can_keep_all_four_ticks(self):
        self.assertEqual(agent.racing_scored_ticks(128, [2, 0, 1, 0], 127.5), 4)
        self.assertEqual(agent.racing_scored_ticks(128, [2, 0, 0, 1], 127.5), 4)

    def test_inclusive_edge_and_road_boundary(self):
        self.assertEqual(agent.racing_scored_ticks(8, [1, 2, 2], 15), 3)
        self.assertEqual(agent.racing_scored_ticks(247, [2, 1, 1], 240), 3)
        self.assertEqual(agent.racing_scored_ticks(247, [], 240), 0)


class SustainedSideContactTest(unittest.TestCase):
    def trace(self, edges, body=()):
        mask = Image.new('L', (256, 256))
        for x, offsets in ((137, edges), (128, body)):
            for offset in offsets:
                mask.putpixel((x, 240 - 25 * (5 + offset)), 255)
        obs = SimpleNamespace(info={'grid_frames': 4}, frame=20, program=[])
        return agent.racing_side_contacts(mask, (128, 240, 1), obs, 25, [0] * 4)

    def test_consecutive_touches_can_end_the_program(self):
        self.assertEqual(self.trace((2, 3)), (2, True))
        self.assertEqual(self.trace((0, 1)), (0, True))

    def test_gap_breaks_the_contact(self):
        self.assertEqual(self.trace((0, 2)), (0, False))
        self.assertEqual(self.trace((3,)), (3, False))
        self.assertEqual(self.trace(()), (4, False))

    def test_late_body_contact_overrides_a_sustained_side_touch(self):
        self.assertEqual(self.trace((0, 1), (3,)), (-1, False))

    def test_sacrificing_points_requires_a_completely_clear_escape(self):
        args = (128, 127.5, [0, 0, 2, 0], [0, 2, 2, 3])
        self.assertTrue(agent.keep_wider_racing_turn(*args, True, 4))
        self.assertFalse(agent.keep_wider_racing_turn(*args, False, 4))
        self.assertFalse(agent.keep_wider_racing_turn(*args, True, 3))

    def test_equal_scored_time_keeps_the_original_wider_choice(self):
        self.assertTrue(agent.keep_wider_racing_turn(128, 127.5, [2, 0, 1, 0], [2, 0, 0, 1], False, 4))

    def test_clear_but_lower_turn_must_preserve_points(self):
        keep = agent.keep_wider_racing_turn
        # Leave a stripe centered at 127.5 with two right presses, adding one down press.
        self.assertFalse(keep(128, 127.5, (0, 0, 2, 0), (4, 0, 2, 2), True, 4))
        # Both programs stay inside this stripe, so their vertical difference does not veto the turn.
        self.assertTrue(keep(128, 127.5, (0, 0, 2, 0), (4, 0, 2, 0), True, 4))

    def test_vertical_cost_is_relative_to_the_ordinary_turn(self):
        self.assertTrue(agent.keep_wider_racing_turn(128, 127.5, (4, 0, 2, 0), (4, 0, 2, 2), True, 4))
        self.assertFalse(agent.keep_wider_racing_turn(128, 127.5, (3, 0, 2, 0), (0, 0, 2, 2), True, 4))
