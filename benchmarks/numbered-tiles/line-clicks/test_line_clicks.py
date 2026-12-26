import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
from agent import (OrderedPuzzle, coalesce_slides, line_outcomes, ordered_input, ordered_line_controls,
                   ordered_route, plan_line_clicks, short_click_finishes)


RULE = "a left-click with the mouse in the row or column containing the empty space will move as many tiles as necessary to move the space to the mouse pointer."


class LineClickTests(unittest.TestCase):
    def test_only_documented_pointer_lines_enable_distant_clicks(self):
        self.assertTrue(ordered_line_controls(RULE))
        self.assertEqual(ordered_input(RULE),"click")
        self.assertTrue(ordered_line_controls("tap a tile in the column or row of the gap to shift every intervening tile"))
        for brief in ("click a tile to slide it toward the hole", "use arrow keys to slide the pieces",
                      "click a tile in the same column or row as the blank", RULE+" only one tile can move",
                      "click to select a row or column. gravity moves all the tiles to fill the blank."):
            self.assertFalse(ordered_line_controls(brief),brief)

    def test_every_target_is_aligned_reversible_and_uses_its_whole_segment(self):
        for side in (3,4):
            goal = tuple(range(1,side**2))+(0,)
            for gap in range(len(goal)):
                raw = list(goal)
                raw[gap],raw[-1] = raw[-1],raw[gap]
                board = tuple(raw)
                outcomes = dict(line_outcomes(board,side))
                self.assertEqual(len(outcomes),2*(side-1))
                for end,after in outcomes.items():
                    self.assertEqual(after.index(0),end)
                    self.assertEqual(dict(line_outcomes(after,side))[gap],board)
                    delta=abs(end//side-gap//side)+abs(end%side-gap%side)
                    self.assertEqual(sum(x!=y for x,y in zip(after,board)),delta+1)

    def test_shortest_close_finishes_and_budget_fallback(self):
        goal = (1,2,3,4,5,6,7,8,0)
        board = (1,2,3,0,4,5,7,8,6)
        original = ordered_route(board,3)
        compressed = coalesce_slides(board,original)
        self.assertEqual(plan_line_clicks(board,3,compressed,0),compressed)
        self.assertEqual(short_click_finishes(3)[board][0],2)
        route = plan_line_clicks(board,3,compressed)
        self.assertEqual(route,(5,8))
        state = board
        for end in route:
            state = dict(line_outcomes(state,3))[end]
        self.assertEqual(state,goal)

    def test_shorten_even_a_legal_route_with_a_detour(self):
        board=(1,2,3,0,4,5,7,8,6)
        detour=(0,3,5,8)
        self.assertEqual(plan_line_clicks(board,3,detour),(5,8))

    def test_an_incomplete_shift_does_not_advance_the_plan(self):
        player = OrderedPuzzle(line_clicks=True)
        grid = ((25,75,125),(25,75,125))
        player.grid = grid
        first = (1,2,3,0,4,5,7,8,6)
        halfway = (1,2,3,4,0,5,7,8,6)
        moved = (1,2,3,4,5,0,7,8,6)
        image = Image.new("RGB",(150,150))
        obs = SimpleNamespace(info={"width":150,"height":150},last_action={},frame=4)
        with patch("agent.ordered_board",side_effect=[first,first,halfway,first,halfway,moved]):
            self.assertEqual(player.decide(image,obs),("click",{"x":125,"y":75}))
            for _ in range(4):
                self.assertEqual(player.decide(image,obs),("skip",{}))
            self.assertEqual(player.decide(image,obs),("click",{"x":125,"y":125}))
