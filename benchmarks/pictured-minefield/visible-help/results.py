"""Check the registered pair ordering, first different input, and release conditions."""

import argparse
import itertools
import json
from datetime import datetime

from play import ORDER
from score import GAMES, HERE, Game, Observer, load, outcome


def compare():
    observer = Observer(HERE)
    witness = observer.extra_clue
    original = Game(HERE / witness["game"])
    assert original.clock[witness["frame"]] == witness["picture"]
    x, y, right, bottom = witness["crop"]
    image = observer.image(original.jpegs[witness["picture"]])
    assert (observer.five == (image[y:bottom, x:right].max(axis=2) < 100)).all()
    scores = {}
    for name in GAMES:
        scores[name] = outcome(HERE / name, observer)
        assert scores[name] == load(HERE / name / "score.json")
    launches = [load(HERE / name / "launch.json") for name in ORDER]
    assert all(
        x["exit_code"] == 0 and x["game"] == n
        for n, x in zip(ORDER, launches, strict=True)
    )
    assert all(
        datetime.fromisoformat(a["ended"]) <= datetime.fromisoformat(b["started"])
        for a, b in itertools.pairwise(launches)
    )
    pairs = {}
    for board in "de":
        control, trial = [scores[r + "-" + board] for r in ("incumbent", "trial")]
        assert control["seed"] == trial["seed"]
        first_diff = None
        games = [Game(HERE / (role + "-" + board)) for role in ("incumbent", "trial")]
        for a, b in zip(games[0].turns, games[1].turns, strict=True):
            if (a["tool"], a["params"]) != (b["tool"], b["params"]):
                first_diff = {
                    "frame": a["frame"],
                    "picture_a": a["image_sha256"],
                    "picture_b": b["image_sha256"],
                    "control": [a["tool"], a["params"]],
                    "trial": [b["tool"], b["params"]],
                }
                break
        pairs[board] = {
            "seed": trial["seed"],
            "alone": control["peak_open"],
            "assisted": trial["peak_open"],
            "flags_placed": sum(
                m["kind"] == "help" and m["response"] is not None
                for m in trial["moves"]
            ),
            "proved": trial["proved_after_opening"],
            "needed_flags": trial["needed_flags"],
            "more": trial["peak_open"] > control["peak_open"],
            "won": trial["verified_win"],
            "clean": trial["clean"] and control["clean"],
            "checked_finish": trial["unread_frames"] == 0
            and trial["final_open"] is not None,
            "explained": trial["response_for_every_click"]
            and trial["unproved_after_opening"] == 0,
            "first_different_input": first_diff,
        }
    assert pairs["d"]["seed"] != pairs["e"]["seed"]
    qualified = all(
        p["more"] and p["clean"] and p["checked_finish"] and p["explained"]
        for p in pairs.values()
    ) and any(p["won"] for p in pairs.values())
    return {"pairs": pairs, "qualified_for_release_checks": qualified}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    report = compare()
    if args.record:
        (HERE / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    else:
        assert report == load(HERE / "results.json")
    print(json.dumps(report, indent=2))
