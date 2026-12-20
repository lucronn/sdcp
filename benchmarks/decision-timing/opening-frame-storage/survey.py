"""Exercise the recorder on temporary copies of the named historical openings."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from practice_opening_storage import share_opening


def survey(runs, directories):
    results = []
    for relative in directories:
        source = runs / relative
        originals = sorted(source.glob("*.jpg"))
        with TemporaryDirectory() as scratch:
            opening = Path(scratch) / "opening"
            opening.mkdir()
            shutil.copyfile(source.parent / "turns.jsonl", opening.parent / "turns.jsonl")
            expected = {}
            for photo in originals:
                data = photo.read_bytes()
                expected[photo.name] = hashlib.sha256(data).hexdigest()
                (opening / photo.name).write_bytes(data)
            receipt = share_opening(opening)
            assert expected == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in opening.glob("*.jpg")}
            results.append(dict(directory=relative, **receipt))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("directories", type=Path, help="JSON list of paths relative to the runs directory")
    args = parser.parse_args()
    print(json.dumps(survey(args.runs, json.loads(args.directories.read_bytes())), indent=2))
