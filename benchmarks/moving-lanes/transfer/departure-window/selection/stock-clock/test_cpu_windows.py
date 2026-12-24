import unittest

from cpu_windows import game_window


def sample(t, game="maze"):
    return {"t": t, "game": game, "cpu": {
        "player": {"container": "1"*64, "cgroup_inode": 1, "usec": t*10_000},
        "organizer": {"container": "2"*64, "cgroup_inode": 2, "usec": t*2_000_000},
    }}


class Windows(unittest.TestCase):
    def test_boundary_cpu_is_excluded(self):
        rows = [sample(0, None), sample(3), sample(6), sample(9), sample(12, "race")]
        result = game_window(rows, "maze", 6)
        self.assertEqual(result["mean_cores"], {"player": 0.01, "organizer": 2.0})
        self.assertEqual(result["cpu_s"], {"player": 0.06, "organizer": 12.0})

    def test_unavailable_windows_do_not_publish_cores(self):
        for problem in ("gap", "boundary_gap", "missing", "reset", "restart", "partial",
                        "same_cgroup", "interrupted", "previous_game"):
            with self.subTest(problem=problem):
                rows = [sample(0), sample(3), sample(6), sample(9)]
                if problem == "gap":
                    rows[-1]["t"] = 24
                elif problem == "boundary_gap":
                    rows.append(sample(20, None))
                elif problem == "missing":
                    del rows[1]["cpu"]["organizer"]
                elif problem == "reset":
                    rows[2]["cpu"]["player"]["usec"] = 0
                elif problem == "restart":
                    rows[2]["cpu"]["player"]["cgroup_inode"] = 9
                elif problem == "partial":
                    rows.pop()
                elif problem == "same_cgroup":
                    rows[1]["cpu"]["organizer"]["cgroup_inode"] = 1
                elif problem == "interrupted":
                    rows[1]["game"] = None
                else:
                    rows = [sample(0, "race")]
                result = game_window(rows, "maze", 9)
                self.assertTrue(result["problems"])
                self.assertIsNone(result["mean_cores"])


if __name__ == "__main__":
    unittest.main()
