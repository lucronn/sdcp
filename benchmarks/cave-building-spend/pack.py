"""Keep organizer and participant journals and deduplicate their original picture evidence."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def pack(run, project, output, assets):
    assets.mkdir(exist_ok=True, parents=True)
    images = {}
    for folder, pattern in (
        (run / "policy/pictures", "*.jpg"),
        (run, "cave_build_*.jpg"),
        (run, "cave-dig-*.png"),
        (run, "cave-battle-*.jpg"),
    ):
        for file in folder.glob(pattern):
            data = file.read_bytes()
            key = sha256(data).hexdigest() + file.suffix
            path = assets / key
            if not path.exists():
                path.write_bytes(data)
            assert path.read_bytes() == data
            images[str(file.relative_to(run))] = key
    result = {
        "practice": json.loads((run / "practice.json").read_bytes()),
        "official": json.loads((run / "gga_run_details.json").read_bytes())[
            "per_game_results"
        ],
        "ready": json.loads((run / "notebook/listening.json").read_bytes())[
            "notebook_sha256"
        ],
        "source": sha256((run / "notebook/agent.py").read_bytes()).hexdigest(),
        "observer": sha256(
            (project / "cave_practice_digits.py").read_bytes()
        ).hexdigest(),
        "images": images,
        "turns": lines(run / "turns.jsonl"),
        "timings": lines(run / "decision-timings.jsonl"),
        "policy": lines(run / "policy/policy.jsonl"),
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / (run.name + ".json.gz")).write_bytes(
        gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0)
    )
    (output / (run.name + ".parquet")).write_bytes(
        (run / "submission.parquet").read_bytes()
    )


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
