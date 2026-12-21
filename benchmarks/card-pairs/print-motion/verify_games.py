"""Reconstruct the original game pictures and compare the frozen grader with the visual review."""

import argparse
from io import BytesIO
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image
from moving_prints import moving_icons
from review_pictures import CARDS, HERE, ORDER, SHUFFLES, board_clicks, sources
from audit import measured_game, read
from pictured_matches import CENTERS, native_point, score


def full_square_evidence(archive, clock, clicks, expected, chooser):
    centers = [native_point(x, y, (840, 700)) for x, y in CENTERS]
    last = round(chooser["seconds"] * 20) - 1 if chooser else max(clock)
    evidence = []
    with tarfile.open(archive) as bundle:
        for first, second, a, b in sorted(expected):
            reuse = next(
                (t for t, cell in clicks if t > second and cell in (a, b)), last + 1
            )
            previous = None
            photos = []
            for t in range(second + 1, min(last, second + 120, reuse - 1) + 1):
                raw = bundle.extractfile("pictures/" + clock[t] + ".jpg").read()
                with Image.open(BytesIO(raw)) as picture:
                    empty = True
                    for cell in (a, b):
                        x, y = centers[cell]
                        square = picture.crop((x - 60, y - 60, x + 60, y + 60))
                        if any(lo < 215 or hi > 245 for lo, hi in square.getextrema()):
                            empty = False
                            break
                if empty and previous == t - 1:
                    photos = [[n / 20, clock[n]] for n in (previous, t)]
                    break
                previous = t if empty else None
            evidence.append(
                {"click_frames": [first, second], "cells": [a, b], "pictures": photos}
            )
    return evidence


def score_game(name, identity, labels, archive):
    folder, base = sources(name)
    original, turns, clock = measured_game(
        name, identity, archive, folder=folder, base=base, shuffles=SHUFFLES
    )
    result = score(archive, native_faces=True, center_native=True, icons=moving_icons)
    clicks = board_clicks(turns, (840, 700))
    attempts = list(zip(clicks[::2], clicks[1::2]))
    assert len(attempts) == len(labels) and all(type(x) is bool for x in labels)
    expected = {
        (left[0], right[0], left[1], right[1])
        for (left, right), match in zip(attempts, labels, strict=True)
        if match
    }

    def credits(matches):
        return {(*m["click_frames"], *m["cells"]) for m in matches}

    actual = credits(result["matches"])
    legacy = credits(original["matches"])
    cadence = read(folder / "gateway.json")["cadence"]
    good_receipts = all(
        ack.get("ok") is True
        and ack["tool"] == old["tool"]
        and old["frame"] < ack["run_frame"] <= ack["received_frame"] <= new["frame"]
        and not any(ack.get(k) for k in ("error", "replaced", "dropped"))
        for old, new in zip(turns, turns[1:])
        for ack in (new["previous"],)
    )
    clean = (
        original["full_clock"]
        and good_receipts
        and cadence["replies"] == 299
        and not any(
            cadence[k]
            for k in ("refused", "replaced", "dropped", "relaunches", "reloads")
        )
    )
    return {
        "notebook": identity,
        "seed": original["seed"],
        "full_clock": clean,
        "replies": original["replies"],
        "clicks": original["clicks"],
        "chooser_return": original["chooser_return"],
        "legacy_pairs": len(legacy),
        "legacy_misses": sorted(map(list, expected - legacy)),
        "legacy_false_credits": sorted(map(list, legacy - expected)),
        "pairs": len(actual),
        "misses": sorted(map(list, expected - actual)),
        "false_credits": sorted(map(list, actual - expected)),
        "matches": result["matches"],
        "whole_square_clearances": full_square_evidence(
            archive, clock, clicks, expected, original["chooser_return"]
        ),
        "photographs": result["originals"],
        "raw_score": original["raw_score"],
        "saved_score": original["parquet"]["score"],
    }, turns


def measure():
    ids = read(HERE / "frozen.json")
    assert all(
        sha256((CARDS / path).read_bytes()).hexdigest() == digest
        for path, digest in ids["sources"].items()
    )
    launches = read(HERE / "launches.json")
    assert [r["game"] for r in launches] == list(ORDER)
    assert all(
        r["exit_code"] == 0 and ids[r["game"].split("-")[0]] == r["notebook"]
        for r in launches
    )
    assert all(a["finished"] <= b["started"] for a, b in zip(launches, launches[1:]))
    labels_path = HERE / "visual-review.json"
    # Published in issue 101 before either grader's fresh results were opened.
    assert (
        sha256(labels_path.read_bytes()).hexdigest()
        == "f309408746bb598ca1d644326c452f6d312be0a41d358f4b41de45a02bd5c61d"
    )
    labels = read(labels_path)
    assert set(labels) == set(ORDER)
    games, moves, boards = {}, {}, {}
    with TemporaryDirectory() as temp:
        for name in ORDER:
            games[name], moves[name] = score_game(
                name,
                ids[name.split("-")[0]],
                labels[name],
                Path(temp) / (name + ".tar"),
            )
    for board in SHUFFLES:
        p, t = ("parent-" + board, "trial-" + board)
        parent, trial = games[p], games[t]
        assert parent["seed"] == trial["seed"]
        change = next(
            (
                {"frame": a["frame"], "seconds": a["seconds"]}
                for a, b in zip(moves[p], moves[t], strict=True)
                if (a["tool"], a["params"]) != (b["tool"], b["params"])
            ),
            None,
        )
        clicks = [
            [r for r in moves[name] if r["tool"] == "click"][1:] for name in (p, t)
        ]
        card = next(
            (
                {"board_click": i, "parent_s": a["seconds"], "trial_s": b["seconds"]}
                for i, (a, b) in enumerate(zip(*clicks), 1)
                if a["params"] != b["params"]
            ),
            None,
        )
        saved = None
        if parent["chooser_return"] and trial["chooser_return"]:
            saved = round(
                parent["chooser_return"]["seconds"]
                - trial["chooser_return"]["seconds"],
                2,
            )
        boards[board] = {
            "seconds_saved": saved,
            "first_different_control": change,
            "first_different_card": card,
            "qualifies": saved is not None
            and saved >= 0
            and trial["pairs"] == 5
            and trial["clicks"] <= parent["clicks"],
        }
    agrees = all(not g["misses"] and not g["false_credits"] for g in games.values())
    next_gate = (
        agrees
        and all(g["full_clock"] for g in games.values())
        and all(b["qualifies"] for b in boards.values())
        and sum(b["seconds_saved"] for b in boards.values()) >= 2.0
    )
    return {
        "games": games,
        "boards": boards,
        "grader_agrees": agrees,
        "qualifies_for_stock_regression": next_gate,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = measure()
    dest = HERE / "results.json"
    if args.record:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert read(dest) == result
    for name, row in result["games"].items():
        print(
            name,
            row["legacy_pairs"],
            row["pairs"],
            row["chooser_return"],
            row["clicks"],
            row["misses"],
            row["false_credits"],
        )
    print(
        result["boards"], "stock comparison:", result["qualifies_for_stock_regression"]
    )
