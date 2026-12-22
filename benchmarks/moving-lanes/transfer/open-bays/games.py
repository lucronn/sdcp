"""Recalculate arrivals and compare the two live players on the May and July courses."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "multiple-frogs"), str(HERE.parent / "river-edges"), str(HERE.parent)]
from score import score
from occupied import changes
from check_games import opening_traffic
from finish import final_landing

BOOKS = {
    "earlier": ("river-edge-1.ipynb", "9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828"),
    "revised": ("aim-bay-1.ipynb", "0511c8299a78cab77f9be41199ff30b76356754f5f96dca5d38050627db1d512"),
}
COURSES = {
    "may": ("edge-1-may", "aim-1-may", "2027-05-17", "may-bridge-relay"),
    "july": ("baseline-aim-july", "aim-1-july", "2027-07-23", "open-bays-jul23"),
}


def first_difference(earlier, revised):
    def moves(folder):
        turns = (folder / "turns.jsonl").read_bytes().splitlines()
        return {t["frame"]: [t["tool"], t["params"]] for t in map(json.loads, turns)}
    a, b = moves(earlier), moves(revised)
    shared = sorted(a.keys() & b.keys())
    different = [f for f in shared if a[f] != b[f]]
    first = None
    if different:
        f = different[0]
        first = {"frame": f, "seconds": f / 20, "earlier": a[f], "revised": b[f]}
    return {"shared": len(shared), "same": len(shared) - len(different), "first_difference": first}


def compare(root, notebooks, courses):
    for name, expected in BOOKS.values():
        assert sha256((notebooks / name).read_bytes()).hexdigest() == expected
    games = {}
    for course, (old, new, day, salt) in COURSES.items():
        if course not in courses:
            continue
        results = {}
        for role, name in (("earlier", old), ("revised", new)):
            game = root / name
            run = json.loads((game / "practice.json").read_bytes())
            assert (run["practice_date"], run["practice_seed_salt"]) == (day, salt)
            pictured = changes(game)
            results[role] = {"route": score(game, BOOKS[role][1]), "occupied": pictured,
                             "final_landing": final_landing(game, pictured)}
        for field in ("seed", "opening"):
            assert results["earlier"]["route"][field] == results["revised"]["route"][field]
        results["controls"] = first_difference(root / old, root / new)
        games[course] = results
    if len(games) == 2:
        games["initial_traffic_between_courses"] = opening_traffic(root / COURSES["may"][0], root / COURSES["july"][0])
    return games


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("--notebooks", type=Path)
    parser.add_argument("--course", choices=tuple(COURSES), action="append")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    measured = compare(args.originals, args.notebooks or args.originals / "notebooks", args.course or COURSES)
    if args.check:
        assert measured == json.loads(args.check.read_bytes())
        print("Reproduced the first attempts on both courses.")
    else:
        print(json.dumps(measured, indent=2))
