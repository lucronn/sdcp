"""Reconcile the two arrows with their public receipts, pictures, and the first new floor."""

import argparse
from collections import defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "maze-pickup-text" / "standing-text"
sys.path.insert(0, str(HERE.parent / "maze-exits"))
from maze_pixels import read_picture

sys.path.insert(0, str(HERE.parent / "maze-adjacent-batteries"))
from route_oracle import best_exit

OFFSETS = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}
STATIC = str.maketrans("@f", "..")


def packed(file):
    return json.loads(gzip.decompress(file.read_bytes()))


def action(row):
    return row["tool"], row["params"].get("key")


def corrected(row):
    board = list(row["raw"])
    for change in row["corrections"]:
        assert board[change["index"]] == change["raw"]
        board[change["index"]] = change["value"]
    return "".join(board)


def received(row, tool):
    receipt = row["previous"]
    frame = row["frame"]
    run, got = receipt.get("run_frame"), receipt.get("received_frame")
    return (
        receipt.get("tool") == tool
        and receipt.get("frame") == frame
        and receipt.get("ok") is True
        and type(run) is int
        and type(got) is int
        and frame - 4 < run <= got <= frame
        and not any(receipt.get(k) for k in ("error", "notice", "replaced", "dropped"))
    )


def validate_window(rows, first_key, second_key, middle, stairs):
    """Return the first pictured new floor, allowing ordinary waits before either arrow."""
    start = rows[0]
    board = corrected(start)
    hud = start["hud"] or {}
    if (
        action(start) != ("press_key", first_key)
        or first_key not in OFFSETS
        or second_key not in OFFSETS
    ):
        return
    if (
        not hud
        or board.count("@") != 1
        or board.count(">") != 1
        or stairs != board.index(">")
    ):
        return
    p = board.index("@")
    if (
        p + OFFSETS[first_key] != middle
        or middle + OFFSETS[second_key] != stairs
        or board[middle] != "."
        or abs(p % 30 - middle % 30) > 1
        or abs(stairs % 30 - middle % 30) > 1
    ):
        return
    food, level, charge = hud["nutrients"], hud["floor"], hud["battery"]
    second = None
    mid = None
    for i, row in enumerate(rows[1:], 1):
        prior = rows[i - 1]
        if row["frame"] != prior["frame"] + 4 or not received(row, prior["tool"]):
            return
        b = corrected(row)
        h = row["hud"] or {}
        if (
            b.count("@") != 1
            or b.count(">") != 1
            or h.get("nutrients") != food
            or h.get("score") != h.get("floor", 0) * food
        ):
            return
        if h["floor"] == level + 1:
            if (
                mid is None
                or second is None
                or h["battery"] != charge - 2
                or b.translate(STATIC) == board.translate(STATIC)
            ):
                return
            return dict(
                start=start["frame"],
                middle=mid,
                stair_arrow=second,
                arrival=row["frame"],
                duration_frames=row["frame"] - start["frame"],
                floor_to=h["floor"],
                food=food,
                charge=h["battery"],
            )
        if h["floor"] != level or b.translate(STATIC) != board.translate(STATIC):
            return
        if b.index("@") == middle and h["battery"] == charge - 1:
            if mid is None:
                mid = row["frame"]
        elif not (mid is None and b.index("@") == p and h["battery"] == charge):
            return
        if action(row) == ("press_key", second_key) and second is None:
            second = row["frame"]
        elif action(row) != ("skip", None):
            return


def summary(run, notebook, source):
    r = run["receipt"]
    rows = run["turns"]
    best = total = 0
    assert (r["notebook_sha256"], r["source_sha256"]) == (notebook, source)
    assert r["game_s"] == 120 and r["wall_capped_s"] is None and r["steps"] == 599
    assert not any(r[k] for k in ("agent_errors", "dropped", "refused"))
    assert [t["frame"] for t in rows] == list(range(4, 2400, 4))
    assert all(t["grid_frames"] == 4 for t in rows)
    for t in rows:
        h = t["hud"]
        if h and h["score"] == h["floor"] * h["nutrients"]:
            best = max(best, h["score"])
        total += best
    assert best == r["practice_score"]["value"] and run["parquet"] == [r["gateway_row"]]
    return dict(
        peak=best,
        running_best_sum=total,
        average_running_best=round(total / len(rows), 4),
        decisions=len(rows),
    )


class Pictures:
    def __init__(self, sources, destination=None):
        self.sources = sources
        self.destination = destination or HERE / "pictures"
        self.files = {}

    @lru_cache(maxsize=256)
    def get(self, digest):
        fname = digest + ".jpg"
        places = [
            self.destination,
            HERE / "pictures",
            HERE.parent / "maze-pickup-text/pictures",
            HERE.parent / "maze-adjacent-batteries/pictures",
        ]
        for directory in places:
            path = directory / fname
            if path.is_file():
                break
        else:
            if not self.sources:
                raise FileNotFoundError(fname)
            origin = next(
                (d / fname for d in self.sources if (d / fname).is_file()), None
            )
            if origin is None:
                raise FileNotFoundError(fname)
            path = places[0] / fname
            path.parent.mkdir(exist_ok=True)
            assert sha256(origin.read_bytes()).hexdigest() == digest
            shutil.copy2(origin, path)
        assert sha256(path.read_bytes()).hexdigest() == digest
        self.files[digest] = path
        return read_picture(path)

    def check(self, row):
        raw, hud = self.get(row["image_sha256"])
        assert raw == row["raw"] and hud == row["hud"]


def examine(month, before, after, idn, trace, pictures, *, practice_date=None):
    old = before["turns"]
    new = after["turns"]
    summaries = [
        summary(before, idn["selected"], idn["selected_agent"]),
        summary(after, idn["candidate"], idn["candidate_agent"]),
    ]
    for key in ("practice_date", "seed", "opening_layout"):
        assert before["receipt"][key] == after["receipt"][key]
    dates = {"march": "2026-03-11", "june": "2026-06-21", "august": "2026-08-23"}
    assert after["receipt"]["practice_date"] == (practice_date or dates[month])
    found = next(
        (
            i
            for i, (a, b) in enumerate(zip(old, new, strict=True))
            if action(a) != action(b)
        ),
        None,
    )
    first = None
    if found is not None:
        same = all(
            a["image_sha256"] == b["image_sha256"]
            for a, b in zip(old[: found + 1], new[: found + 1], strict=True)
        )
        first = dict(
            frame=new[found]["frame"],
            matching_picture_prefix=same,
            selected=action(old[found]),
            trial=action(new[found]),
        )
    events = defaultdict(list)
    for item in trace:
        t = new[item["frame"] // 4 - 1]
        assert item["action"] == [t["tool"], t["params"]]
        events[item["origin"]].append(item)
    issued = 0
    results = []
    seconds = []
    for origin, items in sorted(events.items()):
        i = origin // 4 - 1
        a = new[i]
        initial = items[0]
        end = initial["end"]
        middle = initial["middle"]
        key = action(a)[1]
        stair = initial["arrow"]
        assert initial["frame"] == origin and not initial["sent"]
        sent = any(x["sent"] and x["frame"] == origin + 4 for x in items)
        event = dict(
            origin=origin,
            floor=initial["state"][0],
            middle_tile=middle,
            stairs=end,
            first_key=key,
            stair_key=stair,
            issued=sent,
        )
        if sent:
            issued += 1
            w = new[i : i + 4]
            arrival = validate_window(w, key, stair, middle, end)
            for row in w:
                pictures.check(row)
            board = corrected(a)
            charge = a["hud"]["battery"]
            assert best_exit(board, board.index("@"), end, charge) == (charge - 2, 2)
            assert best_exit(board, middle, end, charge - 1) == (charge - 2, 1)
            event["arrival"] = arrival
            event["participant_saw_middle"] = any(x["saw_middle"] for x in items)
            matched = []
            if arrival:
                for j, b in enumerate(old):
                    if (
                        b["hud"] != a["hud"]
                        or corrected(b) != corrected(a)
                        or action(b) != action(a)
                    ):
                        continue
                    cw = old[j : j + 6]
                    ordinary = validate_window(cw, key, stair, middle, end)
                    if ordinary:
                        for source in cw[: 1 + ordinary["duration_frames"] // 4]:
                            pictures.check(source)
                        matched.append(
                            dict(
                                **ordinary,
                                same_start_jpeg=b["image_sha256"] == a["image_sha256"],
                            )
                        )
            event["controls"] = matched
            durations = {x["duration_frames"] for x in matched}
            if arrival and len(durations) == 1:
                delta = (durations.pop() - arrival["duration_frames"]) / 20
                seconds.append(delta)
                event["seconds_saved"] = delta
        results.append(event)
    for run in (before, after):
        peak = run["receipt"]["practice_score"]["picture"]
        row = run["turns"][peak["frame"] // 4 - 1]
        assert (
            row["image_sha256"] == peak["sha256"]
            and row["hud"]["score"] == peak["score"]
        )
        pictures.check(row)
    verified = sum(
        bool(x.get("arrival") and x["participant_saw_middle"]) for x in results
    )
    return dict(
        selected=summaries[0],
        trial=summaries[1],
        first_different_move=first,
        planned=len(results),
        issued=issued,
        verified=verified,
        matched=len(seconds),
        saved_seconds=seconds,
        entrances=results,
    )


def report(sources=(), months=("march", "june")):
    idn = json.loads((HERE / "identity.json").read_bytes())
    foundation = json.loads((HERE / "foundation.json").read_bytes())
    pictures = Pictures(sources)
    reports = {}
    for month in months:
        control = (
            (HERE / (month + "-selected.json.gz"))
            if month == "august"
            else BASE / (month + ".json.gz")
        )
        if month in foundation["controls"]:
            assert (
                sha256(control.read_bytes()).hexdigest()
                == foundation["controls"][month]["journal"]
            )
        before = packed(control)
        after = packed(HERE / (month + "-trial.json.gz"))
        trace = [
            json.loads(l)
            for l in (HERE / (month + "-stair.jsonl")).read_bytes().splitlines()
        ]
        reports[month] = examine(month, before, after, idn, trace, pictures)
    dev = [reports[m] for m in ("march", "june") if m in reports]
    matched = [x for r in dev for x in r["saved_seconds"]]
    checks = dict(
        both_layouts=len(dev) == 2,
        four_or_more_faster=sum(x > 0 for x in matched) >= 4,
        faster_on_each_layout=all(any(t > 0 for t in r["saved_seconds"]) for r in dev),
        every_issued_arrived=all(r["verified"] == r["issued"] for r in dev),
        median_saves_one_turn=bool(matched and median(matched) >= 0.2),
        neither_peak_lower=all(
            r["trial"]["peak"] >= r["selected"]["peak"] for r in dev
        ),
        higher_combined_average=sum(
            r["trial"]["running_best_sum"] - r["selected"]["running_best_sum"]
            for r in dev
        )
        > 0,
    )
    result = dict(
        games=reports,
        criteria=checks,
        development_qualified=all(checks.values()),
        original_pictures=len(pictures.files),
    )
    if "august" in reports:
        holdout = reports["august"]
        checks = dict(
            observed_faster_entrance=any(t > 0 for t in holdout["saved_seconds"]),
            every_issued_arrived=holdout["verified"] == holdout["issued"],
            peak_preserved=holdout["trial"]["peak"] >= holdout["selected"]["peak"],
            average_preserved=holdout["trial"]["running_best_sum"]
            >= holdout["selected"]["running_best_sum"],
        )
        result["holdout_criteria"] = checks
        result["holdout_qualified"] = all(checks.values())
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--collect", nargs="*", type=Path, default=[])
    p.add_argument("--holdout", action="store_true")
    args = p.parse_args()
    print(
        json.dumps(
            report(
                args.collect,
                ("march", "june", "august") if args.holdout else ("march", "june"),
            ),
            indent=2,
        )
    )
