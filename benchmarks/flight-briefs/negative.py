"""Offer the two flight briefs over 32 unrelated game pictures and test incompatible bindings."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
OTHER = HERE.parent / "racing-health/pictured-road"


def check(source, flight):
    sys.path.insert(0, str(source.resolve()))
    from agent import Agent
    groups = json.loads((OTHER / "other-games.json").read_bytes())
    cases = json.loads((HERE / "cases.json").read_bytes())
    ids = {c["sha256"] for group in groups.values() for c in group["sampled"]}
    assert len(groups) == 4 and len(ids) == 32
    rejected = {}
    with tarfile.open(OTHER / "other-games.tar.gz") as archive:
        for case in "AB":
            count = 0
            for key in sorted(ids):
                jpeg = archive.extractfile(key + ".jpg").read()
                assert sha256(jpeg).hexdigest() == key
                answer = Agent().choose(jpeg, cases[case])
                assert answer.reason == "unrecognized game" and not answer.keys and answer.point is None
                count += 1
            rejected[case] = count
    with flight.open("rb") as stream:
        real = stream.read()
    conflicts = [
        dict(cases["A"], description="Deliver supplies to the spacecraft. Do not destroy enemy craft."),
        dict(cases["A"], controls="Steer with IJKL. Aim with the pointer and hold the left mouse button to fire."),
        dict(cases["A"], controls="Steer with WASD. Aim with the pointer. Hold the left button to brake. Press the right button to fire."),
    ]
    assert Agent().choose(real, cases["A"]).reason == "Play"
    assert all(Agent().choose(real, brief).reason == "unrecognized game" for brief in conflicts)
    return dict(rejected=rejected, groups=sorted(groups), conflicting_briefs=len(conflicts),
                flight_picture=sha256(real).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("flight_opening", type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    result = check(a.source, a.flight_opening)
    path = HERE / "negative.json"
    if a.write:
        path.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(path.read_bytes())
    print(result)
