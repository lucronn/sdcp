"""Play both registered pairs in order with the pinned notebooks and public kit."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
CASES = (
    ("aug", "2026-08-16", "mine-full-shift-aug16", 600, ("trial", "released")),
    ("july", "2026-07-09", "scouting-confirmation-jul09", 90, ("released", "trial")),
)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def play(source, kit, notebooks, output):
    pins = json.loads((HERE.parent / "identity.json").read_bytes())
    assets = json.loads((BENCH / "submission-output/public-roster/hosted-linux/inputs.json").read_bytes())["files"]
    for name, identity in assets.items():
        if digest(kit / name) != identity:
            raise ValueError(f"Organizer file differs: {name}")
    for role in ("released", "trial"):
        if digest(notebooks / (role + ".ipynb")) != pins[role]:
            raise ValueError(f"Notebook differs: {role}")
    output.mkdir(parents=True, exist_ok=True)
    with (output / "schedule.jsonl").open("x") as schedule:
        for month, day, salt, seconds, roles in CASES:
            for role in roles:
                name = f"{month}-{role}"
                folder = output / name
                if folder.exists():
                    raise FileExistsError(folder)
                started = datetime.now(timezone.utc).isoformat()
                with (output / (name + ".log")).open("x") as log:
                    child = subprocess.run(
                        [sys.executable, BENCH / "unfamiliar-paddle/play.py", source, kit,
                         notebooks / (role + ".ipynb"), folder, "cavebots", "--published",
                         "--minutes", str(seconds / 60), "--day", day, "--seed-salt", salt],
                        cwd=source, stdout=log, stderr=subprocess.STDOUT,
                    )
                record = dict(name=name, started=started, finished=datetime.now(timezone.utc).isoformat(),
                              returncode=child.returncode)
                print(json.dumps(record), file=schedule, flush=True)
                print(name, child.returncode, flush=True)
                child.check_returncode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "kit", "notebooks", "output"):
        parser.add_argument(key, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    play(args.source, args.kit, args.notebooks, args.output)
