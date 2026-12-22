"""Score the published first attempts from the organizer's original pictures and receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "open-bays"), str(HERE.parent / "river-edges/full-clock")]
from games import score, changes, final_landing, first_difference
from compare import records, letters

BOOKS = {
    "earlier": ("fast-steering-1.ipynb", "72eac4105f32ad1e373b006dbab2b52117107f7f7a135a541f4350402c7dbcaa"),
    "trial": ("connected-water-2.ipynb", "2e50e591a98ef489e55d8edbcf83d1b8e5308074ab853f3b676dc74421a3b251"),
}
COURSES = {
    "may": ("2027-05-17", "may-bridge-relay"),
    "july": ("2027-07-23", "open-bays-jul23"),
    "august": ("2027-08-31", "onward-aug31"),
}


def banners(game, frames):
    templates = {"Game Over": letters(HERE.parent / "multiple-frogs/fresh-game-over.jpg"),
                 "You Win!": letters(HERE.parent / "open-bays/five-home.jpg")}
    seen = []
    for frame, digest in sorted(frames.items()):
        marks = letters(game / "pictures" / (digest + ".jpg"))
        label = "no banner"
        if marks.sum() > 250:
            matches = [key for key, mask in templates.items() if (marks & mask).sum() / (marks | mask).sum() >= .90]
            label = matches[0] if len(matches) == 1 else "other lettering"
        if not seen or seen[-1]["text"] != label:
            seen.append({"seconds": frame / 20, "text": label, "jpeg": digest})
    return seen


def game_result(game, course, role):
    _, pin = BOOKS[role]
    raw = json.loads((game / "practice.json").read_bytes())
    assert (raw["practice_date"], raw["practice_seed_salt"]) == COURSES[course]
    route = score(game, pin)
    occupied = changes(game)
    frames, _, _ = records(game)
    return {"route": route, "occupied": occupied, "winning_landing": final_landing(game, occupied),
            "banner_changes": banners(game, frames)}


def compare_course(root, course, notebooks):
    for name, digest in BOOKS.values():
        assert sha256((notebooks / name).read_bytes()).hexdigest() == digest
    early = root / ("combined-live-may" if course == "may" else "onward-earlier-" + course)
    trial = root / ("onward-trial-" + course)
    first, later = game_result(early, course, "earlier"), game_result(trial, course, "trial")
    assert first["route"]["seed"] == later["route"]["seed"]
    return {"course": course, "earlier": first, "trial": later,
            "same_opening": first["route"]["opening"] == later["route"]["opening"],
            "shared_controls": first_difference(early, trial)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("course", choices=COURSES)
    cli.add_argument("--notebooks", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = compare_course(args.originals, args.course, args.notebooks or args.originals / "notebooks")
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("Confirmed both original games.", args.course)
    else:
        print(json.dumps(result, indent=2))
