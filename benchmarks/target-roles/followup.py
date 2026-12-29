"""Repeat the first-look games as development tests after changing the firing reader."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
FROZEN = "9dfac524b34c872bf3c81998edc785f13f0859b736c4c1456cfc0b633e603479"


def prepare(benchmarks, source, kit, parent, output):
    if output.exists():
        raise FileExistsError(output)
    book = parent / "sdcp-contest.ipynb"
    manifest = parent / "build.json"
    if sha256(book.read_bytes()).hexdigest() != FROZEN or json.loads(manifest.read_bytes())["notebook"] != FROZEN:
        raise ValueError("Expected the frozen issue 395 player")
    original = run_path(str(HERE / "prepare.py"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        dest = Path(scratch) / "comparison"
        original["prepare"]("transfer", benchmarks, manifest, dest)
        copyfile(HERE / "build.py", dest / "build.py")
        copyfile(HERE / "firing.patch", dest / "controls.patch")
        run(["git", "apply", "--whitespace=error", HERE / "followup.patch"], cwd=dest, check=True)
        run([sys.executable, "-I", "-B", dest / "build.py", book, source, kit, benchmarks,
             dest / "trial"], check=True)
        data = (dest / "trial/build.json").read_bytes()
        series = dict(set="transfer", notebook=json.loads(data)["notebook"], build=sha256(data).hexdigest())
        (dest / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        driver = run_path(str(dest / "circuit.py"))
        assert driver["PLAYERS"] == dict(parent=FROZEN, trial=series["notebook"])
        dest.rename(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "source", "kit", "parent", "output"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    prepare(args.benchmarks, args.source, args.kit, args.parent, args.output)
