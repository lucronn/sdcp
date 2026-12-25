"""Check the first answer through the two pinned notebook servers on the original recordings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def run(games, dest, source, kit, before, after):
    sys.path[:0] = [str(HERE.parent), str(source), str(kit)]
    from first_cue import first_cue
    books = {"before": before, "after": after}
    for role, pin in (("before", HERE.parent / "release.json"), ("after", HERE / "candidate.json")):
        assert sha256(books[role].read_bytes()).hexdigest() == json.loads(pin.read_bytes())["notebook"]
    result = first_cue(games, dest, source, kit, books)
    first = result["cases"][0]["moves"][:4]
    for row in result["cases"]:
        assert row["moves"][:4] == first and row["moves"][-1]["frame"] == 20
        early = (row["camera"] == "trial") != row["one_picture_exchanged"]
        expected = ["click", {"x": 610, "y": 372}] if early or row["player"] == "after" else ["skip", {}]
        assert row["moves"][-1]["action"] == expected
    print("All eight registered prefixes and first answers match")


if __name__ == "__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
