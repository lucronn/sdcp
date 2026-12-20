"""Check the normal notebook build in an interpreter isolated from the source tree."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import notebook_imports


def resolve(notebook):
    with TemporaryDirectory() as temporary:
        stage = Path(temporary)
        for name, data in notebook_imports.python_cells(notebook):
            (stage / name).write_bytes(data)
        return subprocess.run(
            [sys.executable, "-I", notebook_imports.__file__, str(stage)],
            capture_output=True,
            text=True,
        )


class NotebookImports(unittest.TestCase):
    def test_current_notebook_resolves_named_imports(self):
        from build_submission import build_notebook

        agent = (
            Path(notebook_imports.__file__)
            .with_name("agent.py")
            .read_text(encoding="utf-8")
        )
        result = resolve(build_notebook(agent))
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertGreater(report["named_imports"], 0)
        self.assertEqual(report["missing"], [])

    def test_missing_method_local_export(self):
        notebook = {
            "cells": [
                {
                    "source": [
                        "%%writefile jpeg_rows.py\n",
                        "class AvailableReader: pass\n",
                    ]
                },
                {
                    "source": [
                        "%%writefile agent.py\n",
                        "class Player:\n",
                        "    def read(self):\n",
                        "        from jpeg_rows import AvailableReader, MazeBoardFilter\n",
                    ]
                },
            ]
        }
        result = resolve(notebook)
        self.assertEqual(result.returncode, 1, result.stderr or result.stdout)
        self.assertEqual(
            json.loads(result.stdout),
            {"named_imports": 2, "missing": ["jpeg_rows.MazeBoardFilter"]},
        )
