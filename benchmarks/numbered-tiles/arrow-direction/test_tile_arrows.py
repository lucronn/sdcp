import unittest
from types import SimpleNamespace

from PIL import Image
from agent import OrderedPuzzle, TileArrowDirection, UnfamiliarGame, ordered_input, ordered_rule


GOAL = "slide the tiles into numerical order with the hole in the lower right"
KEYS = "use the arrow keys to slide the pieces"
SKIP = ("skip", {})
OFFSETS = {"ArrowRight": 1, "ArrowLeft": -1, "ArrowDown": 3, "ArrowUp": -3}


def swapped(board, offset):
    blank = board.index(0)
    cell = blank + offset
    after = list(board)
    after[blank], after[cell] = after[cell], after[blank]
    return tuple(after)


class TileDirectionTests(unittest.TestCase):
    def test_read_the_documented_input(self):
        self.assertEqual(ordered_input(KEYS), "arrows")
        self.assertTrue(ordered_rule("move the gap with the arrow keys", GOAL))
        self.assertEqual(ordered_input("click a tile or use the arrow keys to move the gap"), "click")
        self.assertFalse(ordered_rule("use the arrow keys to move the cursor", GOAL))
        self.assertFalse(ordered_rule("use the arrow keys to slide the pieces", "merge matching numbers"))
        self.assertFalse(ordered_rule("do not use the arrow keys to slide the pieces", GOAL))

    def test_same_key_learns_either_convention(self):
        board = (1,2,3,4,0,5,7,8,6)
        for sense in (1, -1):
            reader = TileArrowDirection()
            tool, params = reader.calibrate(board, 3, 4)
            self.assertEqual(tool, "press_key")
            delta = OFFSETS[params["key"]]
            self.assertIsNone(reader.calibrate(swapped(board, sense * delta), 3, 8))
            self.assertEqual(reader.sense, sense)

    def test_corner_probes_identify_even_a_delayed_move(self):
        board = (1,2,0,4,5,3,7,8,6)
        for delayed in (True, False):
            reader = TileArrowDirection()
            first = OFFSETS[reader.calibrate(board, 3, 4)[1]["key"]]
            self.assertEqual(reader.calibrate(board, 3, 8), SKIP)
            second = OFFSETS[reader.calibrate(board, 3, 12)[1]["key"]]
            self.assertNotEqual(abs(first), abs(second))
            for frame in range(16, 100, 4):
                self.assertEqual(reader.calibrate(board, 3, frame), SKIP)
            self.assertIsNone(reader.sense)
            self.assertIsNone(reader.calibrate(swapped(board, first if delayed else -second), 3, 100))
            self.assertEqual(reader.sense, 1 if delayed else -1)

    def test_invalid_or_unrelated_change_cannot_set_direction(self):
        board = (1,2,3,4,0,5,7,8,6)
        reader = TileArrowDirection()
        reader.calibrate(board, 3, 4)
        after = list(swapped(board, reader.probes[0]))
        after[0], after[1] = after[1], after[0]
        self.assertEqual(reader.calibrate(tuple(after), 3, 8), SKIP)
        self.assertIsNone(reader.sense)
        self.assertEqual(reader.calibrate((1,2,3,4,5,6,7,8,0), 3, 12), SKIP)

    def test_unreadable_board_cannot_send_a_probe(self):
        puzzle = OrderedPuzzle(keyboard=True)
        obs = SimpleNamespace(frame=4, info={"width":300, "height":300}, last_action={})
        self.assertEqual(puzzle.decide(Image.new("RGB", (300,300)), obs), SKIP)
        self.assertIsNone(puzzle.arrows.before)

    def test_reconfiguring_the_game_discards_the_mapping(self):
        player = UnfamiliarGame()
        player.configure(KEYS, GOAL)
        player.ordered.arrows.sense = -1
        player.configure("click a tile to slide it into the hole", GOAL)
        self.assertIsNone(player.ordered.arrows)
        player.configure(KEYS, GOAL)
        self.assertIsNone(player.ordered.arrows.sense)
