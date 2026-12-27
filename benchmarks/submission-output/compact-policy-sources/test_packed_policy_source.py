from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from notebook_imports import packed_source, python_cells


class PackedSourceTests(unittest.TestCase):
    def test_source_inspector_and_execution_on_a_repeat(self):
        data = "# keyboard choice π\r\nchoice = 'Right'\n".encode("utf-8")
        source = packed_source("example.py", data)
        cell = {"source":source.splitlines(keepends=True)}
        self.assertEqual(list(python_cells({"cells":[cell]})), [("example.py", data)])
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "example.py"
            for _ in range(2):
                subprocess.run([sys.executable, "-I", "-c", source], cwd=tmp, check=True,
                               stdout=subprocess.DEVNULL)
                self.assertEqual(out.read_bytes(), data)
                out.write_bytes(b"earlier output")

    def test_legacy_writefile_still_preserves_its_body(self):
        cell = {"source":["%%writefile example.py\n","direction = '↑'\n"]}
        self.assertEqual(dict(python_cells({"cells":[cell]}))["example.py"], "direction = '↑'\n".encode())

    def test_unexpected_packed_name_and_instructions_are_rejected_by_inspection(self):
        source = packed_source("example.py", b"x = 1\n")
        for filename, program in [("../moved.py",source),("moved.py",source),("example.py",source+"print(1)\n")]:
            with self.subTest(filename=filename,program_changed=program!=source):
                head, suffix = program.split("\n", 1)
                cell = {"source":head.replace("example.py",filename) + "\n" + suffix}
                with self.assertRaises(ValueError):
                    list(python_cells({"cells":[cell]}))
