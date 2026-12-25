"""Export the existing desktop worker and the pixel-reading portion of its host client."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

NAMES = ("ReadError", "Word", "read_words", "transcription", "LocalOCR", "label_ink",
         "ocr_image", "confirm_words", "recognize")
IMPORTS = '''"""SDCP desktop OCR routines exported by export_client.py."""
import csv
from dataclasses import dataclass
import io
from itertools import accumulate
import math
from pathlib import Path
import socket
import struct
import subprocess
import sys
import threading
import time
from PIL import Image, ImageOps, ImageStat
from ocr_worker import OCR_BORDER, OCR_SCALE, receive_exact
'''


def export(project, out):
    host = project / "deploy/vps/text_readback.py"
    worker = project / "deploy/vps/ocr_worker.py"
    source = host.read_text()
    sections = {}
    lines = source.splitlines(keepends=True)
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in NAMES:
            start = min([node.lineno, *(d.lineno for d in node.decorator_list)]) - 1
            sections[node.name] = "".join(lines[start:node.end_lineno])
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "TSV_HEADER" for t in node.targets):
            sections["TSV_HEADER"] = ast.get_source_segment(source, node)
    text = IMPORTS + "\n\n" + "\n\n".join(sections[n] for n in ("TSV_HEADER", *NAMES))
    # The exported notebook modules live together directly in its working directory.
    cwd = "cwd=Path(__file__).resolve().parents[2]"
    assert text.count(cwd) == 1
    (out / "ocr_client.py").write_text(text.replace(cwd, "cwd=Path(__file__).resolve().parent"))
    (out / "ocr_worker.py").write_bytes(worker.read_bytes())
    paths = {"desktop_host": host, "desktop_worker": worker, "notebook_client": out / "ocr_client.py",
             "notebook_worker": out / "ocr_worker.py"}
    (out / "desktop-source.json").write_text(json.dumps({k: sha256(p.read_bytes()).hexdigest()
                                                         for k, p in paths.items()}, indent=2) + "\n")


if __name__ == "__main__":
    export(*(Path(arg).resolve() for arg in sys.argv[1:]))
