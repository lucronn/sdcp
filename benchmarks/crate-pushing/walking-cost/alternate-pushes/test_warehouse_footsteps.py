"""A winning warehouse route may use extra pushes to save more walks."""
import unittest
from crate_puzzle import Board, PushSearch, walk


class WarehouseFootstepTests(unittest.TestCase):
    def setUp(self):
        rows = ("##########", "######.  #", "##### . ##", "###### $ #", "######   #",
                "## .  $  #", "#   $  $ #", "#  # .   #", "#####@   #", "##########")
        cells = {y * 12 + x: c for y, row in enumerate(rows) for x, c in enumerate(row) if c != "#"}
        self.board = Board(12, frozenset(cells), frozenset(p for p,c in cells.items() if c == "."),
                           frozenset(p for p,c in cells.items() if c == "$"), next(p for p,c in cells.items() if c == "@"))
        # A known complete 44-key route. Each entry is the crate cell and push direction.
        self.route = [(43, -1), (42, -12), (30, -12), (66, -12), (54, -12), (42, -12),
                      (76, -12), (64, -1), (79, 12), (91, -1), (90, -1)]

    def simulate(self, route):
        board = self.board
        player, boxes, keys = board.player, board.boxes, 0
        for box, delta in route:
            self.assertIn(delta, board.directions)
            self.assertIn(box, boxes)
            self.assertIn(box + delta, board.floor - boxes)
            paths = walk(board.floor, boxes, player, board.directions, distances=True)
            keys += paths[box - delta] + 1
            player, boxes = box, boxes - {box} | {box + delta}
        self.assertEqual(boxes, board.goals)
        return keys

    def test_more_pushes_can_mean_fewer_keys(self):
        self.assertEqual(self.simulate(self.route), 44)
        cheaper = PushSearch(self.board).fewer_footsteps(self.route)
        self.assertLess(self.simulate(cheaper), 44)
        self.assertGreater(len(cheaper), len(self.route))

    def test_zero_budget_and_ineligible_rooms_preserve_incumbent(self):
        self.assertIs(PushSearch(self.board).fewer_footsteps(self.route, budget=0), self.route)
        single = Board(7, frozenset(range(8,13)), frozenset({12}), frozenset({10}), 8)
        route = [(10, 1), (11, 1)]
        self.assertIs(PushSearch(single).fewer_footsteps(route), route)
