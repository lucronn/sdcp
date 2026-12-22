"""Score both first attempts on each 90-second course from the original game files."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from score import score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_games import opening_traffic

NOTEBOOKS = {
    "old": ("painted-6.ipynb", "32cd068f968686570d37e81cc1d364ec38403ac4d8bd63b5d2ed78a05fc2659b"),
    "new": ("multiple-1.ipynb", "606f0474e4accfd4213e1a177a0223f3d48c4cf753783e0caec575198125bda3"),
}
COURSES = {
    "march": ("2027-03-11", "independent-bridge-mar11"),
    "may": ("2027-05-17", "may-bridge-relay"),
}


def compare(root):
    for name, expected in NOTEBOOKS.values():
        assert sha256((root / "notebooks" / name).read_bytes()).hexdigest() == expected
    games = {}
    for course, (day, salt) in COURSES.items():
        for version, (_, notebook) in NOTEBOOKS.items():
            name = f"{version}-{course}-90"
            actual = json.loads((root / name / "practice.json").read_bytes())
            assert (actual["practice_date"], actual["practice_seed_salt"]) == (day, salt)
            games[name] = score(root / name, notebook)
        old, new = (f"{v}-{course}-90" for v in NOTEBOOKS)
        for key in ("seed", "opening"):
            assert games[old][key] == games[new][key]
        traffic = opening_traffic(root / old, root / new)
        assert all(not any(lanes) for lanes in traffic["differing_by_more_than_40_rgb_levels"])
    fresh = opening_traffic(root / "old-march-90", root / "old-may-90")
    return {"games": games, "opening_traffic_across_courses": fresh}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = compare(args.root)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("Reproduced the four scorecards and matched each pair's opening traffic.")
    else:
        print(json.dumps(result, indent=2))
