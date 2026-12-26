"""Pack or independently recount both sides of all thirteen Mac matches."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import tarfile
from compare import compare, HERE


def pack(root, output):
    cases = json.loads((HERE.parent / "cases.json").read_bytes())
    names = {case["name"] + suffix for case in cases for suffix in ("-before", "-after")}
    names.update(("dev-3", "independent-pilot", "endurance-calibration", "endurance-previous", "endurance-new"))
    return run_path(str(HERE.parents[1] / "pack_cameras.py"))["pack"](root, output, names)


def recount(bundle, kit):
    with TemporaryDirectory() as path, tarfile.open(bundle) as archive:
        archive.extractall(path, filter="data")
        measured = compare(Path(path), kit)
        endurance = run_path(str(HERE / "endurance.py"))["check"]
        if endurance(Path(path), kit) != json.loads((HERE / "endurance.json").read_bytes()):
            raise ValueError("Endurance result differs from the published archive")
    if measured != json.loads((HERE / "results.json").read_bytes()):
        raise ValueError("Results differ from the published archive")
    return {"matches":len(measured["courses"]),"passed":measured["trial_passed"]}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="command",required=True)
    for name in ("pack","recount"):
        cmd=commands.add_parser(name)
        for arg in (("records","output") if name=="pack" else ("archive","kit")):
            cmd.add_argument(arg,type=Path)
    args=cli.parse_args()
    result=pack(args.records,args.output) if args.command=="pack" else recount(args.archive,args.kit)
    print(json.dumps(result))
