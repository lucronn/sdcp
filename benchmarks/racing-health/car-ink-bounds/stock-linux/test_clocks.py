import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from clock_budget import game_budget
from observe import process_role
from run_first import run
from summarize_cpu import game_window


class StockClocks(unittest.TestCase):
    def test_repeat_leaves_first_receipts_intact(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "first-start.json").write_text("first")
            (root / "stage.json").write_text("original")
            with patch("run_first.ROOT", root), patch("run_first.subprocess.run") as launch:
                with self.assertRaises(FileExistsError):
                    run({"observer": "new"})
                launch.assert_not_called()
            self.assertEqual((root / "stage.json").read_text(), "original")

    def test_stock_deadline_leaves_time_for_loading_and_stopping(self):
        render = dict(wall_s=840, load_s=15.5, game_s=568.85, episode_wall_s=794.5)
        clock = game_budget(render, 600)
        self.assertEqual(clock["available_play_s"], 794.5)
        self.assertEqual(clock["unused_play_s"], 0)
        self.assertEqual(clock["required_speedup_pct"], 5.48)
        self.assertIsNone(game_budget({**render, "game_s": 0}, 600)["required_speedup_pct"])
        self.assertFalse(game_budget({}, 600)["timing_available"])

    def test_chromium_child_roles_with_native_argv_and_linux_process_titles(self):
        exe = b"/opt/chrome-linux/headless_shell"
        for name, expected in ((b"renderer", "renderer"), (b"gpu-process", "gpu_process")):
            arguments = [exe, b"--type=" + name, b"--user-data-dir=/tmp/game"]
            for cmdline in (b"\0".join(arguments), b" ".join(arguments)):
                with self.subTest(cmdline=cmdline), patch("observe.Path.read_bytes", return_value=cmdline+b"\0"):
                    self.assertEqual(process_role(1), expected)

    def test_missing_intervals_and_unseen_processes_do_not_qualify(self):
        def sample(t):
            return dict(t=t, game="race" if 3 <= t <= 63 else None, observer_cpu_s=t/100,
                        roles={"participant":1, "renderer":1, "gpu_process":1}, process_ticks={"renderer":300},
                        cpu_ticks=[100*t, 0, 0, 500*t, 0, 0, 0, 0], memory_available_kib=4096,
                        pressure_some_us={"cpu":t*1000})
        samples = [sample(t) for t in range(0, 67, 3)]
        complete = game_window(samples, [60.0], "race", 100)
        self.assertTrue(complete["qualified"])
        self.assertEqual(complete["process_mean_cores"]["renderer"], 1.0)
        self.assertEqual(complete["guest_busy_cores"], 1.0)
        self.assertEqual(complete["pressure_some_pct"]["cpu"], 0.1)
        gapped = game_window(samples[:5] + samples[9:], [60.0], "race", 100)
        self.assertFalse(gapped["qualified"])
        self.assertEqual(gapped["largest_gap_s"], 15)
        for row in samples:
            row["roles"].pop("gpu_process")
        self.assertFalse(game_window(samples, [60.0], "race", 100)["qualified"])
        self.assertFalse(game_window(samples, [], "absent", 100)["qualified"])


if __name__ == "__main__":
    unittest.main()
