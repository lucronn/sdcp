#!/usr/bin/env python3
"""Read each supplied score crop with Linux Tesseract and emit its original filename."""

import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    text_by_image = {}
    for name in sys.argv[1:]:
        path = Path(name)
        image = path.read_bytes()
        key = sha256(image).digest()
        if key not in text_by_image:
            page = subprocess.run(
                ["tesseract", "stdin", "stdout", "--psm", "6"],
                input=image, capture_output=True, check=True, timeout=15,
            )
            text_by_image[key] = page.stdout.decode("utf-8").splitlines()
        print(json.dumps({"file": path.name, "text": text_by_image[key]}))
