"""Exercise the extracted participant on the original floor-eight picture and uncertain cases."""

import gzip
import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
APRIL = HERE.parent / "maze-reserves/current-april"
runtime = Path(sys.argv.pop(1)).resolve()
identity = json.loads((HERE / "identity.json").read_bytes())
assert (
    sha256((runtime / "agent.py").read_bytes()).hexdigest()
    == identity["candidate_agent"]
)
sys.path[:0] = [str(runtime), str(HERE.parent / "maze-exits")]
from agent import MazeReserves, MazeRoomMemory
from maze_pixels import read_picture, stationary_exit_charge

turns = json.loads(gzip.decompress((APRIL / "run.json.gz").read_bytes()))["turns"]
rows = {row["frame"]: row for row in turns}


def opening(frame):
    row = rows[frame]
    return row["hud"]["floor"], row["maze_tiles"]


def picture(frame):
    row = rows[frame]
    path = APRIL / "route" / (row["image_sha256"] + ".jpg")
    assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
    cells, hud = read_picture(path)
    assert hud == row["hud"]
    assert cells.replace("f", ".") == row["maze_tiles"].replace("f", ".")
    return cells, hud


class PicturedReserveTests(unittest.TestCase):
    def setUp(self):
        self.current, self.next_room = opening(1220), opening(1396)
        self.cells, self.hud = picture(3708)
        self.r = MazeReserves()
        self.r.targets[self.r.opening_key(self.current)] = 43

    def route(self, charge=25):
        self.r.enter(opening(3456))
        return self.r.route(
            self.cells,
            self.cells.index("@"),
            self.cells.index(">"),
            charge,
            "ArrowLeft",
            {},
        )

    def test_learn_from_a_clean_transition_and_protect_the_next_floor(self):
        memory = MazeRoomMemory()
        for frame in range(4, 1400, 4):
            t = rows[frame]
            obs = SimpleNamespace(
                frame=frame, info={"grid_frames": 4}, last_action=t["previous"]
            )
            cells = t.get("maze_tiles") or ""
            memory.observe(cells, t.get("hud"), obs, ((5, 10), True), bool(cells))
        self.r.successors = memory.reserves.successors
        self.assertEqual(
            self.r.successors[self.r.opening_key(self.current)][0],
            self.r.opening_key(self.next_room),
        )
        next_cells, _ = picture(3824)
        for charge, affordable in ((20, False), (21, True)):
            self.assertEqual(
                stationary_exit_charge(next_cells.replace("f", "."), charge) >= 1,
                affordable,
            )
        self.assertIn(self.route(), ("ArrowRight", "ArrowUp"))
        self.assertEqual(self.r.next_minimum, 21)
        self.assertEqual(
            self.route(26), "ArrowLeft"
        )  # Can still arrive with exactly 21.
        self.assertEqual(
            self.route(23), "ArrowLeft"
        )  # Even the best static exit cannot deliver 21.
        self.r.reset_chain()
        self.assertIsNone(self.r.next_minimum)
        self.assertIsNone(self.r.target)

    def test_unknown_and_conflicting_successors_preserve_the_harvest(self):
        self.assertEqual(self.route(), "ArrowLeft")
        r = self.r
        r.complete_room(self.current, 0, None)
        r.complete_room(self.current, 0, (10, self.next_room[1]))
        r.complete_room(self.current, 0, (9, self.next_room[1].replace("@", ".")))
        self.assertFalse(r.successors)
        r.complete_room(self.current, 0, self.next_room)
        changed = self.next_room[1].replace("b", ".", 1)
        self.assertNotEqual(changed, self.next_room[1])
        r.complete_room(self.current, 0, (9, changed))
        r.complete_room(self.current, 0, self.next_room)
        self.assertEqual(self.route(), "ArrowLeft")
        self.assertIsNone(r.next_minimum)

    def test_adjacent_flower_and_bounded_memory(self):
        self.r.complete_room(self.current, 0, self.next_room)
        p = self.cells.index("@")
        self.assertEqual(self.cells[p - 1], ".")
        self.cells = self.cells[: p - 1] + "f" + self.cells[p:]
        self.assertEqual(self.route(), "ArrowLeft")
        for i in range(10, 112):
            self.r.complete_room((i, self.current[1]), 0, (i + 1, self.next_room[1]))
        self.assertEqual(len(self.r.successors), 96)
        self.assertNotIn(self.r.opening_key(self.current), self.r.successors)

    def test_broken_receipt_cannot_link_the_two_openings(self):
        memory = MazeRoomMemory()
        for frame in range(4, 1400, 4):
            t = rows[frame]
            prior = dict(t["previous"] or {})
            if frame == 1396:
                prior["dropped"] = True
            obs = SimpleNamespace(
                frame=frame, info={"grid_frames": 4}, last_action=prior
            )
            cells = t.get("maze_tiles") or ""
            memory.observe(cells, t.get("hud"), obs, ((5, 10), True), bool(cells))
        self.assertNotIn(self.r.opening_key(self.current), memory.reserves.successors)


if __name__ == "__main__":
    unittest.main()
