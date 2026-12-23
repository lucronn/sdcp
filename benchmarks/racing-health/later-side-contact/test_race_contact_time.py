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
        return agent.side_clear_ticks(self.mask, self.player, self.obs, speed, plan)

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
