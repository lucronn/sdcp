"""Stage a verified rematch or the sixth independent series with the original judge."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
JUDGE = HERE.parent / "independent"


def prepare(series, benchmarks, build, output):
    games = (HERE if series == "new" else HERE.parent / "confidence") / "independent/games"
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        kit = Path(temp)
        copytree(games, kit / "games")
        for name in ("evaluation.patch", "scoring.py", "prepare.py"):
            copyfile(JUDGE / name, kit / name)
        run_path(str(kit / "prepare.py"))["prepare"](benchmarks, build, output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("series", choices=("rematch", "new"))
    for field in ("benchmarks", "build", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
