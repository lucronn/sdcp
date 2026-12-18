"""Join the repeat's two clocks to the exact pictures and actions in each game."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "decision-timing/rpc-boundaries"))
import itertools

from join_trace import join


def read(path):
    return json.loads(path.read_bytes())


def raw_lines(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def capture(run, output):
    trace = run.with_name(run.name + "-trace")
    clocks = {
        name: read(trace / (name + "-clock.json")) for name in ("notebook", "gateway")
    }
    assert clocks["notebook"]["pid"] == read(run / "notebook/listening.json")["pid"]
    assert clocks["notebook"]["host"] == clocks["gateway"]["host"]
    for row in clocks.values():
        row["host"] = sha256(row["host"].encode()).hexdigest()
    payload = {
        "clocks": clocks,
        **{
            role: raw_lines(trace / (role + ".jsonl"))
            for role in ("gateway", "notebook")
        },
    }
    output.write_bytes(
        gzip.compress(
            (json.dumps(payload, separators=(",", ":")) + "\n").encode(), mtime=0
        )
    )


def reconcile(folder, archive):
    full = json.loads(gzip.decompress(archive.read_bytes()))
    clocks = full["clocks"]
    gateway, notebook = (full[k] for k in ("gateway", "notebook"))
    assert all(
        a["predict_done"][0] < b["request_start"][0]
        for a, b in itertools.pairwise(gateway)
    )
    assert all(
        a["server_return"][0] < b["server_enter"][0]
        for a, b in itertools.pairwise(notebook)
    )

    def ledger(game, name):
        return list(
            map(
                json.loads,
                gzip.decompress(
                    (folder / game / (name + ".jsonl.gz")).read_bytes()
                ).splitlines(),
            )
        )

    offset = 0
    output = {}
    for e in read(folder / "practice.json")["episodes"]:
        game = e["game"]
        end = offset + e["steps"]
        rows = ledger(game, "turns")
        # Frame numbering restarts at four in every game. Episode order and the
        # continuing monotonic clocks also have to agree on the boundaries.
        result = join(
            {
                "clocks": clocks,
                "turns": rows,
                "receipt": e,
                "agent": ledger(game, "decision-timings"),
                "gateway": gateway[offset:end],
                "notebook": notebook[offset:end],
            }
        )
        assert result["decisions"] == len(rows)
        missing = set(result["missing"])
        episodes = result["rows"]
        target = []
        for row, ledger_row in zip(episodes, rows, strict=True):
            if row["missing_after"] or (game == "cavebots" and row["frame"] == 308):
                target.append(
                    {
                        **row,
                        "picture": ledger_row["image_sha256"],
                        "relay_ms": ledger_row["relay_ms"],
                    }
                )
        worst = max(episodes, key=lambda r: r["total_ms"])
        output[game] = {
            "turns": len(rows),
            "missing": sorted(missing),
            "special_turns": target,
            "longest_exchange": worst,
        }
        offset = end
    assert offset == len(gateway) == len(notebook)
    return output


if __name__ == "__main__":
    capture(*map(Path, sys.argv[1:]))
