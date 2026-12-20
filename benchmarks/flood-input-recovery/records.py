"""Store the original run records and check picture bytes as they are read."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def pack(folder, archive):
    with tarfile.open(archive, "x:xz") as tape:
        for file in sorted(folder.iterdir()):
            if file.name == "kit":
                continue
            if file.name.endswith("-server"):
                for name in ("listening.json", "server.log"):
                    tape.add(file / name, arcname=file.name + "/" + name)
            else:
                tape.add(file, arcname=file.name)


class Records:
    def __init__(self, tape):
        self.tape = tape
        self.bytes = {}

    def json(self, name):
        return json.load(self.tape.extractfile(name))

    def rows(self, case):
        return [
            json.loads(line) for line in self.tape.extractfile(case + "/turns.jsonl")
        ]

    def jpeg(self, key):
        if key not in self.bytes:
            raw = self.tape.extractfile("pictures/" + key + ".jpg").read()
            assert sha256(raw).hexdigest() == key
            self.bytes[key] = raw
        return self.bytes[key]

    def picture(self, key):
        return Image.open(BytesIO(self.jpeg(key))).convert("RGB")


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
