"""Test whether the dispatch can activate on unrelated pictures or conflicting bindings."""

import argparse
import json
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
OTHER = HERE.parent / "racing-health/pictured-road"


def check(source, opening):
    sys.path.insert(0, str(source.resolve()))
    from agent import CaveManager, supports_cave_controls

    groups = json.loads((OTHER / "other-games.json").read_bytes())
    cases = json.loads((HERE / "cases.json").read_bytes())
    hashes = {s["sha256"] for group in groups.values() for s in group["sampled"]}
    assert len(hashes) == 32 and len(groups) == 4

    def route(jpeg, brief):
        if not supports_cave_controls(
            brief["controls"].lower(), brief["description"].lower()
        ):
            return None
        observation = SimpleNamespace(
            elapsed_s=0.2,
            frame=4,
            image=jpeg,
            last_action={},
            held={},
            info=dict(brief, width=1600, height=900),
        )
        return CaveManager().decide(observation, require_match=True)

    rejected = {}
    with tarfile.open(OTHER / "other-games.tar.gz") as archive:
        for case, brief in cases.items():
            count = 0
            for key in sorted(hashes):
                jpeg = archive.extractfile(key + ".jpg").read()
                assert sha256(jpeg).hexdigest() == key and route(jpeg, brief) is None
                count += 1
            rejected[case] = count
    jpeg = opening.read_bytes()
    assert all(route(jpeg, brief)[0] == "click" for brief in cases.values())
    base = cases["A"]
    conflicts = [
        dict(
            base,
            controls=base["controls"].replace(
                "Left-click a rock", "Right-click a rock"
            ),
        ),
        dict(base, controls=base["controls"].replace("Q, W, E or R", "1, 2, 3 or 4")),
        dict(
            base,
            controls=base["controls"].replace(
                "to place an item", "to scroll the camera"
            ),
        ),
        dict(base, description=base["description"] + " Do not excavate rock."),
    ]
    assert all(route(jpeg, brief) is None for brief in conflicts)
    return {
        "rejected": rejected,
        "groups": sorted(groups),
        "conflicts": len(conflicts),
        "opening_sha256": sha256(jpeg).hexdigest(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("opening", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = check(args.source, args.opening)
    dest = HERE / "negative.json"
    if args.write:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(dest.read_bytes())
    print(result)
