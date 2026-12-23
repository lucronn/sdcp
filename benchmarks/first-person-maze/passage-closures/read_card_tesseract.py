#!/usr/bin/env python3
"""Read the supplied photographed maze result with the frozen English OCR data."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys

from PIL import Image
from tesserocr import PSM, PyTessBaseAPI

ENGLISH = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def lines(path, data):
    with (data / "eng.traineddata").open("rb") as model:
        if file_digest(model, "sha256").hexdigest() != ENGLISH:
            raise ValueError("The English OCR data differs from the registered model")
    with Image.open(path) as image, PyTessBaseAPI(path=str(data), lang="eng", psm=PSM.SINGLE_BLOCK) as reader:
        reader.SetImage(image)
        return reader.GetUTF8Text().splitlines()


if __name__ == "__main__":
    print(json.dumps(lines(sys.argv[1], Path(os.environ["TESSDATA_PREFIX"]))))
