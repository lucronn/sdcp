"""After scoring, change a single phrase in each failed brief and replay all six openings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


# These examples were chosen after the trial. They cannot change its selection.
EDITS = {
    11: ("a single attempt", "a single run"),
    17: ("Lose early?", "If you lose early,"),
    18: ("Lost already?", "After a loss,"),
    21: ("Lose a run along the way?", "If you lose a run,"),
    22: ("a loss needn't be the end", "you can continue after a loss"),
    43: ("the minute isn't over", "time remains"),
    45: ("a personal best", "your best score"),
}


def read(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin
    return json.loads(data)


def compare(args):
    root = args.evidence
    result = json.loads((root / "outcome.json").read_bytes())
    lock = read(root / "freeze.json", result["freeze"])
    assert lock["players"]["candidate"] == args.pin
    panel = read(root / "held-candidate.json", result["held"]["candidate"])
    assert panel["player"] == args.pin
    rounds = args.benchmarks / "round-entry"
    source = rounds / "scoring-conditions/briefs.py"
    assert sha256(source.read_bytes()).hexdigest() == lock["scripts"]["briefs.py"]
    evaluator = run_path(str(source))
    source = rounds / "single-opening/opening.py"
    assert sha256(source.read_bytes()).hexdigest() == evaluator["OPENING"]
    opening = run_path(str(source))
    opening["installed"](args)
    from agent import round_constraints, round_score_objective

    tracks, camera = opening["cameras"](args.benchmarks)
    assert camera == panel["camera"]
    packet = tracks["once"][0]
    forms = panel["forms"]
    assert len(forms) == 6

    def inspect(goal):
        bad = []
        for i, form in enumerate(forms):
            actual = evaluator["inspect"](opening["step"], packet, form["controls"], goal)
            if actual != form["expected"]:
                bad.append(dict(form=i, **actual))
        return dict(failures=bad, residual=round_constraints(goal.lower()),
                    maximize=round_score_objective(goal.lower()))

    pairs = []
    for row in panel["results"]:
        if row["passed"]:
            continue
        assert row["launch"]
        phrase, replacement = EDITS[row["id"]]
        goal = row["description"]
        assert goal.count(phrase) == 1
        recorded = inspect(goal)
        assert recorded["failures"] == row["failures"]
        changed = inspect(goal.replace(phrase, replacement))
        pairs.append(dict(id=row["id"], phrase=phrase, replacement=replacement,
                          original=recorded, changed=changed))
    assert [item["id"] for item in pairs] == list(EDITS)
    return dict(player=args.pin, held=result["held"]["candidate"], camera=camera,
                layouts=forms, pairs=pairs, post_trial=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    parser.add_argument("pin")
    parser.add_argument("evidence", type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(compare(parser.parse_args()), indent=2, allow_nan=False))
