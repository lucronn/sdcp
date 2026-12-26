"""Pack only the public game pictures, received requests and organizer receipts."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from flight_pair import BENCH

FILES = ("camera-requests.jsonl", "pictures.json", "turns.jsonl", "practice.json",
         "gga_run_details.json", "submission.parquet", "notebook/listening.json")


def archive(live, case, out):
    with TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        for role in ("selected", "trial"):
            src = live / f"{case}-{role}"
            for p in [*(src / f for f in FILES), *sorted((src / "pictures").glob("*.jpg"))]:
                dest = root / src.name / p.relative_to(src)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.hardlink_to(p)
        return run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](root, out)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("live",type=Path)
    cli.add_argument("case")
    cli.add_argument("destination",type=Path)
    a=cli.parse_args()
    print(archive(a.live,a.case,a.destination))
