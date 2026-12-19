"""Collect original practice receipts and keep shared JPEGs only once per host."""

import gzip
import argparse
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from shutil import copyfile


def pack(
    measurements,
    output,
    parent_book,
    trial_book,
    parent_id,
    trial_id,
    binder,
    four_packer,
    circuit_packer,
    *,
    all_opening=False,
):
    bind = run_path(str(binder))["bind"]
    protocol = json.loads((trial_id.parent / "protocol.json").read_bytes())
    books = {"parent": (parent_book, parent_id), "trial": (trial_book, trial_id)}
    photos = output / "pictures"
    photos.mkdir(parents=True, exist_ok=True)
    for pair, order in enumerate(protocol["pair_order"], 1):
        for role in order:
            tag = f"{pair:02}-{role}"
            source, target = measurements / tag, output / tag
            target.mkdir(exist_ok=True)
            book, identity = books[role]
            bind(book, source, identity, target / "participant.json")
            copyfile(measurements / (tag + ".json"), target / "job.json")
            copyfile(source / "submission.parquet", target / "submission.parquet")
            receipt = json.loads((source / "practice.json").read_bytes())
            game = source / receipt["evidence_directory"]
            pictured = {}
            peak = receipt.get("racing_peak_picture")
            score_image = peak["image"] if peak else "last-hud.jpg"
            frames = (sorted(p.relative_to(game).as_posix() for p in (game / "opening").glob("*.jpg"))
                      if all_opening else ["opening/00004.jpg"])
            for name in [*frames, score_image]:
                image = (game / name).read_bytes()
                digest = sha256(image).hexdigest()
                stored = photos / (digest + ".jpg")
                if not stored.exists():
                    stored.write_bytes(image)
                pictured[name] = digest
            data = {
                "pictures": pictured,
                "ready": json.loads((source / "notebook/listening.json").read_bytes()),
                "official": json.loads((source / "gga_run_details.json").read_bytes())[
                    "per_game_results"
                ],
                "turns": [
                    json.loads(x)
                    for x in (game / "turns.jsonl").read_bytes().splitlines()
                ],
                "clocks": [
                    json.loads(x)
                    for x in (game / "decision-timings.jsonl").read_bytes().splitlines()
                ],
                "participant_calls": [
                    json.loads(x)
                    for x in (source / "notebook/agent-timings.jsonl")
                    .read_bytes()
                    .splitlines()
                ],
            }
            raw = json.dumps(data, separators=(",", ":")).encode()
            (target / "episode.json.gz").write_bytes(gzip.compress(raw, mtime=0))
    source = measurements / "ordinary"
    dest = output / "ordinary"
    run_path(str(four_packer))["pack"](source, dest, circuit_packer, trial_id)
    bind(trial_book, source, trial_id, dest / "participant.json")
    copyfile(measurements / "ordinary.json", dest / "job.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs=9, type=Path)
    parser.add_argument("--all-opening", action="store_true")
    args = parser.parse_args()
    pack(*(p.resolve() for p in args.paths), all_opening=args.all_opening)
