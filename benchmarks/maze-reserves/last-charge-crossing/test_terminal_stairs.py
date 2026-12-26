import unittest
from types import SimpleNamespace

from agent import MazeRoomMemory, TerminalMazeExit


def hallway(marks):
    cells = list("#" * 600)
    cells[303:323] = "." * 20
    for cell, mark in marks.items():
        cells[cell] = mark
    return "".join(cells)


SOURCE = hallway({308: "@", 309: ">", 316: "b"})
NEXT = hallway({304: "@", 313: "b", 318: ">"})
POLICY = ((5, 10), True)


def hud(floor, battery):
    return dict(floor=floor, nutrients=7, battery=battery, score=floor * 7)


def action(tool, key=None):
    return SimpleNamespace(tool=tool, params={"key": key} if key else {})


def packet(frame, tool, **amend):
    ack = dict(
        tool=tool, frame=frame, run_frame=frame - 3, received_frame=frame - 3, ok=True
    )
    ack.update(amend)
    return SimpleNamespace(
        frame=frame,
        elapsed_s=frame / 20,
        info=dict(width=1600, height=1000, fps=20, grid_frames=4),
        last_action=ack,
    )


class TerminalStairsTest(unittest.TestCase):
    def start(self, key="ArrowRight"):
        m = MazeRoomMemory()
        m.frame, m.cadence, m.floor, m.food = 100, 4, 5, 7
        m.visit = ((5, SOURCE), POLICY, 7, 8)
        m.issued(packet(100, "skip"), (SOURCE, hud(5, 1)), action("press_key", key))
        return m

    def observe(self, m, frame, tool, board, h, **amend):
        o = packet(frame, tool, **amend)
        m.observe(board, h, o, POLICY, TerminalMazeExit.valid_board(board))
        return o

    def waiting(self):
        m = self.start()
        o = self.observe(m, 104, "press_key", SOURCE, hud(5, 1))
        m.issued(o, (SOURCE, hud(5, 1)), action("skip"))
        return m

    def target(self, m):
        return m.reserves.targets.get((5, SOURCE))

    def test_two_terminal_pictures_price_the_next_station(self):
        m = self.waiting()
        o = self.observe(m, 108, "skip", NEXT, hud(6, 0))
        self.assertEqual(self.target(m), 1)
        m.issued(o, (NEXT, hud(6, 0)), action("press_key", "r"))
        after = NEXT[:320] + "#" + NEXT[321:]
        self.observe(m, 112, "press_key", after, hud(6, 0))
        self.assertEqual(self.target(m), 9)
        self.assertIsNone(m.terminal_exit)
        self.assertNotIn((6, NEXT), m.reserves.targets)

    def test_first_receipt_can_already_show_the_ascent(self):
        m = self.start()
        self.observe(m, 104, "press_key", NEXT, hud(6, 0))
        self.assertEqual(self.target(m), 1)

    def test_unsettled_corridor_or_new_marker_keeps_the_proven_minimum(self):
        for board in (
            NEXT[:307] + "#" + NEXT[308:],
            hallway({304: "@", 314: "b", 318: ">"}),
        ):
            with self.subTest(board=board):
                m = self.waiting()
                o = self.observe(m, 108, "skip", NEXT, hud(6, 0))
                m.issued(o, (NEXT, hud(6, 0)), action("press_key", "r"))
                self.observe(m, 112, "press_key", board, hud(6, 0))
                self.assertEqual(self.target(m), 1)

    def test_opposite_arrow_late_receipt_or_wrong_score_cannot_train(self):
        cases = [
            (self.start("ArrowLeft"), 104, "press_key", NEXT, hud(6, 0), {}),
            (self.start(), 108, "press_key", NEXT, hud(6, 0), {}),
            (self.waiting(), 108, "press_key", NEXT, hud(6, 0), {}),
            (self.waiting(), 108, "skip", NEXT, hud(6, 0), {"run_frame": 104}),
            (self.waiting(), 108, "skip", NEXT, hud(6, 0), {"replaced": True}),
            (self.waiting(), 108, "skip", SOURCE, hud(6, 0), {}),
            (self.waiting(), 108, "skip", NEXT, dict(hud(6, 0), score=35), {}),
        ]
        for m, frame, tool, board, reading, ack in cases:
            self.observe(m, frame, tool, board, reading, **ack)
            self.assertIsNone(self.target(m))
            self.assertIsNone(m.terminal_exit)

    def test_intervening_arrow_or_changed_source_ends_pending_move(self):
        m = self.start()
        self.observe(m, 104, "press_key", NEXT, hud(5, 1))
        self.assertIsNone(m.terminal_exit)
        m = self.start()
        o = self.observe(m, 104, "press_key", SOURCE, hud(5, 1))
        m.issued(o, (SOURCE, hud(5, 1)), action("press_key", "ArrowRight"))
        self.observe(m, 108, "press_key", NEXT, hud(6, 0))
        self.assertIsNone(self.target(m))

    def test_stairs_need_one_more_point_to_leave_the_next_floor_alive(self):
        board = hallway({305: "@", 308: ">", 318: "b"})
        self.assertEqual(TerminalMazeExit.station_cost(board, board), 4)
