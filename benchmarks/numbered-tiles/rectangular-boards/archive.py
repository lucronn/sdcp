"""Export the original organizer pictures and game records for one registered pair."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FILES = ("camera-requests.jsonl", "pictures.json", "turns.jsonl", "practice.json", "gga_run_details.json",
         "submission.parquet", "notebook/listening.json")


def export(live, case, destination):
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp)
        for role in ("selected", "trial", "reference"):
            name = f"{case}-{role}"
            game = live / name / "game"
            for file in [*(game / n for n in FILES), *sorted((game / "pictures").glob("*.jpg"))]:
                if not file.is_file():
                    raise FileNotFoundError(file)
                dest = stage / name / "game" / file.relative_to(game)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.hardlink_to(file)
        pack = run_path(str(HERE.parents[1] / "mixed-practice-roster/evidence.py"))["archive"]
        return pack(stage, destination)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("live", type=Path)
    cli.add_argument("case")
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    print(export(args.live, args.case, args.destination))
