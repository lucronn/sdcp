"""Package the original opening pictures once and inventory every saved game JPEG."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

SLOTS = ("april-regression-candidate", "april-reading-diagnostic")


def collect(work, out, slots=SLOTS):
    inventories = {}
    opening_images = {}
    for slot in slots:
        run = work / slot
        inventory = {}
        with (run / "turns.jsonl").open() as log:
            opening = {f"opening/{r['frame']:05}.jpg": r["image_sha256"]
                       for r in map(json.loads, log) if r["seconds"] <= 12}
        for file in sorted(run.rglob("*.jpg")):
            name = file.relative_to(run).as_posix()
            jpeg = file.read_bytes()
            digest = sha256(jpeg).hexdigest()
            inventory[name] = dict(sha256=digest, bytes=len(jpeg))
            if name in opening:
                assert digest == opening[name]
                opening_images[digest] = jpeg
        assert set(opening) <= inventory.keys()
        inventories[slot] = inventory
    out.mkdir(exist_ok=True, parents=True)
    (out / "jpeg-inventory.json").write_text(json.dumps(inventories, indent=2) + "\n")
    with tarfile.open(out / "opening-images.tar.xz", "w:xz", preset=2) as archive:
        for digest, data in sorted(opening_images.items()):
            member = tarfile.TarInfo(digest + ".jpg")
            member.size = len(data)
            archive.addfile(member, BytesIO(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--slots", nargs="+", default=SLOTS, help="Raw organizer run directories under work")
    collect(**vars(parser.parse_args()))
