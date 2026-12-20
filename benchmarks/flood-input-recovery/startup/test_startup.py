"""Run the real generated entry point and check ordering at the organizer interface."""

from contextlib import redirect_stdout
from io import StringIO
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

from build_submission import build_notebook


class ServerStartup(unittest.TestCase):
    def test_full_collection_between_load_and_run(self):
        calls = []

        class Server:
            def __init__(self):
                calls.append("loaded")

            def run(self):
                calls.append("run")

        module = ModuleType("kaggle_evaluation.gga.gga_inference_server")
        module.GGAInferenceServer = Server
        (cell,) = [c for c in build_notebook("")["cells"] if c["id"] == "server"]
        output = StringIO()

        def collect():
            calls.append("collect")
            return 17

        with (
            patch.dict(sys.modules, {module.__name__: module}),
            patch("gc.collect", collect),
            redirect_stdout(output),
        ):
            exec("".join(cell["source"]), {})
        self.assertEqual(calls, ["loaded", "collect", "run"])
        self.assertRegex(
            output.getvalue(),
            r"\[SDCP\] Startup collection reclaimed 17 objects in [\d.]+ ms",
        )


if __name__ == "__main__":
    unittest.main()
