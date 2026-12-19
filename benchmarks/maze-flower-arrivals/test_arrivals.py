"""Exercise a genuine matched arrival and its unsupported variants in the frozen contestant."""

from collections import deque
import gzip
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from replay import participant, replay

runtime, parent = map(lambda s: Path(s).resolve(), sys.argv[1:3])
del sys.argv[1:3]
Room = participant(runtime)
april = parent / "april/run.json.gz"


class ArrivalTests(unittest.TestCase):
    def test_changed_room_geometry_cannot_teach_an_arrival(self):
        with gzip.open(april) as stream:
            game = json.load(stream)
        row = next(r for r in game["turns"] if r["frame"] == 1612)
        tiles = row["maze_tiles"]
        wall = tiles.index("#")
        row["maze_tiles"] = tiles[:wall] + "." + tiles[wall + 1 :]
        with TemporaryDirectory() as folder:
            altered = Path(folder) / "altered.json.gz"
            with gzip.open(altered, "wt", compresslevel=1) as stream:
                json.dump(game, stream)
            decisions, _ = replay(Room, altered, stop=8760)
        self.assertEqual(decisions, [])

    def test_two_completed_visits(self):
        decisions, memory = replay(Room, april, stop=8760)
        self.assertEqual(len(decisions), 1)
        d = decisions[0]
        self.assertEqual(
            (d["frame"], d["witnesses"], d["alternative"], d["neighbor"]),
            (8760, [1604, 6148], "ArrowRight", 368),
        )

    def test_incomplete_first_or_second_source_cannot_confirm(self):
        for missing in (1604, 1608, 1612, 6148, 6152, 6156, 8756, 8760):
            with self.subTest(frame=missing):
                decisions, _ = replay(Room, april, missing=missing, stop=8760)
                self.assertEqual(decisions, [])

    def test_ambiguous_or_same_visit(self):
        _, mem = replay(Room, april, stop=8760)
        tracker = mem.arrivals
        landing = tracker.landing
        ident = tracker.identity("ArrowUp")
        a, b = tracker.history[ident]
        for earlier, later in (
            (a, (a[0], b[1], b[2])),
            (a, (b[0], b[1], "ArrowDown")),
            (a, (b[0], b[1], None)),
        ):
            tracker.history[ident] = deque((earlier, later), maxlen=2)
            self.assertIsNone(tracker.route(landing.now.board, "ArrowUp", None))

    def test_missed_catch_must_still_leave_a_viable_exit(self):
        _, mem = replay(Room, april, stop=8760)
        arr = mem.arrivals
        self.assertEqual(arr.route(arr.landing.now.board, "ArrowUp", 29), "ArrowRight")
        self.assertIsNone(arr.route(arr.landing.now.board, "ArrowUp", 30))
        self.assertIsNone(arr.route(arr.landing.now.board, "ArrowRight", None))

    def test_changed_arrow_does_not_teach_its_own_forecast(self):
        _, mem = replay(Room, april, stop=8760)
        arr = mem.arrivals
        self.assertIsNotNone(arr.intercept)
        arr.issued(8760, "ArrowRight")
        self.assertIsNone(arr.pending)


if __name__ == "__main__":
    unittest.main()
