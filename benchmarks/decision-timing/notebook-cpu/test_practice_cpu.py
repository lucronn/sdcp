import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from practice_cpu import notebook_cpu


class TestNotebookCPU(unittest.TestCase):
    def test_shared_does_not_consult_scheduler(self):
        with patch("practice_cpu.shutil.which", side_effect=AssertionError):
            with notebook_cpu(False) as prefix:
                self.assertEqual(prefix, [])

    def test_single_cpu_is_unavailable(self):
        with (
            patch("os.sched_getaffinity", return_value={4}, create=True),
            patch("os.sched_setaffinity", create=True) as set_mask,
            patch("practice_cpu.shutil.which", return_value="/usr/bin/taskset"),
        ):
            with self.assertRaisesRegex(RuntimeError, "two allowed"):
                with notebook_cpu(True):
                    self.fail("A one-CPU host cannot run the split")
            set_mask.assert_not_called()

    @unittest.skipUnless(hasattr(os, "sched_getaffinity"), "Linux affinity is required")
    def test_child_uses_other_cpu_and_exception_restores_the_mask(self):
        original = os.sched_getaffinity(0)
        if len(original) < 2:
            self.skipTest("Two allowed CPUs are required")
        with self.assertRaisesRegex(RuntimeError, "exercise cleanup"):
            with notebook_cpu(True) as prefix:
                self.assertEqual(os.sched_getaffinity(0), original - {max(original)})
                child = subprocess.check_output(
                    prefix
                    + [
                        sys.executable,
                        "-c",
                        "import os; print(*os.sched_getaffinity(0))",
                    ],
                    text=True,
                )
                self.assertEqual(child.strip(), str(max(original)))
                raise RuntimeError("exercise cleanup")
        self.assertEqual(os.sched_getaffinity(0), original)
