"""Pack a finished run with the battle endpoints and original JPEGs for every confirmed payment."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def collect(run, project, output, packer):
    pack = run_path(str(packer))["pack"]
    record = json.loads((run / "practice.json").read_bytes())
    best = record["cave_survival"]["best_battle_hud_interval"]
    paths = [run / value["image"] for value in best["images"].values()]
    for spend in record["cave_builds"]["verified"]:
        paths.extend(
            [run / f"cave_build_offer-{spend['frame']}.jpg", run / spend["image"]]
        )
    with (run / "turns.jsonl").open() as source:
        opening = next(
            row for row in map(json.loads, source) if row["cave_scene"] == "battle"
        )
    opener = run / "opening" / f"{opening['frame']:05d}.jpg"
    assert sha256(opener.read_bytes()).hexdigest() == opening["image_sha256"]
    originals = output / "pictures"
    originals.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output) as folder:
        assets = Path(folder)
        pack(run, project, output / "games", assets)
        for path in paths:
            key = sha256(path.read_bytes()).hexdigest() + ".jpg"
            dest = originals / key
            if not dest.exists():
                shutil.copyfile(assets / key, dest)
            assert dest.read_bytes() == path.read_bytes()
    other = [
        opener,
        *(
            run / d["image"]
            for d in record["cave_survival"]["dialogs"]
            if d.get("image")
        ),
    ]
    for source in other:
        key = sha256(source.read_bytes()).hexdigest()
        dest = originals / (key + ".jpg")
        if not dest.exists():
            shutil.copyfile(source, dest)
        assert dest.read_bytes() == source.read_bytes()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("run", "project", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument(
        "--packer", type=Path, default=HERE.parents[2] / "cave-building-spend/pack.py"
    )
    args = parser.parse_args()
    collect(args.run, args.project, args.output, args.packer)
