"""Compare a frozen instruction classifier to the revision 33 timing reader."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import numpy as np

from reader import Reader
from train import THRESHOLD, digest, examples, normalized, write_json


HERE = Path(__file__).resolve().parent
RULE = "3b4ca1a398aff658328782cdc69f0bbe2ed86c11660380c9377e24c2166add1d"
EARLIER = "00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1"
PREFIX = "Space is the only button. "
GOAL = "Get the highest score you can. You can play again after game over."
PLAYS = "[Tap] Jump\n[Hold] Fly"
TARGETS = dict(positives=21, extra=3, false_accepts=0, overlap=0, p95_ms=25, export_error=0.001)
METHODS = ("rule", "learned", "union")


def setup(args):
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    assert digest(args.modules / "agent.py") == RULE
    assert digest(args.earlier) == EARLIER
    sys.path.insert(0, str(args.modules))
    import agent

    assert Path(agent.__file__).resolve() == args.modules / "agent.py"
    reader = Reader(args.base, args.study)
    record = dict(
        scripts={n: digest(HERE / n) for n in ("train.py", "reader.py", "evaluate.py")},
        training=digest(args.study / "training.json"), adapter=reader.card["adapter"],
        registration=EARLIER, rule=RULE, threshold=THRESHOLD,
        fresh=dict(authors=3, eligible_per_author=8, adverse_per_author=8),
        prefix=PREFIX, plays=PLAYS, goal=GOAL, targets=TARGETS,
    )
    lock = args.study / "freeze.json"
    if args.mode == "freeze" and not lock.exists():
        reader.check_export()
        write_json(lock, record)
    assert json.loads(lock.read_bytes()) == record, "The frozen method changed"
    print("Freeze", digest(lock), flush=True)
    return agent, reader, digest(lock)


def cases(path):
    authors = json.loads(path.read_bytes())
    assert isinstance(authors, list) and len(authors) == 3
    for i, account in enumerate(authors, 1):
        assert set(account) == {"eligible", "adverse"}
        for key in ("eligible", "adverse"):
            items = account[key]
            assert isinstance(items, list) and len(items) == 8
            for line in items:
                assert isinstance(line, str) and line.isprintable() and line.strip()
                yield dict(author=i, line=line, label=key == "eligible")


def old_cases(path):
    plan = json.loads(path.read_bytes())
    for name in plan["names"]:
        item = plan["games"][name]
        controls = item["registry"]["controls"]
        assert controls.startswith(PREFIX)
        line, play = controls[len(PREFIX):].split("\n", 1)
        yield dict(game=name, line=line, play=play, label=True)


def measure(reader, line):
    start = perf_counter_ns()
    probability = reader.predict(line)
    return probability, (perf_counter_ns() - start) / 1e6


def evaluate(row, agent, reader, training):
    text = row["line"]
    controls = PREFIX + text + "\n" + row.get("play", PLAYS)
    rule = agent.single_key_plan(controls.lower(), GOAL.lower()) is not None
    p = reader.predict(text)
    learned = p is not None and p >= THRESHOLD
    return dict(row, probability=p, overlap=normalized(text) in training,
                rule=rule, learned=learned, union=rule or learned)


def counts(rows, method):
    def subset(label, decision):
        return sum(row["label"] == label and row[method] == decision for row in rows)

    return dict(recognized=subset(True, True), missed=subset(True, False),
                false_accepts=subset(False, True), declined=subset(False, False))


def compare(args, agent, reader, lock):
    fresh = args.study / "cases.json"
    items = list(cases(fresh))
    _, cold = measure(reader, items[0]["line"])
    error = reader.check_export()
    train, dev = examples()
    seen = {normalized(t) for t, _ in train + dev}
    results = [evaluate(r, agent, reader, seen) for r in items]
    earlier = [evaluate(r, agent, reader, seen) for r in old_cases(args.earlier)]
    duplicates = sum(n - 1 for n in Counter(normalized(r["line"]) for r in items).values())
    measurements = []
    for repeat in range(5):
        for row in results:
            value, elapsed = measure(reader, row["line"])
            assert value == row["probability"]
            measurements.append(elapsed)
    timing = dict(first_ms=cold, warmed=len(measurements), p50_ms=float(np.median(measurements)),
                  p95_ms=float(np.percentile(measurements, 95)), maximum_ms=max(measurements))
    scores = {name: counts(results, name) for name in METHODS}
    combined = scores["union"]
    checks = dict(positives=combined["recognized"] >= TARGETS["positives"],
                  extra=combined["recognized"] - scores["rule"]["recognized"] >= TARGETS["extra"],
                  false_accepts=combined["false_accepts"] == TARGETS["false_accepts"],
                  overlap=sum(r["overlap"] for r in results) == TARGETS["overlap"],
                  p95_ms=timing["p95_ms"] < TARGETS["p95_ms"],
                  export_error=error < TARGETS["export_error"])
    report = dict(freeze=lock, cases=digest(fresh), counts=scores, checks=checks, passed=all(checks.values()),
                  duplicates=duplicates, earlier_counts={name: counts(earlier, name) for name in METHODS},
                  timing=timing, export_error=error, decisions=results, earlier=earlier)
    target = args.study / "results.json"
    if args.mode == "record":
        write_json(target, report)
    else:
        saved = json.loads(target.read_bytes())
        assert saved["export_error"] < TARGETS["export_error"]
        assert saved["checks"]["p95_ms"] == (saved["timing"]["p95_ms"] < TARGETS["p95_ms"])
        for group in ("decisions", "earlier"):
            for new, old in zip(report[group], saved[group], strict=True):
                prob = old["probability"]
                if prob is not None:
                    assert abs(prob - new["probability"]) < 0.001
                    new["probability"] = prob
        assert dict(report, timing=saved["timing"], export_error=saved["export_error"]) == saved
    print(scores, checks, timing, "export error", error, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "record", "check"))
    for name in ("base", "study", "modules", "earlier"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    params = cli.parse_args()
    installed, model, freeze = setup(params)
    if params.mode != "freeze":
        compare(params, installed, model, freeze)
