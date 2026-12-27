"""Play or independently check the two first practice clocks on December 15."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY.parent / "deep-stairs"))
from fresh import compare, play

CONDITIONS = dict(parent=STUDY.parent / "common-step", study=STUDY,
                  day="2035-12-15", salt="terrain-window-dec15")


def verify(folder):
    result = compare(folder, **CONDITIONS)
    if result != json.loads((folder / "summary.json").read_bytes()):
        raise ValueError("Recorded live result differs from the ledgers")
    for role in ("selected", "trial"):
        rows = [json.loads(line) for line in (folder / role / "turns.jsonl").read_text().splitlines()]
        peak = result[role]["peak"]
        boards = sum(bool(row.get("maze_tiles")) for row in rows)
        scores = [row["hud"]["score"] for row in rows if row.get("hud")]
        if not boards or not peak or not scores or max(scores) != peak["score"] or peak["score"] <= 0:
            raise ValueError(f"Missing pictured outcome for {role}")
        result[role]["visible_boards"] = boards
    if not result["passed"]:
        raise ValueError("The two live clocks did not match")
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--play", nargs=4, type=Path, metavar=("KIT", "SOURCE", "BOOK", "TRIAL"))
    args = parser.parse_args()
    root = args.root.resolve()
    if args.play:
        kit, source, book, trial = (p.resolve() for p in args.play)
        root.mkdir(parents=True)
        play(root, kit, source, book, trial, **CONDITIONS)
    print(json.dumps(verify(root / "evidence"), indent=2))
