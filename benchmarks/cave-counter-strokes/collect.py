"""Pack the organizer records and original sampled HUD, payment and survival pictures."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def collect(run, project, study, packer):
    dest = study / "games"
    dest.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest) as tmp:
        tmp = Path(tmp)
        packed, bank = tmp / "out", tmp / "bank"
        run_path(str(packer))["pack"](run, project, packed, bank)
        report = json.loads(
            gzip.decompress((packed / (run.name + ".json.gz")).read_bytes())
        )
        turns = report["turns"]
        sourced = {r["frame"]: r["image_sha256"] for r in turns}
        needed = {}
        for f in sorted((run / "samples").glob("*.jpg")):
            digest = sourced[int(f.stem)]
            assert sha256(f.read_bytes()).hexdigest() == digest
            needed[digest] = f
        survival = report["practice"]["cave_survival"]
        best = survival["best_battle_hud_interval"]
        frames = {best["start_frame"], best["end_frame"]}
        for s in report["practice"]["cave_builds"]["verified"]:
            frames.update((s["frame"], s["observed_frame"]))
        frames.update(r["frame"] for r in survival["dialogs"] if r.get("card"))
        for frame in sorted(frames):
            key = sourced[frame]
            if key not in needed:
                paths = (
                    bank / (key + ".jpg"),
                    run / "opening" / f"{frame:05d}.jpg",
                    run / f"cave-result-{frame}.jpg",
                )
                needed[key] = next(f for f in paths if f.is_file())
        with tarfile.open(
            packed / (run.name + "-pictures.tar.xz"), "x:xz", preset=3
        ) as tape:
            for digest, path in sorted(needed.items()):
                raw = path.read_bytes()
                assert sha256(raw).hexdigest() == digest
                info = tarfile.TarInfo(digest + ".jpg")
                info.size = len(raw)
                tape.addfile(info, BytesIO(raw))
        for f in packed.iterdir():
            target = dest / f.name
            try:
                os.link(f, target)
            except FileExistsError:
                if f.read_bytes() != target.read_bytes():
                    raise ValueError(
                        f"Different evidence already exists at {target}"
                    ) from None
    print(run.name, len(needed), "original game pictures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("--study", type=Path, default=HERE)
    parser.add_argument(
        "--packer", type=Path, default=HERE.parent / "cave-building-spend/pack.py"
    )
    args = parser.parse_args()
    collect(args.run, args.project, args.study, args.packer)
