"""Clock choices affect what we decode, including when the next dig finishes early."""
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

import agent
import jpeg_rows


class BoardClockTests(unittest.TestCase):
    def setUp(self):
        self.manager = agent.CaveManager()
        self.manager.active = True
        self.manager.core = (76, 92)

    def request(self, blocks, age, delivered=True, balances=(None, None, None)):
        target = (76 + blocks * 32, 92)
        frame = 240 + age
        order = agent.CaveOrder("dig", target, 12., 4, "hard", frame=240,
                                delivered=delivered, pointer_frame=frame - 4 if delivered else None)
        self.manager.order = order
        self.manager.last = -10.
        receipt = dict(tool="skip", ok=True, received_frame=frame - 3, run_frame=frame - 3, frame=frame)
        obs = SimpleNamespace(frame=frame, elapsed_s=frame/20, info=dict(width=960, height=540, grid_frames=4),
                              held={"pointer": list(target)}, last_action=receipt, image=b"current")
        with patch.object(agent, "cave_image") as picture, patch.object(self.manager, "read_balances", return_value=balances):
            self.assertEqual(self.manager.decide(obs), ("skip", {}))
            self.assertIs(self.manager.order, order)
        return picture.call_args.kwargs

    def test_adjacent_reads_the_same_bands_on_each_check(self):
        for age in (8, 16, 24, 32):
            with self.subTest(age=age):
                request = self.request(1, age)
                self.assertEqual(request["requested"], ((86, 99), (123, 139), (498, 526)))
                self.assertEqual(request["packed"], age == 16)

    def test_other_distances_keep_the_early_boundary(self):
        for blocks in (2, 3, 4, 5):
            self.assertEqual(self.request(blocks, 8)["packed"], blocks <= 3)

    def test_late_board_is_only_for_a_delivered_four_block_dig(self):
        for blocks, age, delivered in ((4,36,True), (4,40,False), (4,44,True), (3,40,True), (5,40,True)):
            self.assertTrue(self.request(blocks, age, delivered)["resource_first"])
        late = self.request(4, 40, balances=(7, 2, 4))
        self.assertFalse(late["resource_first"])
        self.assertTrue(late["packed"])
        self.assertEqual(late["survey_rows"], ((86, 99),))

    def test_unobserved_frame_uses_the_original_plan(self):
        order = agent.CaveOrder("dig", (108, 92), 1., frame=20, delivered=True)
        self.assertTrue(self.manager.prepare_dig_board(order, None, True))
        order.point = (204, 92)
        order.frame = None
        self.assertFalse(self.manager.prepare_dig_board(order, 40, False))

    def test_early_completion_can_still_obtain_every_block(self):
        picture = Image.new("RGB", (1600, 900), (80, 113, 129))
        picture.paste((31, 48, 78), (110, 160, 380, 230))
        stream = BytesIO()
        picture.save(stream, "JPEG", subsampling=2)
        jpeg = stream.getvalue()
        expected = agent.cave_tiles(agent.cave_image(jpeg, bands=True))
        for request in (self.request(1, 8), self.request(4, 40)):
            view = agent.cave_image(jpeg, **request)
            self.assertEqual(agent.cave_tiles(view), expected)
            with patch.object(jpeg_rows, "_decoder", return_value=None):
                fallback = agent.cave_image(jpeg, **request)
                self.assertEqual(agent.cave_tiles(fallback), expected)
