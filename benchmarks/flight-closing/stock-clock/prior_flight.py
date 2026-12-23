"""Compare the released flight with the archived stock circuit on the same public seed."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile


def compare(archive, flight):
    prefix = "games/asteroid_capitalist/"
    with tarfile.open(archive) as bundle:
        previous = json.load(bundle.extractfile(prefix+"practice.json"))
        old = {r["frame"]:r for r in map(json.loads,bundle.extractfile(prefix+"turns.jsonl"))}
        retained = {}
        for stem in ("last-hud","last-result"):
            key = sha256(bundle.extractfile(prefix+stem+".jpg").read()).hexdigest()
            details = json.load(bundle.extractfile(prefix+stem+".json"))
            assert old[details["frame"]]["image_sha256"] == key
            retained[stem] = {"frame":details["frame"],"sha256":key}
    current = json.loads((flight/"practice.json").read_bytes())
    new = {r["frame"]:r for r in map(json.loads,(flight/"turns.jsonl").read_bytes().splitlines())}
    assert (previous["game"],previous["seed"],previous["minutes"]) == (current["game"],current["seed"],current["minutes"])
    shared = sorted(old.keys() & new.keys())
    matches = {}
    for name,fields in (("pictures",("image_sha256",)),("controls",("tool","params")),
                        ("readings",("menu","ships","cash","result_cash"))):
        different = [k for k in shared if any(old[k].get(field) != new[k].get(field) for field in fields)]
        matches[name] = {"matching":len(shared)-len(different),"first_different_frame":different[0] if different else None}
    for picture in retained.values():
        row = new.get(picture["frame"])
        picture["matched_current"] = bool(row and row["image_sha256"] == picture["sha256"])
    return {"earlier_archive_sha256":sha256(archive.read_bytes()).hexdigest(),"earlier_notebook":previous["notebook_sha256"],
            "released_notebook":current["notebook_sha256"],"seed":current["seed"],"shared_decisions":len(shared),
            "missing_in_earlier":sorted(new.keys()-old.keys()),"missing_in_current":sorted(old.keys()-new.keys()),
            "matches":matches,"earlier_photographs":retained,"earlier_earnings":previous["flight_earnings"],
            "current_earnings":current["flight_earnings"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier_archive",type=Path)
    cli.add_argument("flight",type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.earlier_archive,args.flight),indent=2,allow_nan=False))
