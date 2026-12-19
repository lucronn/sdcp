"""Check the missing summary observed when the guest input connection expired."""

import asyncio
import json
import sys
import time
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from play_guest import finish_run  # noqa: E402


class InputLog(unittest.TestCase):
    def test_bad_cleanup_preserves_original_error_and_counters(self):
        client = SimpleNamespace(
            lease=True,
            release=AsyncMock(side_effect=ValueError("expired")),
            close=AsyncMock(side_effect=RuntimeError("device unavailable")),
        )
        original = {"stop": "interrupted", "error": "stale lease before pointer"}
        with TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            root = Path(directory)
            asyncio.run(finish_run(client, original, root, 14, 60, time.monotonic()))
            record = json.loads((root / "result.json").read_bytes())
        self.assertEqual(
            (record["error"], record["clicks"], record["observations"]),
            ("stale lease before pointer", 14, 60),
        )
        self.assertEqual(set(record["cleanup_errors"]), {"release", "close"})
        self.assertNotIn("release", record)

    def test_cleanup_failure_after_normal_play_fails_after_saving(self):
        client = SimpleNamespace(
            lease=False, close=AsyncMock(side_effect=OSError("disconnected"))
        )
        with TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            root = Path(directory)
            with self.assertRaisesRegex(RuntimeError, "Input cleanup failed"):
                asyncio.run(
                    finish_run(
                        client,
                        {"stop": "participant idle"},
                        root,
                        1,
                        8,
                        time.monotonic(),
                    )
                )
            result = json.loads((root / "result.json").read_bytes())
        self.assertEqual(result["clicks"], 1)
        self.assertIn("close", result["cleanup_errors"])
