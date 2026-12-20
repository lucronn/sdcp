from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load_runner(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = load_runner(HERE.parents[2] / "rehearse.py")
old = load_runner(HERE.parents[1] / "rehearse-20261219.py")


def options(root, roster):
    return SimpleNamespace(
        output=root,
        data=root / "official",
        browsers=root / "chromium",
        notebook=root / "player.ipynb",
        venv=root / "venv",
        public_roster=roster,
        game=None,
        minutes=None,
        gateway_disk_temp=False,
    )


class RehearsalOptionsTest(unittest.TestCase):
    def test_short_roster_sets_only_gateway_duration(self):
        root = Path('/example')
        mount = Path('/kaggle/input/competitions/generalist-gaming-agent')
        args = options(root, False)
        args.roster_minutes = 0.5
        for rerun in (False, True):
            cmd = runner.container(args, root / 'job', mount, rerun=rerun)
            self.assertNotIn('GGA_GAMES', cmd)
            self.assertNotIn('GGA_MINUTES', cmd)
        cmd = runner.container(args, root / 'job', mount, gateway=True, rerun=True)
        self.assertNotIn('GGA_GAMES', cmd)
        self.assertEqual(cmd[cmd.index('GGA_MINUTES') + 1], '0.5')

    def test_ordinary_save_race_and_roster_keep_their_commands(self):
        root = Path("/example")
        mount = Path("/kaggle/input/competitions/generalist-gaming-agent")
        for roster in (False, True):
            args = options(root, roster)
            for gateway, rerun in ((False, False), (False, True), (True, True)):
                params = dict(gateway=gateway, rerun=rerun)
                historical = old.container(args, root / "job", mount, **params)
                expected = [
                    runner.__file__ if arg == old.__file__ else arg
                    for arg in historical
                ]
                self.assertEqual(
                    runner.container(args, root / "job", mount, **params), expected
                )

    def test_game_and_disk_selection_affect_only_the_gateway(self):
        root = Path("/example")
        args = options(root, False)
        mount = Path("/kaggle/input/competitions/generalist-gaming-agent")
        args.game, args.minutes = "cavebots", 0.75
        normal = runner.container(args, root, mount, gateway=True)
        self.assertEqual(normal[normal.index("GGA_GAMES") + 1], "cavebots")
        self.assertEqual(normal[normal.index("GGA_MINUTES") + 1], "0.75")
        disk = runner.container(
            args, root, mount, gateway=True, gateway_tmp=root / "private"
        )
        spot = normal.index("--tmpfs")
        self.assertEqual(
            disk,
            normal[:spot]
            + ["--bind", str(root / "private"), "/tmp"]
            + normal[spot + 2 :],
        )
        self.assertEqual(
            runner.container(args, root, mount, gateway_tmp=root / "private"),
            runner.container(args, root, mount),
        )

    def test_disk_directory_is_private_and_removed_on_failure(self):
        from contextlib import nullcontext

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = options(root, True)
            args.gateway_disk_temp = True
            seen = []

            def fail_gateway(cmd, folder, timeout):
                if folder.name == "gateway":
                    scratch = Path(cmd[cmd.index("/tmp") - 1])
                    self.assertEqual(scratch.parent, root)
                    self.assertEqual(scratch.stat().st_mode & 0o777, 0o700)
                    self.assertNotIn("GGA_GAMES", cmd)
                    self.assertNotIn("GGA_MINUTES", cmd)
                    (scratch / "partial").write_text("temporary data")
                    seen.append(scratch)
                    raise RuntimeError("gateway stopped")

            with (
                patch.object(runner, "run_logged", fail_gateway),
                patch.object(runner, "participant", return_value=nullcontext()),
            ):
                with self.assertRaisesRegex(RuntimeError, "gateway stopped"):
                    runner.play(args)
            self.assertEqual(len(seen), 1)
            self.assertFalse(seen[0].exists())

    def test_bad_single_game_options_leave_the_output_absent(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "games.json").write_text('{"games":{"cavebots":{}}}')
            output = root / "new-run"
            paths = [root / "notebook", root, root / "venv", root / "browsers", output]
            for flags in (
                ["--roster-minutes", "0.5", "--game", "cavebots"],
                ["--roster-minutes", "0.5", "--minutes", "1"],
                ["--roster-minutes", "0.5", "--public-roster"],
                ["--roster-minutes", "nan"],
                ["--roster-minutes", "inf"],
                ["--roster-minutes", "-1"],
                ["--roster-minutes", "0"],
                ["--public-roster", "--game", "cavebots"],
                ["--minutes", "nan"],
                ["--minutes", "0"],
                ["--game", "unknown"],
            ):
                with self.subTest(flags=flags):
                    result = subprocess.run(
                        [sys.executable, runner.__file__, *flags, *paths],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
