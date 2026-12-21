"""Count actual Pillow crops inside the two shield readers on the original Mac flight."""

import argparse
import json
from hashlib import sha256
from multiprocessing import get_context
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from benchmark import BOOKS, CASES, materialize


def sample(args):
    arm, book, root = args
    case, salt = CASES["mac"]
    folder = root / "cases" / case
    receipt = json.loads((folder / "practice.json").read_bytes())
    assert (
        receipt["practice_seed_salt"] == salt
        and receipt["notebook_sha256"] == BOOKS["installed"]
    )
    with TemporaryDirectory() as directory:
        agent = materialize(book, arm, Path(directory))
        observations = []
        real_crop = Image.Image.crop
        for row in map(json.loads, (folder / "turns.jsonl").read_text().splitlines()):
            key = row["image_sha256"]
            data = (root / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            board, _ = agent.game_frame(data)
            rgb = board.split()
            white = agent.white_pixels(*rgb)
            if agent.play_button(white) is not None:
                continue
            windows = []

            def count(image, box=None):
                windows.append(box)
                return real_crop(image, box)

            with patch.object(Image.Image, "crop", count):
                centers = sorted(agent.flight_shields(*rgb, white))
            observations.append(
                dict(seconds=row["seconds"], centers=centers, crops=len(windows))
            )
    return observations


def measure(parent, candidate, archive):
    with TemporaryDirectory() as directory, tarfile.open(archive, "r:gz") as bundle:
        root = Path(directory)
        bundle.extractall(root, filter="data")
        # Each interpreter imports and compiles exactly one embedded notebook.
        with get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
            before, after = pool.map(
                sample,
                [("installed", parent, root), ("direct", candidate, root)],
                chunksize=1,
            )
    assert len(before) == len(after) == 447
    assert all(
        (a["seconds"], a["centers"]) == (b["seconds"], b["centers"])
        for a, b in zip(before, after, strict=True)
    )
    window = [r for r in after if 19.8 <= r["seconds"] <= 24.4]
    assert any((99, 20) in r["centers"] for r in window)
    return dict(
        playfield_turns=len(before),
        installed_crops=sum(r["crops"] for r in before),
        direct_crops=sum(r["crops"] for r in after),
        pictures_with_shields=sum(bool(r["centers"]) for r in after),
        film_readings=window,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = json.loads(
        json.dumps(
            measure(args.parent.resolve(), args.candidate.resolve(), args.archive)
        )
    )
    if args.check:
        assert result == json.loads(args.check.read_bytes())
    print(json.dumps(result, indent=2))
