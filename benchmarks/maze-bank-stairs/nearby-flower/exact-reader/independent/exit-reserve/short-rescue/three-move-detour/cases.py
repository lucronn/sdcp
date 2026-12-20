"""Exercise the two notebook rules on the actual first differing JPEGs and charge boundary."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
QUAL = HERE.parent / "qualification"
READ = run_path(str(QUAL.parents[6] / "maze-exits/maze_pixels.py"))["read_picture"]
LOAD = run_path(str(QUAL / "partial-readings/replay.py"))["LOAD_PLAYER"]


def check(parent, candidate, kit, runtime):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert all(sha256(book.read_bytes()).hexdigest() == ids[role] for role, book in (("parent", parent), ("candidate", candidate)))
    books = [json.loads(b.read_bytes()) for b in (parent, candidate)]
    assert [c for c in books[0]["cells"] if c["id"] != "agent"] == [c for c in books[1]["cells"] if c["id"] != "agent"]
    prior, trial = [LOAD(book, kit, runtime) for book in (parent, candidate)]
    return evaluate(prior.bank_adjacent_stairs, trial.bank_adjacent_stairs, prior.flower_intercept_board)


def evaluate(previous_rule, trial_rule, intercept_board):
    readings = []
    for board in ("april-17", "april-regression", "september-regression"):
        summary = json.loads((QUAL / (board + ".json")).read_bytes())
        turn = summary["comparison"]["first_changed_reply_on_shared_picture"]
        with tarfile.open(QUAL / (board + "-candidate.tar.xz")) as archive:
            jpeg = archive.extractfile(f"fork-{turn['frame']}.jpg").read()
        assert sha256(jpeg).hexdigest() == turn["jpeg_sha256"]
        cells, hud = READ(BytesIO(jpeg))
        at, stairs, proposed = cells.index("@"), cells.index(">"), turn["parent_key"]
        blocked = tuple(2 if tile == stairs else int(c == "#") for tile, c in enumerate(cells))
        walks, chance = intercept_board(blocked)
        destination = next(i for i, key in walks[at] if key == proposed)
        support = {h: round(max(chance(destination, i, h) for i, c in enumerate(cells) if c == "f"), 6) for h in (2, 3)}
        cases = {}
        for charge in sorted({7, 8, hud["battery"]}):
            args = cells, at, stairs, charge, proposed
            old, new = previous_rule(*args), trial_rule(*args)
            assert old == turn["trial_key"]
            expected = proposed if board == "april-17" and charge >= 8 else old
            assert new == expected
            cases[charge] = dict(before=old, after=new)
        readings.append(dict(date=summary["day"], frame=turn["frame"], jpeg_sha256=turn["jpeg_sha256"],
                             charge=hud["battery"], proposed=proposed, catch_support=support, arrows_by_charge=cases))
    return readings


if __name__ == "__main__":
    if len(sys.argv) == 1:
        from rules import previous_stairs, trial_stairs, flower_intercept_board
        result = evaluate(previous_stairs, trial_stairs, flower_intercept_board)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("parent", "candidate", "kit", "runtime"):
            parser.add_argument(name, type=Path)
        result = check(**vars(parser.parse_args()))
    print(json.dumps(result, indent=2))
