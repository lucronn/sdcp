from random import Random
import unittest

import agent


def expected(blocked, cell):
    width = agent.DUNGEON_WIDTH
    y, x = divmod(cell, width)
    moves, drifts, bumps = [], [], []
    for ny, nx, label in ((y-1,x,"ArrowUp"),(y+1,x,"ArrowDown"),(y,x-1,"ArrowLeft"),(y,x+1,"ArrowRight")):
        dest = ny * width + nx
        if not (ny >= 0 and 0 <= nx < width and 0 <= dest < len(blocked)):
            continue
        if blocked[dest] == 0:
            moves.append((dest,label))
            drifts.append(dest)
        elif blocked[dest] == 1:
            bumps.append((cell,label))
    return tuple(moves + bumps[:1]), tuple(drifts)


class FlowerRows(unittest.TestCase):
    def test_each_cell_including_partial_rows_matches_the_ordered_moves(self):
        rng = Random(20261220)
        for size in (1, 2, 29, 30, 31, 61, 599, 600):
            for _ in range(4):
                layout = tuple(rng.choice((0, 0, 1, 2)) for _ in range(size))
                walks = agent.FlowerWalks(layout)
                for cell in range(size):
                    self.assertEqual(walks.row(cell), expected(layout, cell))
                self.assertEqual(walks[:], list(walks))
                self.assertEqual(walks[-1], expected(layout, size-1)[0])
                with self.assertRaises(IndexError):
                    walks[size]

    def test_a_room_builds_one_shared_row_for_a_cell(self):
        layout = (0, 0, 2, 1)
        walks, _ = agent.flower_intercept_board(layout)
        self.assertTrue(all(entry is None for entry in walks.rows))
        first = walks[-2]
        self.assertIs(first, walks.row(2)[0])
        self.assertEqual(sum(x is not None for x in walks.rows), 1)
        changed, _ = agent.flower_intercept_board((0, 0, 2, 0))
        self.assertNotEqual(changed[2], first)
