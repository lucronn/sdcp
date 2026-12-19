"""Recognize the process-title form emitted by the live Chromium renderer."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from run_pairs import snapshot


class TestLiveRenderer(unittest.TestCase):
    def test_renderer_found_with_normal_argv_and_rewritten_title(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "notebook").mkdir()
            (root / "notebook/listening.json").write_text(
                json.dumps({"pid": 102, "notebook_sha256": "sample"})
            )
            for pid, name in (
                (101, "python"),
                (102, "python"),
                (103, "chrome-headless-shell"),
                (104, "chrome-headless-shell"),
            ):
                proc = root / "proc" / str(pid)
                proc.mkdir(parents=True)
                (proc / "exe").symlink_to(name)
                (proc / "cmdline").write_bytes(
                    name.encode() + b"\0--type=gpu-process\0"
                )
            for cmd in (
                b"chrome-headless-shell\0--type=renderer\0",
                b"chrome-headless-shell --type=renderer --flag\0\0",
            ):
                (root / "proc/103/cmdline").write_bytes(cmd)
                with (
                    patch("run_pairs.Path", side_effect=lambda p: root / p.lstrip("/")),
                    patch("run_pairs.descendants", return_value=[101, 102, 103, 104]),
                    patch(
                        "run_pairs.kernel_masks", side_effect=lambda pids: list(pids)
                    ),
                ):
                    data = snapshot(101, root)
                self.assertEqual(data["renderer_processes"], 1)
                self.assertEqual(data["thread_masks"]["renderer"], [103])
