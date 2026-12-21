"""Verify the hosted Linux games and compare their controls and original JPEGs with Mac."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from play import HERE, ORDER, SHUFFLES, read

sys.path.insert(0, str(HERE.parent))
from moving_prints import moving_icons
from review_pictures import board_clicks, sources as mac_sources
from verify_games import full_square_evidence
from audit import assemble, measured_game
from pictured_matches import score


def sources(captures, name):
    folder = captures / name
    base = captures / ("parent-" + name[-1]) / "capture.tar.gz"
    return folder, base if read(folder / "gateway.json")["base_sha256"] else None


def control(row):
    return [row["tool"], row["params"]]


def compare_mac(name, rows, clock, destination):
    files, packets = assemble(*mac_sources(name), destination)
    mac_rows = {
        r["frame"]: r for r in map(json.loads, files["turns.jsonl"].splitlines())
    }
    linux = {r["frame"]: r for r in rows}
    shared = sorted(mac_rows.keys() & linux.keys())
    mac_camera = {round(t * 20): key for p in packets for t, key in p["recent"]}
    times = clock.keys() & mac_camera.keys()
    different = next(
        (t for t in shared if control(mac_rows[t]) != control(linux[t])), None
    )
    return {
        "decision_times": len(shared),
        "identical_controls": sum(
            control(mac_rows[t]) == control(linux[t]) for t in shared
        ),
        "identical_decision_jpegs": sum(
            mac_rows[t]["image_sha256"] == linux[t]["image_sha256"] for t in shared
        ),
        "camera_times": len(times),
        "identical_camera_jpegs": sum(clock[t] == mac_camera[t] for t in times),
        "first_different_control": None
        if different is None
        else {
            "seconds": different / 20,
            "mac": control(mac_rows[different]),
            "linux": control(linux[different]),
        },
    }


def measure(captures):
    pins = read(HERE.parent / "frozen.json")
    cards = HERE.parents[1]
    assert all(
        sha256((cards / path).read_bytes()).hexdigest() == digest
        for path, digest in pins["sources"].items()
    )
    machine = read(captures / "machine.json")
    assert (
        machine["architecture"] == "x86_64"
        and machine["fixture"]
        == sha256((HERE / "registry.json").read_bytes()).hexdigest()
    )
    launches = read(captures / "launches.json")
    assert [r["game"] for r in launches] == list(ORDER)
    assert all(a["finished"] <= b["started"] for a, b in zip(launches, launches[1:]))
    games, moves, boards = {}, {}, {}
    with TemporaryDirectory() as temp:
        archive = Path(temp) / "game.tar"
        for receipt in launches:
            name = receipt["game"]
            role, board = name.split("-")
            assert receipt["notebook"] == machine["notebooks"][role] == pins[role]
            assert (
                receipt["exit_code"] == 0
                and (receipt["day"], receipt["salt"]) == SHUFFLES[board]
            )
            folder, base = sources(captures, name)
            original, rows, clock = measured_game(
                name, pins[role], archive, folder=folder, base=base, shuffles=SHUFFLES
            )
            optical = score(
                archive, native_faces=True, center_native=True, icons=moving_icons
            )
            expected = {(*m["click_frames"], *m["cells"]) for m in optical["matches"]}
            clicks = board_clicks(rows, (840, 700))
            whole = full_square_evidence(
                archive, clock, clicks, expected, original["chooser_return"]
            )
            cadence = read(folder / "gateway.json")["cadence"]
            clean = (
                original["full_clock"]
                and original["replies"] == 299
                and all(
                    new["previous"]["ok"] is True
                    and new["previous"]["tool"] == old["tool"]
                    and old["frame"]
                    < new["previous"]["run_frame"]
                    <= new["previous"]["received_frame"]
                    <= new["frame"]
                    and not any(
                        new["previous"].get(k) for k in ("error", "replaced", "dropped")
                    )
                    for old, new in zip(rows, rows[1:])
                )
                and all(
                    cadence.get(k) == 0
                    for k in ("refused", "replaced", "dropped", "reloads", "relaunches")
                )
            )
            games[name] = {
                "seed": original["seed"],
                "notebook": pins[role],
                "full_clock": clean,
                "replies": original["replies"],
                "clicks": len(clicks),
                "card_cells": [c for _, c in clicks],
                "pairs": len(optical["matches"]),
                "matches": optical["matches"],
                "whole_squares": whole,
                "pictured_frames": optical["originals"],
                "chooser_return": original["chooser_return"],
                "legacy_pairs": original["pairs"],
                "raw_score": original["raw_score"],
                "saved_score": original["parquet"]["score"],
                "platform_comparison": compare_mac(
                    name, rows, clock, Path(temp) / "mac.tar"
                )
                if board in "ef"
                else None,
            }
            moves[name] = rows
    for b in SHUFFLES:
        p, t = "parent-" + b, "trial-" + b
        left, right = games[p], games[t]
        assert left["seed"] == right["seed"]
        returns = [g["chooser_return"] for g in (left, right)]
        saved = (
            round(returns[0]["seconds"] - returns[1]["seconds"], 2)
            if all(returns)
            else None
        )
        a, z = [{r["frame"]: r for r in moves[n]} for n in (p, t)]
        change = next(
            (
                {"frame": f, "seconds": f / 20}
                for f in sorted(a.keys() & z.keys())
                if control(a[f]) != control(z[f])
            ),
            None,
        )
        picks = [[r for r in moves[n] if r["tool"] == "click"][1:] for n in (p, t)]
        which = next(
            (
                {"board_click": i, "parent_s": v["seconds"], "trial_s": w["seconds"]}
                for i, (v, w) in enumerate(zip(*picks), 1)
                if v["params"] != w["params"]
            ),
            None,
        )
        boards[b] = {
            "seconds_saved": saved,
            "first_different_control": change,
            "first_different_card": which,
            "qualifies": left["full_clock"]
            and right["full_clock"]
            and right["pairs"] == 5
            and len(right["whole_squares"]) == 5
            and all(m["pictures"] for m in right["whole_squares"])
            and right["clicks"] <= left["clicks"]
            and saved is not None
            and saved >= 0,
        }
    passed = (
        all(b["qualifies"] for b in boards.values())
        and sum(boards[b]["seconds_saved"] for b in "ef") >= 2
    )
    return {"games": games, "boards": boards, "qualified": passed, "machine": machine}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    result = measure(args.captures)
    path = HERE / "results.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert read(path) == result
    for name, g in result["games"].items():
        print(
            name,
            g["replies"],
            g["pairs"],
            g["clicks"],
            g["chooser_return"],
            g["platform_comparison"],
        )
    print(result["boards"], result["qualified"])
