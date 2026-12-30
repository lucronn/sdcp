"""Compare complete opening actions and plans on independently written headings."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


MIXED = "5cfa07e1cc635fe8a6c724a9e68487c1d3a1bf16a484d5d84633b4e3b4c19ae7"
HEADS = "90c3acbb8762de3de62b5c1a7532ad53e3a16155eddbb19ee79292f11e3a8c0b"
LANGUAGE = "12d9843108f5892fc345933ae36e4d132bc38a07d73fa30c0c84cae19c3b2d50"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
HISTORICAL = "1d37273c6e29ff352b96f56b6ea4b37d6605a95f581be5497240e3cc8bb145ef"


def pinned(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def examples(root):
    deck = pinned(root / "deck.json", MIXED)
    heads = pinned(root / "heads.json", HEADS)
    assert len(heads) == 12 and len({row["id"] for row in deck}) == 36
    assert Counter((row["launch"], row["retry"]) for row in deck) == {
        (True, True): 12, (True, False): 6, (False, False): 18}
    for row in deck:
        policy = "retry" if row["retry"] else "first" if row["launch"] else "skip"
        yield "mixed", row["id"], row["text"], policy
    for index, text in enumerate(heads, 1):
        yield "practice", index, text, "retry"


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    language = rounds / "named-controls/language.py"
    original = rounds / "single-opening/opening.py"
    assert sha256(language.read_bytes()).hexdigest() == LANGUAGE
    assert sha256(original.read_bytes()).hexdigest() == OPENING
    inspect = run_path(str(language))["inspect"]
    opening = run_path(str(original))
    opening["installed"](args)
    tracks, camera = opening["cameras"](args.benchmarks)
    reference = pinned(rounds / "monochrome/words.json", HISTORICAL)
    assert camera == reference["camera"]
    canonical = reference["expected"]
    examples_seen = set()
    results = []
    counts = Counter(mixed=0, practice=0, negatives=0, false_launch=0, false_retry=0)
    for suite, number, text, policy in examples(args.root):
        assert text.strip() and (suite, text) not in examples_seen
        examples_seen.add((suite, text))
        decisions = {}
        for form, legends in reference["forms"].items():
            states = []
            for index, legend in enumerate(legends):
                controls = opening["controls"](text, legend)
                observed = inspect(opening["step"], tracks["once"][0], controls)
                # JSON normalizes tuple-valued plans in the reference reports.
                state = json.loads(json.dumps(observed, allow_nan=False))
                if state == {"action": ["skip", {}], "policy": None}:
                    states.append("skip")
                elif state["policy"] and state == canonical[state["policy"]][index]:
                    states.append(state["policy"])
                else:
                    states.append(state)
            decisions[form] = states
        outcomes = [item for form in decisions.values() for item in form]
        assert len(outcomes) == 6
        passed = all(item == policy for item in outcomes)
        if policy == "skip":
            counts["negatives"] += passed
            counts["false_launch"] += not passed
        else:
            counts[suite] += passed
        if policy == "first":
            counts["false_retry"] += any(
                (item.get("policy") if isinstance(item, dict) else item) == "retry" for item in outcomes)
        results.append(dict(suite=suite, id=number, expected=policy, matched=passed, decisions=decisions))
    assert len(results) == 48
    return dict(notebook=args.pin, reference=HISTORICAL, camera=camera, deck=MIXED, heads=HEADS,
                counts=dict(counts), results=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
