"""After scoring, replace only one side of a two-sentence retry instruction."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def measure(args):
    lock = json.loads((args.root / "freeze.json").read_bytes())
    assert args.pin == lock["players"]["candidate"]
    path = Path(__file__).with_name("grade.py")
    assert sha256(path.read_bytes()).hexdigest() == lock["scripts"]["grade.py"]
    blind = run_path(str(path))["grader"](args.benchmarks, lock)
    report = blind.evaluate(args)
    assert report == json.loads((args.root / "held-candidate.json").read_bytes())
    examples = list(blind.examples(args.root))
    probes = {}
    for line, result in zip(examples, report["results"], strict=True):
        suite, number, text, policy = line
        if policy != "retry" or result["matched"] or text.count(". ") != 1:
            continue
        first, later = text.split(". ")
        probes[suite, number] = dict(original=text,
                                    opener="Tap Space to start. " + later,
                                    retry=first + ". After a loss, tap Space to try again.",
                                    both="Tap Space to start. After a loss, tap Space to try again.")
    # Several replacements yield identical text. Reuse the original grader's
    # request and reference policies for all variants.
    rows = []
    for label, texts in probes.items():
        rows.append(dict(suite=label[0], id=label[1], texts=texts, results={}))
    opening = run_path(str(args.benchmarks / "round-entry/single-opening/opening.py"))
    inspect = run_path(str(args.benchmarks / "round-entry/named-controls/language.py"))["inspect"]
    tracks, _ = opening["cameras"](args.benchmarks)
    reference = blind.pinned(args.benchmarks / "round-entry/monochrome/words.json", blind.HISTORICAL)
    for row in rows:
        for kind, text in row["texts"].items():
            successes = 0
            for forms in reference["forms"].values():
                for index, legend in enumerate(forms):
                    controls = opening["controls"](text, legend)
                    response = inspect(opening["step"], tracks["once"][0], controls)
                    successes += json.loads(json.dumps(response)) == reference["expected"]["retry"][index]
            row["results"][kind] = successes
        assert row["results"]["original"] < 6 and row["results"]["both"] == 6
    counts = {key: sum(row["results"][key] == 6 for row in rows) for key in ("original", "opener", "retry", "both")}
    return dict(player=args.pin, counts=counts, rows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args()), indent=2, allow_nan=False))
