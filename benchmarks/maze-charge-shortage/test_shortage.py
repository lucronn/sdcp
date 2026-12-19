"""Boundary checks for the frozen participant and its decisions on a previously selected game."""

import gzip
import json
from pathlib import Path
import sys
import unittest

from replay import participant, replay

runtime, controls = map(lambda x: Path(x).resolve(), sys.argv[1:3])
del sys.argv[1:3]
Room = participant(runtime)
from agent import PairChargeForecast, PairChargeSample, PairObservation

april = controls / "april-control-repeat/run.json.gz"


class ShortageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.choices = {r["frame"]: r for r in replay(Room, april)}

    def test_ordinary_surplus_and_shortage(self):
        high, low = (self.choices[f] for f in (5432, 8240))
        self.assertEqual(
            (high["forecast"], high["next_minimum"], high["alternative"]),
            (29, 21, None),
        )
        self.assertEqual(
            (low["forecast"], low["next_minimum"], low["alternative"]),
            (20, 21, "ArrowUp"),
        )
        self.assertEqual(low["earlier"], [5432, 5784])

    def test_receipt_gap_prevents_learning(self):
        marked = {r["frame"]: r for r in replay(Room, april, drop=3784, until=5432)}
        self.assertIsNone(marked[5432]["earlier"])
        self.assertIsNone(marked[5432]["alternative"])

    def test_right_turn_between_batteries(self):
        self.assertNotIn(5424, self.choices)

    def test_direct_transfer_against_every_starting_balance(self):
        start = PairObservation(4, 4, 1, 23, 4, "")
        sample = PairChargeSample((), start)
        charges = [23, 22, 21, 26, 26, 25, 24, 23, 22, 21, 20]
        for a, b in zip(charges, charges[1:]):
            sample.advance(b, b - a)
        witness = PairChargeForecast(
            4,
            44,
            charges[-1] - charges[0],
            1 - sample.lowest_change,
            sample.ceiling,
            10,
        )
        for bal in range(1, 51):
            actual = bal
            for a, b in zip(charges, charges[1:]):
                delta = b - a
                actual = min(49, actual + delta) if delta > 0 else actual + delta
                if actual <= 0:
                    actual = None
                    break
            self.assertEqual(witness.exit_charge(bal), actual)

    def test_minimum_boundary_and_ambiguous_pickup(self):
        with gzip.open(april) as f:
            rows = {r["frame"]: r for r in json.load(f)["turns"]}
        from types import SimpleNamespace

        r = rows[8240]
        board = r["maze_tiles"]
        mem = Room().pairs
        old = rows[8236]

        def point(row):
            h = row["hud"]
            return PairObservation(
                row["frame"],
                4,
                h["floor"],
                h["battery"],
                h["nutrients"],
                row["maze_tiles"],
            )

        mem.previous, mem.current = point(old), point(r)
        mem.previous_key = old["params"].get("key", "skip")
        key = r["params"]["key"]
        charge = r["hud"]["battery"]
        args = (board, board.index("@"), board.index(">"), charge, key)
        self.assertIsNone(mem.route(*args))
        ident = mem.offer
        self.assertIsNotNone(ident)
        for exit_charge, required, expected in ((21, 21, None), (20, 21, "ArrowUp")):
            mem.stop()
            mem.history[ident] = PairChargeForecast(
                4, 80, exit_charge - charge, 1, 50, required
            )
            self.assertEqual(mem.route(*args), expected)
        mem.stop()
        mem.current = point(r)._replace(charge=48)
        mem.offer = ident
        mem.issued(r["frame"], SimpleNamespace(tool="press_key", params={"key": key}))
        mem.observe(
            board,
            dict(r["hud"], battery=49),
            8244,
            4,
            dict(tool="press_key", run_frame=8241, received_frame=8242),
            True,
            True,
        )
        self.assertFalse(mem.samples)


if __name__ == "__main__":
    unittest.main()
