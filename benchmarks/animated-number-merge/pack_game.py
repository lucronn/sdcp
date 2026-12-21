"""Archive the organizer's observations. A repeat can reuse JPEGs from a pinned earlier archive."""

import argparse
import json
import os
import re
import tarfile
from hashlib import file_digest, sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

RECORDS = (
    "turns.jsonl",
    "pictures.json",
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
)


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def pack(run, study, output, identity, base=None, base_digest=None):
    practice = json.loads((run / "practice.json").read_bytes())
    original = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ][0]
    index = json.loads((run / "pictures.json").read_bytes())
    rows = list(map(json.loads, (run / "turns.jsonl").read_bytes().splitlines()))
    assert practice["steps"] == len(index) == len(rows)
    assert (
        practice["seed"] == original["seed"] and practice["notebook_sha256"] == identity
    )
    assert practice["source_sha256"] == checksum(run / "notebook/agent.py")
    assert all(
        (r["frame"], r["image_sha256"]) == (s["frame"], s["image"])
        for r, s in zip(rows, index, strict=True)
    )
    required = {s["image"] for s in index} | {
        key for s in index for _, key in s["recent"]
    }
    reusable = set()
    if base:
        if checksum(base) != base_digest:
            raise ValueError(
                "The earlier game archive does not match its published digest"
            )
        with tarfile.open(base) as archive:
            reusable = {
                Path(m.name).stem
                for m in archive
                if m.isfile() and m.name.startswith("pictures/")
            }
    if not all(re.fullmatch(r"[0-9a-f]{64}", key) for key in required):
        raise ValueError("Unexpected picture identifier")
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / output.name
        with tarfile.open(staged, "x:gz", compresslevel=2) as archive:
            for name in RECORDS:
                archive.add(run / name, arcname=name)
            for key in sorted(required):
                path = Path("pictures", key + ".jpg")
                data = (run / path).read_bytes()
                assert sha256(data).hexdigest() == key
                if key in reusable:
                    continue
                header = tarfile.TarInfo(path.as_posix())
                header.size = len(data)
                archive.addfile(header, BytesIO(data))
        os.link(staged, output)
    for name, sample in (("opening", index[0]), ("finish", index[-1])):
        (study / (name + ".jpg")).write_bytes(
            (run / "pictures" / (sample["image"] + ".jpg")).read_bytes()
        )
    record = {
        "notebook": identity,
        "agent": practice["source_sha256"],
        "date": practice["practice_date"],
        "game": practice["game"],
        "seed": practice["seed"],
        "seconds": practice["game_s"],
        "last_observation_s": practice["last_observation_s"],
        "steps": len(rows),
        "action_errors": original["action_errors"],
        "cadence": original["cadence_stats"],
        "raw_score": original["score"],
        "parquet": practice["gateway_row"],
        "wall_capped_s": practice["wall_capped_s"],
        "distinct_jpegs": len(required),
        "included_jpegs": len(required - reusable),
        "reused_jpegs": len(required & reusable),
        "base_archive": base.name if base else None,
        "base_sha256": base_digest,
        "archive_bytes": output.stat().st_size,
        "archive_sha256": checksum(output),
    }
    (study / "gateway.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "study", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("identity", help="Expected SHA-256 of the notebook")
    parser.add_argument("--base", type=Path)
    parser.add_argument("--base-digest")
    args = parser.parse_args()
    if bool(args.base) != bool(args.base_digest):
        parser.error("--base and --base-digest must be supplied together")
    args.study.mkdir(parents=True, exist_ok=True)
    pack(**vars(args))
