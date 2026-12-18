import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from notebook_build import build_native_helpers


class NotebookBuildTests(unittest.TestCase):
    def test_one_failure_keeps_the_installed_helper_and_the_successful_sibling(self):
        with tempfile.TemporaryDirectory() as folder:
            outputs = {str(Path(folder) / "good.so"): "a", str(Path(folder) / "bad.so"): "b"}
            old = Path(folder) / "bad.so"
            old.write_bytes(b"existing")

            def compile_source(command, *, input, **kwargs):
                from subprocess import CompletedProcess
                output = Path(command[command.index("-o") + 1])
                output.write_bytes(input.encode())
                return CompletedProcess(command, 1 if input == "b" else 0)

            with patch("notebook_build.shutil.which", return_value="/usr/bin/cc"), \
                 patch("notebook_build.subprocess.run", side_effect=compile_source):
                result = build_native_helpers(outputs)

            self.assertEqual(result, {str(Path(folder)/"good.so"): True, str(old): False})
            self.assertEqual(old.read_bytes(), b"existing")
            self.assertEqual((Path(folder)/"good.so").read_bytes(), b"a")
            self.assertEqual(sorted(os.listdir(folder)), ["bad.so", "good.so"])

    def test_no_compiler_leaves_every_optional_helper_unavailable(self):
        with patch("notebook_build.shutil.which", return_value=None), patch("notebook_build.subprocess.run") as run:
            self.assertEqual(build_native_helpers({"a.so": "a", "b.so": "b"}), {"a.so": False, "b.so": False})
            run.assert_not_called()
