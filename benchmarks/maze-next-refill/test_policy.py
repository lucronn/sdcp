"""Check the two July decisions and conditions that must leave the ordinary key alone."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

runtime, official, archive = (Path(p).resolve() for p in sys.argv[1:])
sys.path[:0] = [str(runtime), str(official)]
from agent import MazeReserves, MazeRoomMemory

HERE = Path(__file__).resolve().parent
assert (
    sha256((runtime / "agent.py").read_bytes()).hexdigest()
    == json.loads((HERE / "identity.json").read_bytes())["candidate_agent"]
)
with gzip.open(archive / "maze-flower-response/july-control/run.json.gz") as source:
    ROWS = {r["frame"]: r for r in json.load(source)["turns"]}


class RefillTests(unittest.TestCase):
    def setUp(self):
        self.room = (8, ROWS[1116]["maze_tiles"])
        self.next_room = (9, ROWS[1276]["maze_tiles"])
        self.memory = MazeReserves()
        self.memory.complete_room(self.room, -11, self.next_room)
        self.memory.enter((8, ROWS[8912]["maze_tiles"]))
        self.memory.target = 1

    def route(self, frame, charge, memory=None):
        cells = list(ROWS[frame]["maze_tiles"])
        return (memory or self.memory).route(
            cells, cells.index("@"), cells.index(">"), charge, "ArrowUp", {}
        )

    def test_affordable_at_two_junctions(self):
        self.assertEqual(self.memory.next_price, 3)
        for frame, charge in ((8936, 13), (11176, 15)):
            self.assertEqual(self.route(frame, charge), "ArrowDown")
        self.assertEqual(self.route(11176, 16), "ArrowUp")

    def test_no_prior_visit_and_unaffordable_route(self):
        ordinary = MazeReserves()
        ordinary.target = 1
        self.assertEqual(self.route(8936, 13, ordinary), "ArrowUp")
        self.assertEqual(self.route(8936, 12), self.route(8936, 12, ordinary))

    def test_only_a_reachable_stationary_crossing_counts(self):
        self.assertEqual(MazeReserves.refill_price(self.next_room[1]), 3)
        self.assertIsNone(MazeReserves.refill_price(ROWS[9788]["maze_tiles"]))

    def test_changed_source_and_conflicting_successor(self):
        self.memory.enter((8, self.room[1].replace("f", ".", 1)))
        self.assertIsNone(self.memory.next_price)
        self.memory.complete_room(
            self.room, -11, (9, self.next_room[1].replace("#", ".", 1))
        )
        self.memory.complete_room(self.room, -11, self.next_room)
        self.memory.enter(self.room)
        self.assertIsNone(self.memory.next_price)

    def test_adjacent_food_survives_the_new_rule(self):
        cells = list(ROWS[11176]["maze_tiles"])
        player = cells.index("@")
        cells[player + 30] = "f"
        self.assertEqual(
            self.memory.route(cells, player, cells.index(">"), 15, "ArrowUp", {}),
            "ArrowDown",
        )

    def test_stale_acknowledgement_clears_the_active_price(self):
        reader = MazeRoomMemory()
        reader.reserves = self.memory
        reader.frame, reader.cadence, reader.floor, reader.last_hud_floor = 100, 4, 8, 8
        obs = SimpleNamespace(
            frame=104,
            info={"grid_frames": 4},
            last_action={
                "ok": True,
                "frame": 104,
                "run_frame": 100,
                "received_frame": 104,
            },
        )
        reader.observe(
            list(ROWS[8936]["maze_tiles"]),
            ROWS[8936]["hud"],
            obs,
            ((5, 10), True),
            True,
        )
        self.assertIsNone(reader.reserves.next_price)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
