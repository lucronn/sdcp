"""Keep every exact 1600 × 40 score strip and the original decision timestamps."""

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import Path as ZipPath, ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import Image

from camera import original_panels, read_panel, read_timeline, score_panel

RECEIPTS = ("turns.jsonl", "practice.json", "gga_run_details.json")


class StripWriter:
    def __init__(self, archive):
        self.archive = archive
        self.index = {}
        self.unique = set()

    def add(self, name, data):
        self.archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

    def panel(self, picture, panel):
        key = sha256(panel.tobytes()).hexdigest()
        self.index[picture] = key
        if key not in self.unique:
            stream = BytesIO()
            panel.save(stream, format="PNG")
            self.add(f"strips/{key}.png", stream.getvalue())
            self.unique.add(key)

    def jpeg(self, data):
        picture = sha256(data).hexdigest()
        if picture not in self.index:
            self.panel(picture, score_panel(data))

    def finish(self, folder):
        receipt = json.loads((folder / "practice.json").read_bytes())
        with (folder / "turns.jsonl").open() as log:
            pictures = [json.loads(line)["image_sha256"] for line in log]
        if len(pictures) != receipt["steps"] or not self.index.keys() >= set(pictures):
            raise ValueError("The recorded decision pictures and receipts are incomplete")
        self.add("strip-index.json", json.dumps(self.index, sort_keys=True, separators=(",", ":")))
        for name in RECEIPTS:
            self.add(name, (folder / name).read_bytes())


@contextmanager
def write_strips(folder, output, scratch):
    with TemporaryDirectory(dir=scratch) as directory:
        temporary = Path(directory) / "strips.zip"
        with ZipFile(temporary, "w") as archive:
            writer = StripWriter(archive)
            yield writer
            writer.finish(folder)
        temporary.replace(output)


def build(folder, output):
    with write_strips(folder, output, output.parent) as writer:
        for picture, panel in original_panels(folder):
            writer.panel(picture, panel)
    return {"original_jpegs": len(writer.index), "different_strips": len(writer.unique), "zip_bytes": output.stat().st_size}


def read_strips(source, path, endpoints):
    sys.path.insert(0, str(source))
    with ZipFile(path) as archive:
        index = json.loads(archive.read("strip-index.json"))
        distinct = {}
        for key in set(index.values()):
            with Image.open(BytesIO(archive.read(f"strips/{key}.png"))) as panel:
                if (panel.format, panel.mode, panel.size) != ("PNG", "RGB", (1600, 40)):
                    raise ValueError(f"Unexpected score strip format {key}")
                if sha256(panel.tobytes()).hexdigest() != key:
                    raise ValueError(f"Damaged score strip {key}")
                distinct[key] = read_panel(panel)
        pictures = {picture: distinct[key] for picture, key in index.items()}
        return read_timeline(source, ZipPath(archive), endpoints, pictures)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("build", help="Create a compact ZIP from a completed game camera")
    pack.add_argument("camera", type=Path)
    pack.add_argument("zip", type=Path)
    check = commands.add_parser("read", help="Read every confirmed score from the compact ZIP")
    check.add_argument("source", type=Path, help="Unpacked released practice source")
    check.add_argument("zip", type=Path)
    args = cli.parse_args()
    if args.command == "build":
        result = build(args.camera, args.zip)
    else:
        result = read_strips(args.source.resolve(), args.zip, None)
    print(json.dumps(result, indent=2))
