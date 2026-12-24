"""Archive both players' original camera streams and input receipts for each case."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from stage_boards import CASES

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "one-new-light"))
from archive import archive_group


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("cases", nargs="*", metavar="CASE")
    args = cli.parse_args()
    if set(args.cases) - CASES.keys():
        cli.error("Unknown case. Choose from " + ", ".join(CASES))
    args.output.mkdir(exist_ok=True)
    files = {}
    for case in args.cases or CASES:
        target=args.output/(case+".tar.xz")
        archive_group(args.records,target,[case+"-release",case+"-trial"])
        files[target.name]=dict(bytes=target.stat().st_size,sha256=sha256(target.read_bytes()).hexdigest())
    if set(files) == {c + ".tar.xz" for c in CASES}:
        target=args.output/"explicit-trial.tar.xz"
        archive_group(args.records,target,["explicit-trial"])
        files[target.name]=dict(bytes=target.stat().st_size,sha256=sha256(target.read_bytes()).hexdigest())
        (HERE/"archives.json").write_text(json.dumps(files,indent=2)+"\n")
