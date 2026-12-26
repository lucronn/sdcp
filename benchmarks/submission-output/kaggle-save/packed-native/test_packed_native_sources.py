"""Check the compiler inputs and the size of the serialized Kaggle request."""
import ast
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import unittest

from build_submission import build_notebook, native_build_cell


class PackedNativeSources(unittest.TestCase):
    def test_build_cell_delivers_original_source_files(self):
        captured = {}

        def capture(sources):
            captured.update(sources)
            return dict.fromkeys(sources, True)

        program = ast.parse(native_build_cell())
        program.body = [
            node for node in program.body
            if not (isinstance(node, ast.FunctionDef) and node.name == "build_native_helpers")
        ]
        with redirect_stdout(StringIO()):
            exec(compile(program, "<native build cell>", "exec"), {"build_native_helpers": capture})
        root = Path(__file__).resolve().parents[1]
        files = {
            "jpeg_rows_v1.so": "jpeg_rows.c",
            "mask_windows_v1.so": "mask_windows.c",
            "clear_search_v1.so": "clear_search.c",
            "fifteen_walk_v1.so": "fifteen_walk.cpp",
            "merge_board_v1.so": "merge_board.c",
            "change_grid_v1.so": "sdcp_change_grid.c",
            "race_resize_v1.so": "race_resize.c",
        }
        for name, path in files.items():
            self.assertEqual(captured[name].encode("utf-8"), (root / path).read_bytes())

    def test_official_client_notebook_representation_fits_one_mib(self):
        root = Path(__file__).resolve().parents[1]
        book = build_notebook((root / "agent.py").read_text(encoding="utf-8"))
        for cell in book["cells"]:
            cell["source"] = "".join(cell["source"])
            if cell["cell_type"] == "code":
                cell["outputs"] = []
        self.assertLess(len(json.dumps(book).encode("utf-8")), 1024 * 1024)
