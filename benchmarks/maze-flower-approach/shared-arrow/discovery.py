"""Count shared-arrow opportunities in the earlier, pre-trial camera readings."""

import gzip
import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from play import HERE


def count(folder):
    from agent import DUNGEON_KEYS, dungeon_flower_pair

    rows = list(map(json.loads, gzip.decompress((folder / "turns.jsonl.gz").read_bytes()).splitlines()))
    matches = []
    for i, row in enumerate(rows[:-2]):
        board, hud, key = row.get("maze_tiles"), row.get("hud"), row.get("key")
        if not (board and "@" in board and hud and key in DUNGEON_KEYS):
            continue
        state = hud["floor"], board.index("@"), hud["nutrients"], hud["battery"]
        info = {
            "width": 1600,
            "height": 1000,
            "fps": 20,
            "grid_frames": 4,
            "remaining_s": (rows[-1]["frame"] + 4 - row["frame"]) / 20,
        }
        pair = dungeon_flower_pair(SimpleNamespace(info=info, frame=row["frame"]), board, state, key)
        if pair:
            matches.append(
                {
                    "frame": row["frame"],
                    "next_tool": rows[i + 1]["tool"],
                    "forecast": pair.second_key,
                    "next_arrow": rows[i + 2].get("key"),
                }
            )
    return matches


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("installed", type=Path)
    parser.add_argument("--import-runs", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.installed.resolve()))
    result = {}
    for name in ["july23-parent", "september-parent", "april-parent"]:
        folder = HERE / "discovery" / name
        if args.import_runs:
            original = args.import_runs / name
            ledger = (original / "turns.jsonl").read_bytes()
            receipt = json.loads((original / "practice.json").read_bytes())
            assert sha256(ledger).hexdigest() == receipt["request_recording"]["ledger_sha256"]
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "turns.jsonl.gz").write_bytes(gzip.compress(ledger, mtime=0))
            (folder / "provenance.json").write_text(
                json.dumps(
                    {
                        k: receipt[k]
                        for k in (
                            "practice_date",
                            "steps",
                            "notebook_sha256",
                            "source_sha256",
                            "request_recording",
                        )
                    },
                    indent=2,
                )
                + "\n"
            )
        provenance = json.loads((folder / "provenance.json").read_bytes())
        assert (
            sha256(gzip.decompress((folder / "turns.jsonl.gz").read_bytes())).hexdigest()
            == provenance["request_recording"]["ledger_sha256"]
        )
        result[name] = count(folder)
        print(
            name,
            len(result[name]),
            sum(x["next_tool"] == "skip" and x["forecast"] == x["next_arrow"] for x in result[name]),
        )
    output = HERE / "discovery.json"
    if args.import_runs:
        output.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert json.loads(output.read_text()) == result
