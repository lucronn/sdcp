"""Compare the first listed board on two live hosts, using their own organizer cameras."""

import argparse
import json
from pathlib import Path

from measure import Game, HERE, Reader, outcome


def compare():
    paths = [HERE / os / "f/trial" for os in ("linux", "mac")]
    scores = [outcome(p, Reader()) for p in paths]
    a, b = [Game(p) for p in paths]
    assert a.practice["seed"] == b.practice["seed"]
    assert a.practice["notebook_sha256"] == b.practice["notebook_sha256"]
    common = sorted(a.clock.keys() & b.clock.keys())
    controls = [{r["frame"]:(r["tool"], r["params"]) for r in game.turns} for game in (a,b)]
    left, right = controls
    shared = sorted(left.keys() & right.keys())
    different = next((f for f in shared if left[f]!=right[f]), None)
    return dict(board="f", seed=a.practice["seed"], shared_camera_frames=len(common),
                identical_camera_frames=sum(a.clock[f]==b.clock[f] for f in common),
                first_different_picture=next((f for f in common if a.clock[f]!=b.clock[f]),None),
                delivered_decisions=[len(a.turns),len(b.turns)], shared_decisions=len(shared),
                identical_controls=sum(left[f]==right[f] for f in shared), first_different_control=different,
                final_open=[s["final_open"] for s in scores], win_seconds=[s["win_seconds"] for s in scores])


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    report=compare()
    target=HERE/"portability.json"
    if args.write:
        target.write_text(json.dumps(report,indent=2)+"\n")
    else:
        assert report == json.loads(target.read_bytes())
    print(report)
