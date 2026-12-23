"""Read the original October scoreboard pictures and the organizer's saved results."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import compare


def check(root):
    identities = json.loads((HERE / "identity.json").read_bytes())
    result = compare(root / "released", root / "trial", root / "october-released",
                     root / "october-trial", 120, identities=identities)
    if result["release"]["pictured_date"] != "2027-10-19":
        raise ValueError("The pictured date differs from the registered October board")
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = check(args.root.resolve())
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
