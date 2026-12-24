"""Store original practice evidence, and record the digest of each downloadable bundle."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
archive_group = run_path(str(HERE.parents[1] / "one-new-light/archive.py"))["archive_group"]
CASES = ("easy","hard","wide-easy","wide-hard")


def package(root, output):
    output.mkdir(parents=True,exist_ok=True)
    groups = {
        "mac-development": ["development-selected","development-previous","desktop-selected",
                            "desktop-previous","click-only","menu-dev-draft","menu-dev-hard-draft"],
        "mac-clipped": ["clipped-trial"],
        "mac-regression": ["regression-"+case for case in ("only-new","show-all","ambiguous")],
    }
    for case in CASES:
        groups["mac-"+case] = [case+"-"+role for role in ("selected","previous","trial")]
    for name,folders in groups.items():
        archive_group(root,output/(name+".tar.xz"),folders)


def inventory(folder):
    return {f.name: {"bytes":f.stat().st_size,"sha256":sha256(f.read_bytes()).hexdigest()}
            for f in sorted(folder.glob("*.tar.xz"))}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--inventory",action="store_true")
    args = cli.parse_args()
    if args.inventory:
        print(json.dumps(inventory(args.output),indent=2))
    else:
        package(args.root,args.output)
