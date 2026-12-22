"""Compare the camera and held-key reports for the two preregistered October retry conditions."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pictured-retry"))
from measure_retry import check, commands, compare_until, read, recovery

PINS = read(HERE / "protocol.json")


def analyze(games, previous):
    old = previous / "B-released"
    loss = check(previous, "B", "released", PINS["released"], course=PINS["course"])[
        "endings"
    ][0]
    pair = {}
    for role in ("held", "neutral"):
        folder = games / ("B-" + role)
        score = check(games, "B", role, PINS[role], course=PINS["course"])
        found = recovery(folder, score, old, loss["frame"])
        through = compare_until(old, folder, loss["frame"])
        clock = (
            score["clean"] and score["drawn"] == 900 and score["camera_frames"] == 896
        )
        first = (
            through == {"controls": loss["frame"] // 4, "frames": loss["frame"]}
            and score["endings"][:1] == [loss]
            and sum(p["attempt"] == 1 for p in score["passages"]) == 5
        )
        ready = False
        evidence = None
        if len(found["requests"]) == len(found["sessions"]) == 1:
            request, session = found["requests"][0], found["sessions"][0]
            report = read(folder / "pictures.json")
            turns = commands(folder)
            releases = [
                dict(
                    frame=turn["frame"],
                    held=report[i]["held"]["keys"],
                    applied=turns[i + 1]["previous"]["run_frame"],
                    next_held=report[i + 1]["held"]["keys"],
                )
                for i, turn in enumerate(turns[:-1])
                if loss["frame"] <= turn["frame"] < request["frame"]
                and (turn["tool"], turn["params"]) == ("key_up", {"key": "w"})
            ]
            held = ["w"] if role == "held" else []
            matches = (
                request["over"]
                and request["acknowledged"]
                and request["held_at_request"] == held
                and set(request["next_held_keys"]) == set(held + ["Space"])
            )
            if role == "neutral":
                matches &= bool(releases) and all(
                    r["held"] == ["w"] and r["next_held"] == [] for r in releases
                )
            else:
                matches &= not releases
            ready = bool(clock and first and matches)
            evidence = dict(request=request, release_commands=releases, session=session)
        pair[role] = dict(
            clean_clock=clock,
            first_life=through,
            first_life_repeated=first,
            correct_condition=ready,
            request_count=len(found["requests"]),
            evidence=evidence,
            score=score,
            whole_run_against_release=compare_until(old, folder, 896),
        )
    matched = all(p["correct_condition"] for p in pair.values())
    if matched:
        held, neutral = [
            pair[role]["evidence"]["request"] for role in ("held", "neutral")
        ]
        matched = (
            held["frame"] == neutral["frame"]
            and abs(held["applied"] - neutral["applied"]) <= 1
        )
    nominees = []
    for role, item in pair.items():
        session = item["evidence"]["session"] if item["evidence"] else None
        if (
            matched
            and session
            and session["reset"]
            and session["flight_s"] >= 8
            and session["gates"]
        ):
            nominees.append(role)
    return dict(
        registered_pair=bool(matched),
        courses=pair,
        nominees=nominees,
        complete_pair=compare_until(games / "B-held", games / "B-neutral", 896),
        selected=PINS["released"],
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("previous", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    value = json.loads(json.dumps(analyze(args.games, args.previous)))
    if args.write:
        (HERE / "results.json").write_text(json.dumps(value, indent=2) + "\n")
    else:
        assert value == read(HERE / "results.json")
    print(
        "Comparable",
        value["registered_pair"],
        "Nominees",
        value["nominees"],
        "Whole pair",
        value["complete_pair"],
    )
    for role, item in value["courses"].items():
        print(role, item["evidence"], item["score"]["attempts_with_crossings"])
