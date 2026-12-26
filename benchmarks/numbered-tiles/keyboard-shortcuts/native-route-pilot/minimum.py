"""Find the exact distances on each side of the first recorded slide with an independent solver."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


def measure(ledger):
    tools = Path(__file__).resolve().parent.parent / "column-first/kaggle"
    audit = run_path(str(tools / "distance.py"))
    turns = json.loads(ledger.read_bytes())
    state = tuple(turns[0]["before"])
    start = state
    for turn in turns:
        after = tuple(turn["after"])
        if (
            tuple(turn["before"]) != state
            or audit["moved"](state, after.index(0)) != after
        ):
            raise ValueError("The recording contains a missing or nonadjacent slide")
        state = after
    if state != audit["GOAL"]:
        raise ValueError("The recording did not end on the solved board")
    after_first = tuple(turns[0]["after"])
    targets = [(start, len(turns)), (after_first, len(turns) - 1)]
    with TemporaryDirectory() as work:
        binary = Path(work) / "shortest"
        subprocess.run(
            ["c++", "-std=c++17", "-O3", tools / "shortest.cpp", "-o", binary],
            check=True,
        )
        requests = "".join(
            " ".join(map(str, [limit, *board])) + "\n" for board, limit in targets
        )
        results = subprocess.check_output(
            [binary], input=requests, text=True
        ).splitlines()
    out = []
    for (board, limit), line in zip(targets, results, strict=True):
        length, *cells = map(int, line.split())
        state = board
        for cell in cells:
            state = audit["moved"](state, cell)
        if state != audit["GOAL"] or len(cells) != length or length > limit:
            raise ValueError("The independent search returned an invalid finish")
        out.append(
            {
                "board": board,
                "verified_minimum": length,
                "route": cells,
                "recorded_remaining": limit,
            }
        )
    return {
        "ledger_sha256": sha256(ledger.read_bytes()).hexdigest(),
        "first_key": turns[0]["key"],
        "first_confirmed_frame": turns[0]["frame"],
        "opening": out[0],
        "after_first_slide": out[1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = measure(args.ledger)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(
        report["opening"]["verified_minimum"],
        report["after_first_slide"]["verified_minimum"],
    )
