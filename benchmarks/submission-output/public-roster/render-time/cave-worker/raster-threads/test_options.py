"""Check the optional renderer environment against the normal rehearsal commands."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import raster_tasks

from prepare import prepare, WORKER

sys.path.insert(0, str(WORKER))
from test_rehearsal_options import load_runner, options, runner


class RendererCommands(unittest.TestCase):
    def test_gpu_process_with_rewritten_argv(self):
        with TemporaryDirectory() as temp:
            proc = Path(temp)
            for pid, args in enumerate((b"chrome\0--type=gpu-process\0",
                                        b"chrome --type=gpu-process --no-sandbox\0",
                                        b"chrome --type=gpu-process-helper\0"), start=10):
                folder = proc / str(pid)
                task = folder / "task" / str(pid)
                task.mkdir(parents=True)
                (task / "comm").write_text("CrGpuMain")
                (folder / "comm").write_text("CrGpuMain")
                (folder / "cmdline").write_bytes(args)
                (folder / "environ").write_bytes(b"LP_NUM_THREADS=2\0")
            with patch.object(raster_tasks, "Path", return_value=proc):
                processes = raster_tasks.observe()
            self.assertEqual(sorted(p["pid"] for p in processes), [10, 11])
            self.assertTrue(all(p["lp_num_threads"] == ["2"] for p in processes))

    def test_only_gateway_receives_the_setting(self):
        with TemporaryDirectory() as temp:
            work = Path(temp).resolve()
            prepare(work)
            study = load_runner(work / "rehearse.py")
            for roster in (False, True):
                args = options(work, roster)
                for mount in (Path("/kaggle/input/competitions/generalist-gaming-agent"),
                              Path("/kaggle/input/generalist-gaming-agent")):
                    for gateway, rerun in ((False, False), (False, True), (True, True)):
                        flags = dict(gateway=gateway, rerun=rerun)
                        ordinary = runner.container(args, work, mount, **flags)
                        expected = [study.__file__ if arg == runner.__file__ else arg for arg in ordinary]
                        args.raster_threads = None
                        self.assertEqual(study.container(args, work, mount, **flags), expected)
                        args.raster_threads = 2
                        actual = study.container(args, work, mount, **flags)
                        if gateway:
                            i = actual.index("LP_NUM_THREADS") - 1
                            self.assertEqual(actual[i:i + 3], ["--setenv", "LP_NUM_THREADS", "2"])
                            del actual[i:i + 3]
                            if roster:
                                self.assertNotIn("GGA_GAMES", actual)
                                self.assertNotIn("GGA_MINUTES", actual)
                        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
