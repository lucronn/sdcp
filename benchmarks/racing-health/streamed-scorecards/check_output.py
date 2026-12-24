"""Exercise both CLI modes and compare the written exposure list and sheet with the originals."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

COLLECTOR = Path(__file__).resolve().parents[1] / "one-more-outward-tick/scorecards.py"


def check(archives, study):
    manifest = json.loads((study / "archives.json").read_bytes())
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        copyfile(study / "archives.json", folder / "archives.json")
        command = [sys.executable, COLLECTOR, archives, "--study", folder]
        subprocess.run([*command, "--write"], check=True, stdout=sys.stderr)
        subprocess.run(command, check=True, stdout=sys.stderr)
        events = (folder / "score-crops.json").read_bytes()
        if events != (study / "score-crops.json").read_bytes():
            raise ValueError("Rebuilt score exposure JSON differs from the published bytes")
        with Image.open(folder / "scorecards.png") as got, Image.open(study / "scorecards.png") as old:
            rgb = got.convert("RGB").tobytes()
            if got.size != old.size or rgb != old.convert("RGB").tobytes():
                raise ValueError("Rebuilt printed score sheet differs")
        rows = json.loads(events)
        return dict(
            pairs=sum(map(len, manifest.values())), unique_crops=len(rows),
            exposures=sum(map(len, rows.values())), json_sha256=sha256(events).hexdigest(),
            sheet_rgb_sha256=sha256(rgb).hexdigest(),
        )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("study", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.archives.resolve(), args.study.resolve()), indent=2))
