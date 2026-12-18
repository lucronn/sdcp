"""Exercise the actual participant using the decisions and receipts from its parent's April run."""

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

PARENT = HERE.parent / "maze-long-crossings"
case = next(
    x
    for x in json.loads((PARENT / "after-wait.json").read_bytes())
    if x["first_move_below_budget"]
)
FORK = case["first_move_below_budget"]["frame"]
SOURCE = case["earlier_finishes_from_same_picture"][0]["source_frame"]
events = json.loads((PARENT / "april/harvest.json").read_bytes())
starts = {e["frame"]: e for e in events if e["kind"] == "begin"}
rows = {
    r["frame"]: r
    for r in json.loads(gzip.decompress((PARENT / "april/run.json.gz").read_bytes()))[
        "turns"
    ]
}


def arrive(m, f, row, dc=0, dn=0, bad=False):
    hud = dict(row.get("hud") or {})
    if hud:
        hud["battery"] += dc
        hud["nutrients"] += dn
        hud["score"] = hud["floor"] * hud["nutrients"]
    receipt = dict(row.get("previous") or {})
    for k in ("frame", "run_frame", "received_frame"):
        if k in receipt:
            receipt[k] += f - row["frame"]
    if bad:
        receipt["dropped"] = True
    cells = row.get("maze_tiles") or ""
    obs = SimpleNamespace(frame=f, info={"grid_frames": 4}, last_action=receipt)
    m.observe(cells, hud, obs, ((5, 10), True), bool(cells))


def issue(m, f, row):
    m.reserves.harvest.issued(
        f, SimpleNamespace(tool=row["tool"], params=row["params"])
    )


class FinishTests(unittest.TestCase):
    def setUp(self):
        self.m = MazeRoomMemory()
        self.h = self.m.reserves.harvest
        for f in range(4, FORK + 1, 4):
            r = rows[f]
            arrive(self.m, f, r)
            if f in starts:
                self.assertEqual(
                    self.h.begin(r["maze_tiles"], starts[f]["budget"]),
                    starts[f]["plan"][0]["key"],
                )
            if f < FORK:
                issue(self.m, f, r)
        self.assertFalse(self.h.replay)
        self.assertTrue(self.h.finish)
        self.board = rows[FORK]["maze_tiles"]
        self.charge = rows[FORK]["hud"]["battery"]

    def move(self, key="ArrowLeft"):
        b = self.board
        return self.m.reserves.route(
            b, b.index("@"), b.index(">"), self.charge, key, {}
        )

    def test_two_down_arrows_from_ordinary_route_and_every_following_state(self):
        self.assertEqual(self.move(), "ArrowDown")
        plan = list(self.h.replay)
        self.assertEqual(
            [p.key for p in plan], ["ArrowDown", "skip", "ArrowDown", "skip", None]
        )
        self.assertEqual(plan[0].frame, SOURCE)
        for i in range(4):
            old = SOURCE + i * 4
            f = FORK + i * 4
            issue(self.m, f, rows[old])
            arrive(self.m, f + 4, rows[old + 4], -8, 1)
        self.assertFalse(self.h.replay)
        self.assertFalse(self.h.finish)
        self.assertEqual(
            (self.h.current.floor, self.h.current.charge, self.h.current.food),
            (9, 29, 13),
        )

    def test_keep_a_move_that_preserves_charge(self):
        self.move("ArrowDown")
        self.assertFalse(self.h.replay)

    def test_changed_preceding_input_or_counter_blocks_rejoin(self):
        orig = self.h.recent[-2]
        for wrong in (
            orig._replace(key="ArrowLeft"),
            orig._replace(charge=orig.charge - 1),
        ):
            self.h.recent[-2] = wrong
            self.assertIsNone(
                self.h.rejoin(
                    self.board,
                    self.board.index("@"),
                    self.board.index(">"),
                    self.charge,
                    "ArrowLeft",
                )
            )
            self.assertFalse(self.h.replay)

    def test_ambiguous_finish_does_not_start(self):
        self.h.finish = self.h.finish + self.h.finish
        self.move()
        self.assertFalse(self.h.replay)

    def test_delivery_gap_discards_dormant_finish(self):
        issue(self.m, FORK, rows[FORK])
        arrive(self.m, FORK + 4, rows[FORK + 4], bad=True)
        self.assertFalse(self.h.finish)
        self.assertFalse(self.h.replay)

    def test_new_nutrient_expires_dormant_finish(self):
        issue(self.m, FORK, rows[FORK])
        arrive(self.m, FORK + 4, rows[FORK + 4], dn=1)
        self.assertFalse(self.h.finish)
        self.assertFalse(self.h.replay)


if __name__ == "__main__":
    unittest.main()
