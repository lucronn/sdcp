"""Exercise the actual extracted participant against the earlier floor-five visit."""

import gzip
import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
RUNTIME = Path(sys.argv.pop(1)).resolve()
IDS = json.loads((HERE / "identity.json").read_bytes())
assert sha256((RUNTIME / "agent.py").read_bytes()).hexdigest() == IDS["candidate_agent"]
sys.path.insert(0, str(RUNTIME))
from agent import MazeRoomMemory

APRIL = HERE.parent / "maze-reserves/current-april"
RUN = json.loads(gzip.decompress((APRIL / "run.json.gz").read_bytes()))
ROWS = {t["frame"]: t for t in RUN["turns"]}


def arrive(
    memory, row, frame=None, resource_shift=(0, 0), board=None, override_receipt=None
):
    f = row["frame"] if frame is None else frame
    receipt = dict(row["previous"] or {})
    for k in ("frame", "run_frame", "received_frame"):
        if k in receipt:
            receipt[k] += f - row["frame"]
    receipt.update(override_receipt or {})
    hud = dict(row.get("hud") or {})
    if hud:
        hud["battery"] += resource_shift[0]
        hud["nutrients"] += resource_shift[1]
        hud["score"] = hud["floor"] * hud["nutrients"]
    cells = (row.get("maze_tiles") or "") if board is None else board
    obs = SimpleNamespace(frame=f, info={"grid_frames": 4}, last_action=receipt)
    memory.observe(cells, hud, obs, ((5, 10), True), bool(cells))


def issue(memory, f, row):
    memory.reserves.harvest.issued(
        f, SimpleNamespace(tool=row["tool"], params=row["params"])
    )


class HarvestChecks(unittest.TestCase):
    def setUp(self):
        self.memory = MazeRoomMemory()
        for f in range(4, 3017, 4):
            t = ROWS[f]
            arrive(self.memory, t)
            if f != 3016:
                issue(self.memory, f, t)
        self.h = self.memory.reserves.harvest
        self.board = ROWS[3016]["maze_tiles"]

    def test_prior_board_supplies_the_whole_shifted_harvest(self):
        self.assertEqual(self.h.begin(self.board, 10), "ArrowRight")
        self.assertEqual([p.frame for p in self.h.replay], list(range(816, 865, 4)))
        for old in range(816, 864, 4):
            t = ROWS[old]
            self.assertEqual(self.h.replay[0].key, t["params"].get("key", "skip"))
            issue(self.memory, old + 2200, t)
            arrive(self.memory, ROWS[old + 4], old + 2204, (-8, 1))
        self.assertFalse(self.h.replay)
        self.assertEqual(
            (self.h.current.floor, self.h.current.charge, self.h.current.food),
            (6, 17, 7),
        )

    def test_static_exit_can_be_better_and_low_charge_can_be_unusable(self):
        self.assertIsNone(self.h.begin(self.board, 17))
        self.h.current = self.h.current._replace(charge=3)
        self.assertIsNone(self.h.begin(self.board, 0))
        self.h.current = self.h.current._replace(charge=44)
        self.assertIsNone(self.h.begin(self.board, 8))

    def test_changed_flower_or_preceding_control_prevents_start(self):
        self.assertIsNone(self.h.begin(self.board.replace("f", ".", 1), 10))
        prev = self.h.recent[-1]
        self.h.recent[-1] = prev._replace(key="ArrowRight")
        self.assertIsNone(self.h.begin(self.board, 10))

    def test_wrong_tool_or_late_receipt_breaks_replay(self):
        for change in (
            {"tool": "skip"},
            {"dropped": True},
            {"notice": "late"},
            {"received_frame": 4000},
        ):
            with self.subTest(change=change):
                self.setUp()
                self.assertEqual(self.h.begin(self.board, 10), "ArrowRight")
                issue(self.memory, 3016, ROWS[816])
                arrive(self.memory, ROWS[820], 3020, (-8, 1), override_receipt=change)
                self.assertFalse(self.h.replay)
                self.assertFalse(self.h.recent)

    def test_changed_picture_or_charge_can_cancel_on_a_skip(self):
        for board, shift in (
            (self.board.replace("f", ".", 1), (-8, 1)),
            (None, (-9, 1)),
        ):
            with self.subTest(shift=shift):
                self.setUp()
                self.assertEqual(self.h.begin(self.board, 10), "ArrowRight")
                issue(self.memory, 3016, ROWS[816])
                arrive(self.memory, ROWS[820], 3020, shift, board=board)
                self.assertFalse(self.h.replay)

    def test_different_returned_action_cancels_before_the_following_frame(self):
        self.assertEqual(self.h.begin(self.board, 10), "ArrowRight")
        issue(self.memory, 3016, ROWS[3016])
        self.assertFalse(self.h.replay)


if __name__ == "__main__":
    unittest.main()
