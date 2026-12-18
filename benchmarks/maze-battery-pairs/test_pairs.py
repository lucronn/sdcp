"""Exercise the frozen participant against the selected notebook's uninterrupted April ledger."""

import gzip
import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace as Obj

HERE = Path(__file__).resolve().parent
runtime = Path(sys.argv.pop(1)).resolve()
both = "--both" in sys.argv
if both:
    sys.argv.remove("--both")
identity = (HERE / "both" if both else HERE) / "identity.json"
FORK = 5432 if both else 5424
TARGETS = (125, 124) if both else (124, 125)
SOURCE = 3472 if both else 3464
assert (
    sha256((runtime / "agent.py").read_bytes()).hexdigest()
    == json.loads(identity.read_bytes())["candidate_agent"]
)
sys.path.insert(0, str(runtime))
from agent import MazeRoomMemory

with gzip.open(HERE.parent / "maze-next-floor/april-control-repeat/run.json.gz") as f:
    rows = {r["frame"]: r for r in json.load(f)["turns"]}


def observe(m, r, *, bad=False):
    b = r.get("maze_tiles") or ""
    receipt = dict(r["previous"])
    if bad:
        receipt["dropped"] = True
    m.observe(
        b,
        r.get("hud"),
        Obj(frame=r["frame"], info={"grid_frames": 4}, last_action=receipt),
        None,
        bool(b),
    )


def move(m, b, charge, key):
    return m.pairs.route(b, b.index("@"), b.index(">"), charge, key)


def prepare(*, gap=None, fork=FORK):
    m = MazeRoomMemory()
    for f in range(4, fork + 1, 4):
        r = rows[f]
        observe(m, r, bad=f == gap)
        if f == fork:
            break
        b = r.get("maze_tiles")
        if b and r["tool"] == "press_key":
            result = move(m, b, r["hud"]["battery"], r["params"]["key"])
            if result is not None:
                raise AssertionError((f, result))
        m.pairs.issued(f, Obj(tool=r["tool"], params=r["params"]))
    return m


class BatteryTests(unittest.TestCase):
    def setUp(self):
        self.m = prepare()
        self.r = rows[FORK]
        self.b = self.r["maze_tiles"]
        self.c = self.r["hud"]["battery"]

    def start(self):
        return move(self.m, self.b, self.c, "ArrowRight")

    def test_live_entry_and_witness(self):
        self.assertEqual(self.start(), "ArrowUp")
        self.assertEqual(self.m.pairs.targets, TARGETS)
        self.assertEqual(self.m.pairs.history[self.m.pairs.offer], (SOURCE, 3824))

    def test_turn_that_swaps_the_nearer_battery(self):
        m = prepare(fork=5424)
        row = rows[5424]
        chosen = move(m, row["maze_tiles"], row["hud"]["battery"], "ArrowRight")
        self.assertEqual(chosen, None if both else "ArrowUp")
        if both:
            self.assertIsNone(m.pairs.offer)

    def test_gap_during_costly_crossing(self):
        self.m = prepare(gap=3784)
        self.assertIsNone(self.start())

    def test_prior_key_and_profitable_move(self):
        self.m.pairs.previous_key = "ArrowLeft"
        self.assertIsNone(self.start())
        self.m.pairs.previous_key = "skip"
        self.assertIsNone(move(self.m, self.b, self.c, "ArrowUp"))

    def test_missing_receipt_cancels_pursuit(self):
        self.assertEqual(self.start(), "ArrowUp")
        self.m.pairs.issued(FORK, Obj(tool="press_key", params={"key": "ArrowUp"}))
        observe(self.m, rows[FORK + 4], bad=True)
        self.assertFalse(self.m.pairs.targets)

    def test_unexpected_target_or_charge_cancels(self):
        self.assertEqual(self.start(), "ArrowUp")
        now = self.m.pairs.current
        self.m.pairs.reconcile(
            now._replace(board=now.board[:124] + "." + now.board[125:])
        )
        self.assertFalse(self.m.pairs.targets)
        self.assertEqual(self.start(), "ArrowUp")
        self.m.pairs.reconcile(now._replace(charge=now.charge - 2))
        self.assertFalse(self.m.pairs.targets)

    def test_recheck_before_both_pickups(self):
        self.assertEqual(self.start(), "ArrowUp")
        m = self.m.pairs
        now = m.current
        seen = []
        for _ in range(8):
            origin, dest, c, food, pickup = m.expected
            b = list(now.board)
            b[origin], b[dest] = ".", "@"
            now = now._replace(
                frame=now.frame + 8, board="".join(b), charge=c + (5 if pickup else -1)
            )
            m.current = now
            m.reconcile(now)
            if pickup:
                seen.append(dest)
            if not m.targets:
                break
            self.assertIsNotNone(move(self.m, now.board, now.charge, "ArrowRight"))
        self.assertEqual(seen, list(TARGETS))
        self.assertFalse(m.targets)


if __name__ == "__main__":
    unittest.main()
