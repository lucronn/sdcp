"""Replay both December 21 first attempts and check their retained optical inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
STUDY = run_path(str(HERE / "independent_replay.py"))
SLOTS = ("december-holdout-parent", "december-holdout-candidate")
PACK = "holdout-opening-images.tar.zst"


def audit(records):
    ids = STUDY["identities"]()
    reports = {role: json.loads((records / f"holdout-replay-{role}.json").read_bytes()) for role in ids}
    assert all(set(report) == set(SLOTS) for report in reports.values())
    needed, games = {}, {}
    for slot, owner in zip(SLOTS, ("installed", "new"), strict=True):
        with tarfile.open(records / (slot + ".tar.xz")) as archive:
            rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
            served = json.load(archive.extractfile("served.json"))
        assert [r["frame"] for r in rows] == list(range(4, 12000, 4))
        assert (served["notebook"], served["agent"]) == (ids[owner]["candidate"], ids[owner]["agent_sha256"])
        for row in rows[:60]:
            if not STUDY["REPLAY"]["has_recorded_scene"](row):
                needed[row["image_sha256"]] = row["image_bytes"]
        games[slot] = STUDY["reconcile"](rows, {role: reports[role][slot] for role in ids}, ids, owner)
    path = records / PACK
    images = STUDY["EVIDENCE"]["read_images"](path, needed)
    return dict(archive_sha256=sha256(path.read_bytes()).hexdigest(), compressed_bytes=path.stat().st_size,
                restored_bytes=sum(map(len, images.values())), images=len(images), games=games)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    run = modes.add_parser("run")
    run.add_argument("role", choices=("installed", "earlier", "new"))
    for name in ("book", "kit"):
        run.add_argument(name, type=lambda f: Path(f).resolve())
    check = modes.add_parser("audit")
    for mode in (run, check):
        mode.add_argument("--records", type=Path, default=HERE)
    args = vars(parser.parse_args())
    result = (STUDY["run"](**args, slots=SLOTS, opening=PACK)
              if args.pop("mode") == "run" else audit(**args))
    print(json.dumps(result, indent=2))
