import unittest
from types import SimpleNamespace

from agent import MazeReserves, MazeRoomMemory


def picture(row):
    return ("#" * 30 + "#" + row + "#").ljust(600, "#")


class EntryWallTests(unittest.TestCase):
    def setUp(self):
        self.reserve = MazeReserves()
        self.base = picture("@...b.>")
        self.known = picture("@#..b.>")
        self.reserve.targets = {(9, self.base): 15, (9, self.known): 23}
        self.reserve.enter((9, self.base))

    def test_two_positions_and_full_terrain_are_required(self):
        self.reserve.confirm_wall(self.known)
        self.reserve.confirm_wall(self.known)
        self.assertEqual(self.reserve.target, 15)
        self.reserve.confirm_wall(picture(".#@.b.>"))
        self.assertEqual(self.reserve.target, 23)
        self.reserve.confirm_wall(picture(".#@#b.>"))
        self.assertEqual(self.reserve.target, 15)

    def test_ambiguous_or_distinct_openings_keep_the_original(self):
        for extra in (picture("@.#.b.>"), picture("@..#b.>")):
            self.reserve.targets[(9, extra)] = 21
            self.reserve.enter((9, self.base))
            self.assertIsNone(self.reserve.wall_match)
            del self.reserve.targets[(9, extra)]
        self.reserve.enter((10, self.base))
        self.assertIsNone(self.reserve.wall_match)
        self.reserve.enter((9, picture("@f..b.>")))
        self.assertIsNone(self.reserve.wall_match)

    def test_weaker_or_moved_pickup_is_not_used(self):
        self.reserve.targets[(9, self.known)] = 14
        self.reserve.enter((9, self.base))
        self.assertIsNone(self.reserve.wall_match)
        del self.reserve.targets[(9, self.known)]
        self.reserve.targets[(9, picture("@#...b>"))] = 25
        self.reserve.enter((9, self.base))
        self.assertIsNone(self.reserve.wall_match)

    def test_bad_delivery_or_incomplete_read_cancels_confirmation(self):
        for gap in ("late", "hud", "board", "unknown"):
            m = MazeRoomMemory()
            m.reserves.targets = self.reserve.targets.copy()
            for frame, floor, board in [
                (4, 8, self.base),
                (8, 9, self.base),
                (12, 9, self.known),
                (16, 9, self.known),
                (20, 9, picture(".#@.b.>")),
            ]:
                hud = dict(floor=floor, battery=20, nutrients=2, score=floor * 2)
                receipt = dict(frame=frame, ok=True)
                visible = True
                if frame == 16:
                    if gap == "late":
                        receipt["notice"] = "late"
                    if gap == "hud":
                        del hud["battery"]
                    if gap == "board":
                        visible = False
                    if gap == "unknown":
                        board = board.replace("b", "?")
                obs = SimpleNamespace(
                    frame=frame, info={"grid_frames": 4}, last_action=receipt
                )
                m.observe(board, hud, obs, ((5, 10), True), visible)
            self.assertNotEqual(m.reserves.target, 23, gap)
