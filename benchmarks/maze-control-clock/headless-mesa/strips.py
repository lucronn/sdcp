"""Keep every exact 1600 × 40 score strip and the original decision timestamps."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import Path as ZipPath, ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import Image

from camera import original_panels, read_panel, read_timeline

RECEIPTS = ("turns.jsonl", "practice.json", "gga_run_details.json")


def build(folder, output):
    with TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory) / "strips.zip"
        with ZipFile(temporary, "w") as archive:
            def add(name, data):
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

            index = {}
            unique = set()
            for picture, panel in original_panels(folder):
                key = sha256(panel.tobytes()).hexdigest()
                index[picture] = key
                if key not in unique:
                    unique.add(key)
                    stream = BytesIO()
                    panel.save(stream, format="PNG")
                    add(f"strips/{key}.png", stream.getvalue())
            add("strip-index.json", json.dumps(index, sort_keys=True, separators=(",", ":")))
            for name in RECEIPTS:
                add(name, (folder / name).read_bytes())
        temporary.replace(output)
    return {"original_jpegs": len(index), "different_strips": len(unique), "zip_bytes": output.stat().st_size}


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
        result = read_strips(args.source.resolve(), args.zip, {"full": 600})
    print(json.dumps(result, indent=2))
