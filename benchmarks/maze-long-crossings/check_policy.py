"""Check ordinary routing on the third-attempt picture against the frozen participant."""

import gzip
import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
runtime = Path(sys.argv.pop(1)).resolve()
ids = json.loads((HERE / "identity.json").read_bytes())
assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids["candidate_agent"]
sys.path.insert(0, str(runtime))
from agent import MazeRoomMemory

previous = HERE.parent / "maze-harvest-memory"
game = json.loads(gzip.decompress((previous / "april/run.json.gz").read_bytes()))
rows = {r["frame"]: r for r in game["turns"]}
case = json.loads((previous / "results.json").read_bytes())["april"]["third_attempt"]
FRAME, SOURCE = case["candidate_frame"], case["earlier_candidate_frame"]


def arrive(memory, frame, row, charge=0, prior=None, board=None):
    hud = dict(row.get("hud") or {})
    if hud:
        hud["battery"] += charge
    last = dict(row.get("previous") or {})
    for k in ("frame", "run_frame", "received_frame"):
        if k in last:
            last[k] += frame - row["frame"]
    last.update(prior or {})
    obs = SimpleNamespace(frame=frame, info={"grid_frames": 4}, last_action=last)
    cells = row.get("maze_tiles") or "" if board is None else board
    memory.observe(cells, hud, obs, ((5, 10), True), bool(cells))


def issued(memory, frame, row):
    memory.reserves.harvest.issued(
        frame, SimpleNamespace(tool=row["tool"], params=row["params"])
    )


class LongerCrossing(unittest.TestCase):
    def setUp(self):
        self.m = MazeRoomMemory()
        for f in range(4, FRAME + 1, 4):
            arrive(self.m, f, rows[f])
            if f < FRAME:
                issued(self.m, f, rows[f])
        self.h = self.m.reserves.harvest
        self.cells = rows[FRAME]["maze_tiles"]
        self.player, self.stairs = self.cells.index("@"), self.cells.index(">")
        self.charge = rows[FRAME]["hud"]["battery"]
        self.assertIsNone(self.m.reserves.target)

    def route(self, proposed="ArrowUp"):
        return self.m.reserves.route(
            self.cells, self.player, self.stairs, self.charge, proposed, {}
        )

    def test_normal_route_recovers_56_deliveries_and_35_charge(self):
        self.assertEqual(self.route(), "ArrowLeft")
        plan = list(self.h.replay)
        self.assertEqual((plan[0].frame, len(plan), plan[-1].charge), (SOURCE, 57, 35))
        delta = self.charge - rows[SOURCE]["hud"]["battery"]
        for n in range(56):
            old = SOURCE + 4 * n
            issued(self.m, FRAME + 4 * n, rows[old])
            arrive(self.m, FRAME + 4 * n + 4, rows[old + 4], delta)
        self.assertFalse(self.h.replay)
        self.assertEqual(
            (self.h.current.floor, self.h.current.charge, self.h.current.food),
            (7, 35, 10),
        )

    def test_keep_a_different_ordinary_move(self):
        self.assertIsNone(self.route("ArrowDown"))
        self.assertFalse(self.h.replay)

    def test_room_with_no_past_crossing(self):
        self.h.crossings.clear()
        self.assertIsNone(self.route())

    def test_adjacent_flower_preserves_ordinary_play(self):
        y = list(self.cells)
        target = next(
            i
            for i in [
                self.player - 30,
                self.player + 30,
                self.player - 1,
                self.player + 1,
            ]
            if y[i] == "."
        )
        y[target] = "f"
        self.assertIsNone(
            self.m.reserves.route(
                y, self.player, self.stairs, self.charge, "ArrowUp", {}
            )
        )
        self.assertFalse(self.h.replay)

    def test_changed_receipt_releases_active_route(self):
        self.assertEqual(self.route(), "ArrowLeft")
        issued(self.m, FRAME, rows[SOURCE])
        arrive(self.m, FRAME + 4, rows[SOURCE + 4], 9, prior={"dropped": True})
        self.assertFalse(self.h.replay)

    def test_changed_board_releases_active_route(self):
        self.assertEqual(self.route(), "ArrowLeft")
        issued(self.m, FRAME, rows[SOURCE])
        row = rows[SOURCE + 4]
        arrive(self.m, FRAME + 4, row, 9, board=row["maze_tiles"].replace("f", ".", 1))
        self.assertFalse(self.h.replay)


if __name__ == "__main__":
    unittest.main()
