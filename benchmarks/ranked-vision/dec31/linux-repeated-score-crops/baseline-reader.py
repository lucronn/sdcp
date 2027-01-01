#!/usr/bin/env python3
"""Read each supplied score crop with Linux Tesseract and emit its original filename."""

import json
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    for name in sys.argv[1:]:
        page = subprocess.run(["tesseract", name, "stdout", "--psm", "6"],
                              capture_output=True, check=True, text=True, timeout=15)
        print(json.dumps({"file": Path(name).name, "text": page.stdout.splitlines()}))
