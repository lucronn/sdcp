import unittest
from types import SimpleNamespace

from PIL import Image
from agent import brushed_racing_mark, keep_wider_racing_turn, racing_side_contacts


class RacingObstacleWidthTests(unittest.TestCase):
    orange = (118, 157, 126, 173)
    contacts = [(125, 170, 126, 173), (125, 165, 126, 173)]
    programs = (128, 127.5, (0, 2, 0, 0), (2, 2, 3, 3), True, 4)

    def test_only_a_subcar_width_brush_declines_the_costly_turn(self):
        for width in (8, 15, 16, 18):
            with self.subTest(width=width):
                box = (126 - width, 157, 126, 173)
                self.assertEqual(keep_wider_racing_turn(*self.programs, health=.83,
                                 touches=self.contacts, marks=[box]), width >= 16)

    def test_low_health_and_half_interval_use_the_selected_decision(self):
        for fill in (0, .38, .5):
            self.assertTrue(keep_wider_racing_turn(*self.programs, health=fill,
                            touches=self.contacts, marks=[self.orange]))
        self.assertTrue(keep_wider_racing_turn(128, 127.5, (0, 0, 2, 0), (0, 2, 2, 3), True, 4,
                        health=.9, touches=self.contacts, marks=[self.orange]))

    def test_missing_ambiguous_unrelated_or_clipped_evidence_is_insufficient(self):
        for touches, boxes in (
            (self.contacts, []), (self.contacts[:1], [self.orange]),
            (self.contacts, [self.orange, (125, 164, 135, 177)]),
            (self.contacts, [(124, 162, 126, 168)]),
            ([(0, 30, 1, 32)] * 2, [(0, 25, 9, 37)]),
            ([(125, 166, 126, 168), (112, 131, 113, 134)], [self.orange, (107, 126, 115, 141)]),
        ):
            with self.subTest(touches=touches, boxes=boxes):
                self.assertIsNone(brushed_racing_mark(touches, boxes))

    def test_current_core_can_support_a_one_pixel_color_fringe(self):
        self.assertEqual(brushed_racing_mark([(126, 168, 127, 171)] * 2, [self.orange]), self.orange)
        self.assertIsNone(brushed_racing_mark([(127, 168, 128, 171)] * 2, [self.orange]))

    def test_real_projected_contacts_share_the_thresholded_object(self):
        mask = Image.new("L", (256, 256))
        mask.paste(255, self.orange)
        touches = []
        obs = SimpleNamespace(frame=100, info={"grid_frames": 4}, program=[])
        self.assertEqual(racing_side_contacts(mask, (128, 214, .83), obs, 6, [0, 2, 0, 0], touches),
                         (1, True))
        self.assertEqual(len(touches), 3)
        self.assertEqual(brushed_racing_mark(touches, [self.orange]), self.orange)
