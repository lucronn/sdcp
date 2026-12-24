"""Compare both notebooks' saved organizer records and pictured scores."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "crate-pushing/goal-check"))
from roster import compare_circuits, read_circuit


def compare(root):
    identities = json.loads((HERE.parent / "participants.json").read_bytes())
    previous = read_circuit(root / "release", identities["release"])
    selected = read_circuit(root / "trial", identities["trial"])
    return compare_circuits(previous, selected)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path)
    args = parser.parse_args()
    actual = compare(args.receipts)
    expected = json.loads((HERE / "mac-stock.json").read_bytes())
    if actual != expected["stock"] or not all(game["qualifies"] for game in actual.values()):
        raise SystemExit("The four Mac game comparisons did not match the qualification")
    print("Both notebooks matched all four games' controls, camera hashes and pictured scores.")
