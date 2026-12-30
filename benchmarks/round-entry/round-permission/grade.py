"""Supply the historical grader's filename alias without editing the registration."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def grade(args):
    root = args.root
    registration = json.loads((root / "freeze.json").read_bytes())
    name = "repeated-controls/held.py"
    script = args.benchmarks / "round-entry" / name
    scripts = registration["scripts"]
    assert sha256(script.read_bytes()).hexdigest() == scripts[name]
    scripts.setdefault("held.py", scripts[name])
    assert scripts["held.py"] == scripts[name]
    with TemporaryDirectory() as temp:
        args.root = Path(temp)
        (args.root / "freeze.json").write_text(json.dumps(registration))
        for panel in ("deck", "heads"):
            file = panel + ".json"
            data = (root / file).read_bytes()
            assert sha256(data).hexdigest() == registration[panel]
            (args.root / file).write_bytes(data)
        return run_path(str(script))["evaluate"](args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(grade(cli.parse_args()), indent=2, allow_nan=False))
