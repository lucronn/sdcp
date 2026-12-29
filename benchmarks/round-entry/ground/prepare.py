"""Stage a verified rematch or the new series against the fourteenth player."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
JUDGE = HERE.parent / "independent"


def prepare(series, benchmarks, build, output):
    games = (HERE if series == "new" else HERE.parent / "continue") / "independent/games"
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        kit = Path(temp)
        copytree(games, kit / "games")
        for name in ("evaluation.patch", "scoring.py", "prepare.py"):
            copyfile(JUDGE / name, kit / name)
        # The original judge checks the base notebook's ancestry. After staging,
        # bind the comparison slot to the immediate predecessor for this study.
        stage = kit / "run"
        run_path(str(kit / "prepare.py"))["prepare"](benchmarks, build, stage)
        previous = json.loads((benchmarks / "round-entry/continue/build.json").read_bytes())
        assert previous["notebook"] == "8f58da739ea49591872fb7499a49f5815a76f131fb010175b0f2c1b15b74bb71"
        candidate = json.loads(build.read_bytes())
        assert candidate["previous"] == previous["notebook"]
        runner = stage / "circuit.py"
        original = runner.read_text()
        old = '"reference": "' + candidate["parent"] + '"'
        assert original.count(old) == 1
        runner.write_text(original.replace(old, '"reference": "' + previous["notebook"] + '"'))
        players = run_path(str(runner))["PLAYERS"]
        assert players["reference"] == previous["notebook"] and len(set(players.values())) == 3
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)
        print("Registered player roles", players)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("series", choices=("rematch", "new"))
    for field in ("benchmarks", "build", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
