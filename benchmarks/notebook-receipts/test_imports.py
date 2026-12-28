"""Check notebook import isolation with small, disposable flat packages."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
BENCHMARKS = next((p for p in HERE.parents if (p / "submission-output").is_dir()),
                  HERE.parents[2] / "sdcp-progress/benchmarks")
sys.path.insert(0, str(HERE))
from check_imports import check


class ImportTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.modules = self.base / "modules"
        self.kit = self.base / "kit"
        self.modules.mkdir()
        self.kit.mkdir()

    def test_missing_root_and_export_despite_developer_copy(self):
        (self.modules / "agent.py").write_text(
            "def reply():\n"
            "    import practice_only as helper\n"
            "    from feedback import applied as accepted\n"
        )
        (self.modules / "feedback.py").write_text("other = 1\n")
        (self.base / "practice_only.py").write_text("applied = True\n")
        (self.base / "feedback.py").write_text("applied = True\n")
        with patch.dict(os.environ, PYTHONPATH=str(self.base)), patch.dict(sys.modules, {"feedback": os}):
            report = check(self.modules, self.kit, BENCHMARKS)
        problems = {(e["caller"], e["line"], e["dependency"], e["reason"]) for e in report["errors"]}
        self.assertEqual(problems, {
            ("agent.py", 2, "practice_only", "missing root"),
            ("agent.py", 3, "feedback.applied", "missing export"),
        })
        self.assertNotIn(str(self.base), json.dumps(report))

    def test_flat_and_package_imports(self):
        (self.modules / "grid_routes.py").write_text("settle_columns = 1\n")
        (self.modules / "clear_search.py").write_text(
            "if __package__:\n"
            "    from .grid_routes import settle_columns\n"
            "else:\n"
            "    from grid_routes import settle_columns\n"
            "def callback():\n"
            "    from collections import Counter\n"
        )
        report = check(self.modules, self.kit, BENCHMARKS)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["named_imports"], 1)
        self.assertEqual(report["stdlib_roots"], ["collections"])

    def test_unguarded_relative_import(self):
        (self.modules / "feedback.py").write_text("applied = True\n")
        (self.modules / "agent.py").write_text("from .feedback import applied\n")
        report = check(self.modules, self.kit, BENCHMARKS)
        self.assertEqual(report["errors"][0]["reason"], "relative import in flat module")

    def test_cli_preserves_both_deferred_failures(self):
        for name in ("odd_color.py", "ring_stack.py"):
            (self.modules / name).write_text("def decide():\n    from cave_excavation import applied\n")
        output = self.base / "report.json"
        result = subprocess.run(
            [sys.executable, "-I", "-B", HERE / "check_imports.py", self.modules, self.kit, BENCHMARKS, output],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        report = json.loads(output.read_bytes())
        self.assertEqual(report, json.loads(result.stdout))
        self.assertEqual([e["caller"] for e in report["errors"]], ["odd_color.py", "ring_stack.py"])
        self.assertEqual([e["dependency"] for e in report["errors"]], ["cave_excavation.applied"] * 2)


if __name__ == "__main__":
    unittest.main()
