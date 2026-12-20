"""Install a qualified notebook and check the selected registry path with the existing contest tools."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preview", "install", "snapshot"))
    parser.add_argument("host", choices=("mac", "linux"))
    for name in ("project", "work", "proof"):
        parser.add_argument(name, type=lambda arg: Path(arg).resolve())
    parser.add_argument("--registry-tools", type=Path, help="Directory containing the staged registry helpers on the VM")
    args = parser.parse_args()
    benchmarks = HERE.parents[7]
    selector = args.registry_tools or benchmarks / "unfamiliar-paddle"
    snapshots = args.registry_tools or benchmarks / "growing-trail/long-games"
    prefix = "food-and-stairs"
    if args.mode == "snapshot":
        receipt = run_path(str(snapshots / "check_selection.py"))["snapshot"](
            args.project, args.host, prefix, args.work / "selected" / "rebuilt-current.ipynb")
    else:
        receipt = run_path(str(selector / "select_notebook.py"))["register"](
            args.project, args.work / "candidate.ipynb", args.work / "suite/candidate-project",
            args.work / args.host / "ordinary", args.proof, args.host, args.mode == "preview",
            identity_file="release-identity.json", stage_file="release-identity.json",
            module="jpeg_rows.py", receipt_prefix=prefix)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
