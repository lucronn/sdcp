"""Recompute the candidate on the two original camera histories and both queued second replies."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def compare(health, roots, players):
    sys.path.insert(0, str(health / "rejoined-turn-exchange"))
    from choices import IDS, SUITE, original
    from pair import inspect, read

    sys.path[:0] = [str(players / "trial"), str(players / "kit")]
    import agent

    ids = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids["trial"]["agent"]
    )
    choices = read(health / "rejoined-turn-exchange/choices.json")
    data = {}
    for role, root in roots.items():
        data[role] = {}
        for road, description in SUITE["roads"].items():
            src = original(root, role, road) / (road + "-trial")
            receipt = read(src / "practice.json")
            assert receipt["notebook_sha256"] == IDS[role]["notebook"]
            replay = inspect(src, "trial", replay_only=True)
            assert len(replay["choices"]) == 599
            observed = {}
            for frame in description["frames"]:
                target = choices[road][str(frame)]
                (row,) = [r for r in replay["choices"] if r["frame"] == frame]
                assert row["image"] == target[role]["picture"]
                matched = [
                    r
                    for r in ("release", "trial")
                    if row["choice"] == target[r]["action"]
                ]
                if frame == 96:
                    assert matched == ["trial"]
                if frame == 1740:
                    assert matched == ["release"]
                observed[str(frame)] = dict(
                    picture=row["image"], action=row["choice"], matches=matched
                )
            data[role][road] = observed
    return data


if __name__ == "__main__":
    import json

    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("stripe", "edge", "players"):
        p.add_argument(arg, type=Path)
    p.add_argument("--health", type=Path, default=HERE.parent)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = compare(
        a.health.resolve(),
        dict(release=a.stripe.resolve(), trial=a.edge.resolve()),
        a.players.resolve(),
    )
    dest = HERE / "camera-choices.json"
    if a.check:
        assert json.loads(dest.read_bytes()) == result
    else:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    print(
        {
            k: {n: {t: r["matches"] for t, r in f.items()} for n, f in by.items()}
            for k, by in result.items()
        }
    )
