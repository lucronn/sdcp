"""Re-run the revision 42 comparisons on the new installed player."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys


CONTROL = "4d936c0dcf5f2eb60669215dce12bd013a7e250a60af895982861c9ae8bd2222"
COMPARISONS = (
    ("visual-cues/history.py", "history.json"),
    ("visual-cues/intervals.py", "intervals-candidate.json"),
    ("visual-cues/question.py", "question-candidate.json"),
    ("visual-cues/motion.py", "motion-candidate.json"),
    ("visual-cues/boards.py", "boards-candidate.json"),
    ("late-skip/test_faults.py", "faults.json"),
    ("late-skip/skip_delay.py", "single.json"),
)


def compare(args):
    rounds = args.benchmarks / "round-entry"
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == args.pin
    matches = {}
    for source, name in COMPARISONS:
        original = (rounds / "visual-cues" / name).read_bytes()
        expected = json.loads(original)
        assert expected["notebook"] == CONTROL
        command = [sys.executable, "-I", "-B", rounds / source, args.benchmarks, args.kit, args.build, args.pin]
        if name == "boards-candidate.json":
            command.append(str(expected["seed"]))
        result = json.loads(check_output(command))
        assert result == dict(expected, notebook=args.pin), name
        matches[name] = sha256(original).hexdigest()
        print("Matched", name, file=sys.stderr, flush=True)
    return dict(control=CONTROL, candidate=args.pin, matched_reports=matches)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
