"""Exercise the command-line builder when the notebook and output are relative paths."""

import json
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

EXTRACT = Path(__file__).with_name("extract_runtime.py").resolve()


class ExtractionPaths(unittest.TestCase):
    def test_nested_relative_output_preserves_the_written_participant(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "out").mkdir()
            cell = "def step(): return 1\n"
            notebook = {"cells": [{"id": "agent", "source": ["%%writefile agent.py\n", cell]}]}
            data = json.dumps(notebook).encode()
            (root / "participant.ipynb").write_bytes(data)
            run = subprocess.run(
                [sys.executable, str(EXTRACT), "participant.ipynb", "out/runtime",
                 sha256(data).hexdigest()],
                cwd=root, capture_output=True, text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual((root / "out/runtime/agent.py").read_text(), cell)


if __name__ == "__main__":
    unittest.main()
