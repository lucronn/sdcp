"""Compare late and complete runs of the same notebook on the same board and game clock."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from bundles import HERE, restore

sys.path.insert(0, str(HERE.parent))
from verify import pictured_route, read, write

SECOND = HERE / "supply-shortage"
CASES = {
    "left-turn-repeat": ("repeat", HERE / "repeat.tar.xz", None),
    "shortage-repeat": ("shortage-repeat-080501", SECOND / "repeat.tar.xz", None),
    "shortage-september": (
        "shortage-september-080525",
        SECOND / "september.tar.xz",
        HERE.parent / "september.tar.xz",
    ),
}


def to_peak(rows, receipt, photo):
    peak = max(
        (a["peak"] for a in receipt["maze_attempts"] if a["peak"]),
        key=lambda p: p["score"],
    )
    assert all(
        peak[k] == receipt["displayed_peak"][k]
        for k in ("frame", "score", "battery", "floor", "nutrients")
    )
    head = [row for row in rows if row["frame"] <= peak["frame"]]
    assert (
        head[-1]["frame"] == peak["frame"]
        and head[-1]["image_sha256"]
        == peak["sha256"]
        == sha256(photo(peak)).hexdigest()
    )
    assert head[-1]["hud"] == {
        k: peak[k] for k in ("floor", "nutrients", "battery", "score")
    }
    attempts = [
        a
        for a in receipt["maze_attempts"]
        if a["first_observed_frame"] <= peak["frame"]
    ]
    visits = [
        [state for state, seconds in visit] for visit in pictured_route(head, attempts)
    ]
    moves = [(row["tool"], row["params"]) for row in head if row["tool"] != "skip"]
    return (
        dict(
            frame=peak["frame"],
            seconds=peak["seconds"],
            score=peak["score"],
            picture=peak["sha256"],
        ),
        visits,
        moves,
    )


def compare_case(clean_dir, excluded_key, complete, late_logs, evidence):
    clean = read(clean_dir / "practice.json")
    discarded = json.load(evidence.extractfile(excluded_key + "/practice.json"))
    identification = (
        "game",
        "practice_date",
        "seed",
        "game_s",
        "notebook_sha256",
        "source_sha256",
    )
    assert all(clean[k] == discarded[k] for k in identification)
    assert not any(
        clean[k] or discarded[k]
        for k in ("agent_errors", "dropped", "refused", "wall_capped_s")
    )
    expected = range(4, int(clean["game_s"] * 20), 4)
    late = list(map(json.loads, late_logs.extractfile(excluded_key + ".jsonl")))
    assert [r["frame"] for r in complete] == list(expected)
    late_frames = [r["frame"] for r in late]
    assert late_frames == sorted(set(late_frames)) and set(late_frames) <= set(expected)
    assert (clean["steps"], discarded["steps"]) == (len(complete), len(late))
    missing = sorted(set(expected).difference(late_frames))
    grid = discarded["decision_grid"]
    assert (
        grid["unobserved_points"]
        == len(missing)
        == grid["missed_points"]["wall_clock_only"]
    )
    first = missing[0]
    assert first > 4
    # The receipt for a reply appears in the next picture actually delivered.
    issued = first - 4
    late_by_frame = {r["frame"]: r for r in late}
    next_frame = next(f for f in late_frames if f > issued)
    gap = grid["gap_receipts"][0]
    assert (gap["issued_frame"], gap["next_frame"]) == (issued, next_frame)
    clean_by_frame = {r["frame"]: r for r in complete}
    clean_action, late_action = clean_by_frame[issued], late_by_frame[issued]
    assert all(
        clean_action[k] == late_action[k] for k in ("image_sha256", "tool", "params")
    )
    response = {}
    for name, action, following in (
        ("complete", clean_action, clean_by_frame[first]),
        ("late", late_action, late_by_frame[next_frame]),
    ):
        previous = following["previous"]
        assert (
            previous["ok"]
            and previous["tool"] == action["tool"]
            and not any(
                previous.get(k) for k in ("dropped", "error", "replaced", "notice")
            )
        )
        response[name] = dict(
            relay_ms=action["relay_ms"],
            next_frame=following["frame"],
            received_frame=previous["received_frame"],
            gateway_wall_ms=round(previous["wall_latency_s"] * 1000),
        )
    assert gap["received_frame"] == response["late"]["received_frame"]
    clean_peak, a, moves = to_peak(
        complete, clean, lambda peak: (clean_dir / peak["image"]).read_bytes()
    )
    late_peak, b, late_moves = to_peak(
        late,
        discarded,
        lambda peak: evidence.extractfile(peak["sha256"] + ".jpg").read(),
    )
    return dict(
        notebook=clean["notebook_sha256"],
        board=clean["practice_date"],
        seed=clean["seed"],
        seconds=clean["game_s"],
        scheduled=len(expected),
        received=len(late),
        missing_frames=missing,
        missing_through_late_peak=sum(f <= late_peak["frame"] for f in missing),
        first_gap=dict(
            issued=issued,
            seconds=issued / 20,
            action=clean_action["tool"],
            params=clean_action["params"],
            picture=clean_action["image_sha256"],
            wall_limit_ms=gap["wall_limit_ms_range"],
            responses=response,
        ),
        complete_peak=clean_peak,
        late_peak=late_peak,
        peak_delay_s=round(late_peak["seconds"] - clean_peak["seconds"], 1),
        positive_charge_readings=dict(
            complete=[len(v) for v in a], late=[len(v) for v in b], same_sequence=a == b
        ),
        non_skip_inputs=dict(
            complete=len(moves), late=len(late_moves), same_sequence=moves == late_moves
        ),
    )


def measure():
    result = {}
    with (
        TemporaryDirectory() as tmp,
        tarfile.open(HERE / "incomplete-turns.tar.xz") as logs,
        tarfile.open(HERE / "excluded-repeat-receipts.tar.xz") as evidence,
    ):
        for name, (excluded, archive, base) in CASES.items():
            clean_dir = Path(tmp) / name
            restore(archive, clean_dir, base)
            with (clean_dir / "turns.jsonl").open("rb") as stream:
                rows = list(map(json.loads, stream))
            result[name] = compare_case(clean_dir, excluded, rows, logs, evidence)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    results = measure()
    if args.write:
        write(HERE / "route-delays.json", results)
    else:
        assert read(HERE / "route-delays.json") == results
    for run, case in results.items():
        print(
            run,
            len(case["missing_frames"]),
            "missing pictures,",
            case["peak_delay_s"],
            "seconds difference at the best score",
        )
