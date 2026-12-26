"""Compare the isolated last-charge rule with its direct parent on the same Mac clock."""

from argparse import ArgumentParser
from pathlib import Path

from outcomes import HERE, compare_day, clean_receipt, ledger, read, save
from camera_stream import frames


def compare(records):
    pair = compare_day(
        "last",
        records,
        days={"last": ["2035-11-12", ["trial", "parent"]]},
        seconds=200,
        pins={"parent": HERE / "release.json", "trial": HERE / "last-point-only.json"},
    )
    diff = pair["first_different_action"]
    assert pair["eligible"] and diff["same_picture"]
    issue = diff["frame"]
    (event,) = read(HERE / "mac200-proof.json")["events"]
    assert issue == event["picture"]["frame"]
    end = event["landing"]["frame"]
    sides = {}
    prefixes = {}
    for role in ("parent", "trial"):
        folder = records / role
        original = ledger(folder)
        prefixes[role] = [r["image_sha256"] for r in original if r["frame"] <= issue]
        shots = {}
        for row, _ in frames(folder / "decisions.zst", original):
            if issue <= row["frame"] <= end:
                tiles = row.get("maze_tiles") or (row.get("maze_scene") or {}).get(
                    "cells"
                )
                assert tiles and tiles.count("@") == 1 and row.get("hud")
                shots[row["frame"]] = row, tiles
            if row["frame"] >= end:
                break
        rows = [shots[n][0] for n in range(issue, end + 1, 4)]
        for before, after in zip(rows, rows[1:]):
            assert clean_receipt(after, before) and (
                before["frame"] == issue or before["tool"] == "skip"
            )
        before, after = rows[0], rows[-1]
        board, last = shots[issue][1], shots[end][1]
        origin, dest = board.index("@"), last.index("@")
        assert before["hud"]["battery"] == 1
        assert all(
            before["hud"][k] == after["hud"][k] for k in ("floor", "nutrients", "score")
        )
        assert (board[dest], after["hud"]["battery"], dest - origin) == (
            (".", 0, -1) if role == "parent" else ("b", 6, 1)
        )
        sides[role] = dict(
            arrow=before["key"],
            origin=origin,
            destination=dest,
            before=before["hud"],
            after=after["hud"],
            acknowledgment=rows[1]["previous"],
            landing_s=after["seconds"],
            landing_jpeg=after["image_sha256"],
        )
        if role == "trial":
            for row in original:
                if row["frame"] <= end:
                    continue
                hud = row.get("hud")
                if row["key"] == "r" or (hud and hud["battery"] == 0):
                    break
                if hud and hud["floor"] == after["hud"]["floor"] + 1:
                    sides[role]["next_floor"] = dict(
                        seconds=row["seconds"],
                        frame=row["frame"],
                        jpeg=row["image_sha256"],
                        hud=hud,
                    )
                    break
    pair["through_different_arrow"] = dict(
        pictures=len(prefixes["parent"]),
        identical_jpegs=sum(
            a == b for a, b in zip(prefixes["parent"], prefixes["trial"], strict=True)
        ),
        earlier_equal_replies=issue // 4 - 1,
    )
    diff["previous"] = diff.pop("selected")
    pair["trial_minus_previous"] = pair.pop("trial_minus_selected")
    pair["landings"] = sides
    return pair


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    save(args.output, compare(args.records.resolve()))
