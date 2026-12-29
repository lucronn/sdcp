"""Run from sdcp with python -I -B across.py PARENT TRIAL KIT BENCHMARKS PROMPTS OUTPUT."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace


AUDIT = "9fcc6ab905ea3506d057a44e401c2c246ff84af9e1467c2b0537ec31ba592830"
TRIAL = "228c9813d4d5242acec47e93385d03fdb653a2dc8b5785eeb11c1eabda2a8dbd"


def score(audit, opening, label, prompts):
    from agent import Agent

    launch, wire, packet, tools = opening
    assert packet["frame"] == 4 and label in ("Play", "Start")
    assert packet["info"]["controls"].startswith("Click " + label + " to ")
    assert audit.decide(Agent(), packet, tools, None) == launch
    rows = []
    counts = {"positive": 0, "negative": 0}
    for kind, group in prompts.items():
        expected = launch if kind == "positive" else dict(tool="skip", params={})
        for index, text in enumerate(group, 1):
            assert text.count("Play") == 1
            clause = text.replace("Play", "Start", 1) if label == "Start" else text
            action = audit.decide(Agent(), packet, tools, clause)
            counts[kind] += action == expected
            rows.append(dict(kind=kind, index=index, clause=clause, actual=action, expected=expected,
                             correct=action == expected))
    return dict(label=label, first_request=wire, first_picture=sha256(packet["image"]).hexdigest(),
                original=launch, **counts, cases=rows)


def check(args, root):
    os.nice(12)
    assert sha256(args.audit.read_bytes()).hexdigest() == AUDIT
    audit = SimpleNamespace(**run_path(str(args.audit)))
    for base, sources in ((args.benchmarks, audit.SOURCES), (args.kit, audit.SDK)):
        for name, pin in sources.items():
            assert audit.digest(base / name) == pin, name
    assert audit.digest(args.prompts) == audit.BLIND
    prompts = json.loads(args.prompts.read_bytes())
    assert set(prompts) == {"positive", "negative"} and all(len(v) == 24 for v in prompts.values())
    assert len({s for group in prompts.values() for s in group}) == 48
    book = getattr(args, args.role)
    if book.is_dir():
        book /= "sdcp-contest.ipynb"
    assert audit.digest(book) == (audit.PARENT if args.role == "parent" else TRIAL)
    stage = root / "player"
    stage.mkdir()
    receipts = run_path(str(args.benchmarks / audit.RECEIPTS))
    files = receipts["restore"](book, args.benchmarks / audit.CELLS, stage)
    sys.path[:0] = [str(stage), str(args.kit)]
    games, _ = audit.archives(args.benchmarks, root)
    cells = ["".join(c["source"]) for c in json.loads(book.read_bytes())["cells"] if c["cell_type"] == "code"]
    with chdir(stage):
        helpers = run_path(str(args.benchmarks / audit.NATIVE))["compile_helpers"](cells[-2])
        assert len(helpers) == 8
        scores = {}
        for name in ("columns", "field", "discs", "word"):
            label, turns = games[name]
            scores[name] = score(audit, turns[0], label, prompts)
        receipts["loaded_files"](stage, files, args.kit)
    return dict(notebook=audit.digest(book), prompts=audit.BLIND, games=scores)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("parent", "trial", "kit", "benchmarks", "prompts", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    parser.add_argument("--audit", type=Path, default=Path(__file__).resolve().with_name("audit.py"))
    parser.add_argument("--role", choices=("parent", "trial"))
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    if args.role:
        with TemporaryDirectory(dir=args.output.parent) as work:
            print(json.dumps(check(args, Path(work))))
    else:
        result = dict(audit=AUDIT)
        for role in ("parent", "trial"):
            cmd = [sys.executable, "-I", "-B", *sys.argv, "--role", role]
            result[role] = json.loads(subprocess.check_output(cmd))
            for name, row in result[role]["games"].items():
                misses = [(case["kind"], case["index"]) for case in row["cases"] if not case["correct"]]
                print(role, name, row["positive"], row["negative"], misses, flush=True)
        with args.output.open("x") as out:
            print(json.dumps(result, indent=2, ensure_ascii=False), file=out)
