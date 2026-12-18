"""Keep the archived practice, reply observations and participant history selections."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "maze-next-floor"))
from save import save as save_game


def archive(run, target):
    save_game(run, target)
    events = run / "harvest.jsonl"
    rows = (
        [json.loads(line) for line in events.read_bytes().splitlines()]
        if events.exists()
        else []
    )
    assert all(r["kind"] in ("begin", "follow") for r in rows)
    (target / "harvest.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("target", type=Path)
    a = p.parse_args()
    archive(a.run, a.target)
