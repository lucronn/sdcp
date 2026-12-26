from dataclasses import replace
from types import SimpleNamespace
from unittest import TestCase

from crate_puzzle import Board, PicturedDirections


class PicturedDirectionTest(TestCase):
    def setUp(self):
        self.board = Board(10, frozenset(range(11, 70)), frozenset({50}), frozenset({45}), 34)
        self.reader = PicturedDirections()
        self.reader.observe(self.board, self.obs(4))

    def obs(self, frame, **overrides):
        receipt = dict(frame=frame, ok=True, tool="press_key", run_frame=frame-2, received_frame=frame-1)
        receipt.update(overrides)
        return SimpleNamespace(frame=frame, info={"grid_frames":4}, last_action=receipt)

    def test_opposite_walk_changes_only_the_evidenced_axis(self):
        self.assertEqual(self.reader.press(self.board, 4, 2), 2)
        after = replace(self.board, player=35)
        self.reader.observe(after, self.obs(8))
        self.assertEqual(self.reader.press(after, 8, 0), 2)
        self.assertEqual(self.reader.press(after, 8, 1), 1)

    def test_two_unchanged_pictures_allow_only_one_opposite_probe(self):
        for frame, expected in [(4, 0),(8, 0),(12, 2),(16, 0),(20, 0)]:
            self.assertEqual(self.reader.press(self.board, frame, 0), expected)
            self.reader.observe(self.board, self.obs(frame+4))
            self.assertEqual(self.reader.flipped, [False,False])

    def test_no_probe_into_an_unplanned_crate(self):
        board = replace(self.board, boxes=frozenset({33}))
        for frame in range(4, 24, 4):
            self.assertEqual(self.reader.press(board, frame, 0), 0)
            self.reader.observe(board, self.obs(frame+4))

    def test_gap_invalid_receipts_and_cross_axis_moves_never_calibrate(self):
        for outcome, reply in [(33,self.obs(12)), (33,self.obs(8,ok=False)),
                               (33,self.obs(8,dropped=True)), (33,self.obs(8,replaced=True)),
                               (33,self.obs(8,run_frame=4)), (44,self.obs(8)), (32,self.obs(8))]:
            self.reader.press(self.board,4,0)
            self.reader.observe(replace(self.board,player=outcome),reply)
            self.assertEqual(self.reader.flipped,[False,False])

    def test_changed_crates_and_unrelated_target_changes_are_rejected(self):
        for after in [replace(self.board,player=33,boxes=frozenset({55})),
                      replace(self.board,player=33,goals=frozenset({42}))]:
            self.reader.press(self.board,4,0)
            self.reader.observe(after,self.obs(8))
            self.assertEqual(self.reader.flipped,[False,False])

    def test_verified_push_and_room_reset(self):
        board = replace(self.board,boxes=frozenset({33}))
        self.reader.press(board,4,0)
        self.reader.observe(replace(board,player=33,boxes=frozenset({32})),self.obs(8))
        self.assertEqual(self.reader.flipped,[True,False])
        self.reader.observe(None,self.obs(12))
        self.assertEqual(self.reader.flipped,[False,False])
