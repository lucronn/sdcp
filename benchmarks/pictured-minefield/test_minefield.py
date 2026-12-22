from io import BytesIO
import itertools
from types import SimpleNamespace

from PIL import Image, ImageDraw
import unittest

from minefield import COVERED, UNREAD, adjacent, forced_squares, minefield_rules, Minefield


class MinefieldTests(unittest.TestCase):
    def test_bind_only_the_reveal_and_neighbor_count_rules(self):
        goal = "Each number shows the mines in adjacent cells."
        self.assertTrue(minefield_rules("Click to reveal a square.", goal))
        self.assertFalse(minefield_rules("Use the arrow keys.", goal))
        self.assertFalse(minefield_rules("Click to reveal a square.", "Match two cards."))

    def test_no_deductions_from_a_lone_ambiguous_number(self):
        self.assertEqual(forced_squares((1, COVERED, COVERED, COVERED), 2), (set(), set()))

    def test_inconsistent_count_withholds_moves(self):
        self.assertEqual(forced_squares((8, COVERED, UNREAD, 0), 2), (set(), set()))

    def test_opener_waits_for_grid_and_for_an_accepted_reveal(self):
        from agent import slide_number
        image = Image.new("RGB", (200, 180), "#bbb")
        pen = ImageDraw.Draw(image)
        for row in range(5):
            for col in range(6):
                x, y = 21+24*col, 18+24*row
                pen.rectangle((x,y,x+23,y+23), fill="#aaa")
                pen.rectangle((x,y,x+2,y+23), fill="#eee")
                pen.rectangle((x,y,x+23,y+2), fill="#eee")
                pen.rectangle((x+21,y+3,x+23,y+23), fill="#777")
                pen.rectangle((x+3,y+21,x+23,y+23), fill="#777")
        buf = BytesIO()
        image.save(buf, format="JPEG", quality=90)
        obs = SimpleNamespace(image=buf.getvalue(), info={"width":200,"height":180},
                              frame=4,last_action={})
        player = Minefield()
        self.assertEqual(player.decide(obs,slide_number)[0],"skip")
        obs.frame = 8
        self.assertEqual(player.decide(obs,slide_number), ("click",{"x":33,"y":30}))
        obs.frame = 12
        self.assertEqual(player.decide(obs,slide_number)[0],"skip")
        self.assertEqual(player.sent_frame,8)
        obs.last_action = {"tool":"click","ok":True,"run_frame":9}
        self.assertEqual(player.decide(obs,slide_number)[0],"skip")
        obs.frame = 16
        self.assertEqual(player.decide(obs,slide_number)[0],"skip")
        self.assertEqual(player.pending,0)

    def test_forced_outputs_hold_for_every_compatible_small_board(self):
        # On a 2x3 field, inspect every hidden arrangement for every view of
        # three visible squares. This catches unsound deductions across edges.
        width, height = 3, 2
        cells = set(range(6))
        for visible_tuple in itertools.combinations(cells, 3):
            visible = set(visible_tuple)
            hidden = sorted(cells - visible)
            possible = {}
            for flags in itertools.product((False, True), repeat=len(hidden)):
                mines = {i for i, flag in zip(hidden, flags) if flag}
                clues = tuple(len(adjacent(i, width, height) & mines) if i in visible
                              else COVERED for i in range(6))
                possible.setdefault(clues, []).append(mines)
            for clues, fields in possible.items():
                safe, mines = forced_squares(clues, width)
                for hazards in fields:
                    self.assertFalse(safe & hazards)
                    self.assertTrue(mines <= hazards)
                self.assertTrue(safe <= set(hidden))


if __name__ == "__main__":
    unittest.main()
