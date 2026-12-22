"""Reconcile the two flight cameras, their retry acknowledgments, and independently counted gates."""

from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import commands, differences
from referee import check, read_scene
from scoreboard import read_score

PINS = json.loads((HERE / "protocol.json").read_text())


def read(path):
    return json.loads(path.read_bytes())


def frames(folder):
    return {
        round(t * 20): k for p in read(folder / "pictures.json") for t, k in p["recent"]
    }


def compare_until(first, second, last):
    def keys(folder):
        return [
            (c["frame"], c["tool"], c["params"])
            for c in commands(folder)
            if c["frame"] <= last
        ]

    a, b = frames(first), frames(second)
    return dict(
        controls=sum(i == j for i, j in zip(keys(first), keys(second), strict=True)),
        frames=sum(a[f] == b[f] for f in range(1, last + 1)),
    )


def recovery(folder, trial, released, first_loss):
    shots = frames(folder)
    packets = read(folder / "pictures.json")
    turns = commands(folder)
    reference = {row["frame"]: row for row in commands(released)}
    shared_start, requests = [], []
    for i, row in enumerate(turns):
        if (
            row["tool"] != "press_key"
            or row["params"].get("key", "").lower() != "space"
        ):
            continue
        frame = row["frame"]
        old = reference[frame]
        if frame < first_loss and all(
            row[k] == old[k] for k in ("tool", "params", "image_sha256")
        ):
            shared_start.append(frame)
            continue
        jpeg = folder / "pictures" / (shots[frame] + ".jpg")
        _, _, over = read_scene(jpeg.read_bytes())
        ack = turns[i + 1]["previous"] if i + 1 < len(turns) else {}
        requests.append(
            dict(
                frame=frame,
                picture=shots[frame],
                over=bool(over),
                acknowledged=bool(ack.get("ok") and ack.get("tool") == "press_key"),
                applied=ack.get("run_frame"),
                held_at_request=packets[i]["held"]["keys"],
                next_held_keys=packets[i + 1]["held"]["keys"]
                if i + 1 < len(packets)
                else None,
                following_held_keys=packets[i + 2]["held"]["keys"]
                if i + 2 < len(packets)
                else None,
            )
        )
    sessions = []
    for request in requests:
        if not (request["acknowledged"] and request["over"]):
            continue
        at = request["applied"]
        ended = max(
            (e["frame"] for e in trial["endings"] if e["frame"] <= at), default=None
        )
        start = reset = last = None
        next_loss = next(
            (e["frame"] for e in trial["endings"] if e["frame"] > at), None
        )
        until = next_loss or max(shots) + 1
        loss_pictures = 0
        visible_scores = set()
        for frame in range(at, until):
            jpeg = (folder / "pictures" / (shots[frame] + ".jpg")).read_bytes()
            plane, _, over = read_scene(jpeg)
            loss_pictures += bool(over)
            score = read_score(jpeg)
            if score is not None:
                visible_scores.add(score)
            if over or not plane:
                continue
            if score == 0 and reset is None:
                reset = dict(frame=frame, picture=shots[frame])
            if reset and score is not None and score > 0:
                if start is None:
                    start = dict(frame=frame, picture=shots[frame], score=score)
                last = dict(frame=frame, picture=shots[frame], score=score)
        passages = [
            p["after"]["frame"]
            for p in trial["passages"]
            if at < p["after"]["frame"] < until
        ]
        sessions.append(
            dict(
                loss_frame=ended,
                pictures_inspected=until - at,
                pictures_showing_game_over=loss_pictures,
                visible_scores=sorted(visible_scores),
                applied=at,
                delay_s=(at - ended) / 20 if ended else None,
                reset=reset,
                first_positive=start,
                last_positive=last,
                flight_s=(last["frame"] - start["frame"]) / 20 if last and start else 0,
                gates=passages,
            )
        )
    return dict(shared_start_frames=shared_start, requests=requests, sessions=sessions)


def analyze(games, archive, cases):
    comparisons = {}
    historic = compare_until(archive / "B-released", games / "B-released", 896)
    for case in cases:
        course = PINS["cases"][case]
        old, trial = [
            check(games, case, role, PINS[role], course=course)
            for role in ("released", "trial")
        ]
        first, second = [games / (case + "-" + role) for role in ("released", "trial")]
        assert old["seed"] == trial["seed"]
        end = old["endings"][0]["frame"] if old["endings"] else 896
        same = compare_until(first, second, end)
        recovery_log = recovery(second, trial, first, end if old["endings"] else 897)
        requests, sessions = recovery_log["requests"], recovery_log["sessions"]
        matched = same == {"controls": end // 4, "frames": end}
        if old["endings"]:
            matched &= bool(
                trial["endings"] and old["endings"][0] == trial["endings"][0]
            )
        else:
            matched &= not trial["endings"] and not requests
        clean = all(
            v["clean"] and v["drawn"] == 900 and v["camera_frames"] == 896
            for v in (old, trial)
        )
        losses = [session["loss_frame"] for session in sessions]
        valid_retries = (
            all(r["over"] and r["acknowledged"] for r in requests)
            and None not in losses
            and len(set(losses)) == len(requests)
        )
        passed = clean and matched and valid_retries and trial["gates"] >= old["gates"]
        if case == "B":
            passed = (
                passed
                and historic == {"controls": 224, "frames": 896}
                and bool(sessions)
            )
            if sessions:
                second_life = sessions[0]
                passed &= (
                    second_life["loss_frame"] == end
                    and second_life["delay_s"] <= 1.2
                    and second_life["flight_s"] >= 8
                    and len(second_life["gates"]) >= 1
                )
        comparisons[case] = dict(
            released=old,
            trial=trial,
            compared_through=end,
            identical=same,
            first_change=differences(first, second),
            **recovery_log,
            passed=bool(passed),
        )
    routes = [row["released"]["approaches"] for row in comparisons.values()]
    distinct = all(
        any(
            abs(a["upper"] - b["upper"]) > 2 or abs(a["lower"] - b["lower"]) > 2
            for a, b in zip(left, right)
        )
        for left, right in combinations(routes, 2)
    )
    return dict(
        courses=comparisons,
        historical_october=historic,
        qualifies_for_packaging=set(cases) == set(PINS["cases"])
        and distinct
        and all(row["passed"] for row in comparisons.values()),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("archive", type=Path)
    cli.add_argument("cases", nargs="+", choices=PINS["cases"])
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = json.loads(json.dumps(analyze(args.games, args.archive, args.cases)))
    if args.write:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "results.json")
    for case, row in result["courses"].items():
        print(
            case,
            "passed",
            row["passed"],
            "same through first flight",
            row["identical"],
            "gates by life",
            row["trial"]["attempts_with_crossings"],
            "requests",
            row["requests"],
            "second flights",
            row["sessions"],
            flush=True,
        )
