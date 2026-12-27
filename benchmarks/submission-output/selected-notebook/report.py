"""Read the original save files, organizer output and the linked participant's replies."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from submission_output import audit_file, episode_coverage, participant_health


def read(path):
    return json.loads(path.read_bytes())


def reply_timing(before, after, gap, session):
    """The receipt and both clocks on the next observation describe the earlier reply."""
    from practice_timing import reply_intervals

    receipt = gap["accounting"]
    detail = after["preceding_gap_clock"]
    if (
        "unavailable" in detail
        or detail["issued_frame"] != before["frame"]
        or detail["next_frame"] != after["frame"]
        or detail["missed"] != gap["count"]
        or detail["accounting"] != receipt
        or receipt["unresolved"]
        or receipt["wall_latency_s"] is None
    ):
        raise ValueError("Unconfirmed earlier reply")

    event = detail["participant"]
    if (
        not isinstance(session, str) or not session
        or event["ok"] is not True
        or event["frame"] != before["frame"]
        or event["seconds"] != before["seconds"]
        or any(turn["seconds"] != turn["frame"] / turn["fps"] for turn in (before, after))
        or type(before["relay_ms"]) not in (int, float)
        or type(event["agent_wall_ns"]) is not int
    ):
        raise ValueError("Unmatched callback")

    request = dict(before, gateway_clock=detail["gateway_clock"])
    times = reply_intervals(request, event, session)
    cpu = event["agent_thread_cpu_ns"]
    # The organizer rounds its outer latency to the nearest millisecond.
    latest_ns = round(receipt["wall_latency_s"] * 1e9) + 500_000
    if (
        times != detail["intervals"]
        or any(type(ns) is not int for ns in detail["intervals"].values())
        or times["preparation_cpu_ns"] > times["prepare_ns"]
        or type(cpu) is not int or not 0 <= cpu <= times["agent_ns"]
        or times["elapsed_ns"] > latest_ns
    ):
        raise ValueError("Inconsistent timing")

    return dict(
        run_frame=receipt["run_frame"],
        received_frame=receipt["received_frame"],
        prepare_ms=round(times["prepare_ns"] / 1e6, 3),
        to_callback_ms=round(times["ready_to_agent_ns"] / 1e6, 3),
        callback_ms=round(times["agent_ns"] / 1e6, 3),
        thread_cpu_ms=round(cpu / 1e6, 3),
        callback_less_thread_cpu_ms=round((times["agent_ns"] - cpu) / 1e6, 3),
        return_ms=round(times["agent_to_return_ns"] / 1e6, 3),
        elapsed_ms=round(times["elapsed_ns"] / 1e6, 3),
    )


def gap_replies(turns, profile):
    from practice_timing import following_gap

    session = profile.get("session") if isinstance(profile, dict) else None
    replies = []
    for before, after in zip(turns, turns[1:]):
        gap = following_gap(before, after)
        if gap is None:
            continue
        row = dict(
            issued_frame=before["frame"], next_frame=after["frame"],
            missing_frames=list(range(gap["first"], after["frame"], before["grid_frames"])),
        )
        try:
            row.update(reply_timing(before, after, gap, session))
        except (KeyError, TypeError, ValueError, OverflowError):
            row["timing_unavailable"] = True
        replies.append(row)
    return replies


def summarize(circuit, identity, saves=None, expected_helpers=None, *, gap_clocks=None):
    receipt = read(circuit / "practice.json")
    details = read(circuit / "gga_run_details.json")
    actual = read(circuit / "notebook/listening.json")
    assert receipt["notebook_sha256"] == actual["notebook_sha256"] == identity
    health = participant_health(circuit / "notebook/server.log")
    assert health["clean"], health
    names = receipt["game_order"]
    assert len(names) == 4 and set(names) == {
        "off_line",
        "blarglike",
        "cavebots",
        "asteroid_capitalist",
    }
    rows = {r["game_id"]: r for r in audit_file(circuit / "submission.parquet")["rows"]}
    assert set(rows) == set(names)
    games = {}
    for name, episode, native in zip(
        names, receipt["episodes"], details["per_game_results"], strict=True
    ):
        assert name == episode["game"] == native["game_id"]
        assert (
            episode["notebook_sha256"] == identity
            and episode["source_sha256"] == receipt["source_sha256"]
        )
        folder = circuit / episode["evidence_directory"]
        turns = [
            json.loads(line)
            for line in (folder / "turns.jsonl").read_bytes().splitlines()
        ]
        assert len(turns) == episode["steps"] == native["steps"]
        frames = [t["frame"] for t in turns]
        assert frames == sorted(set(frames)) and all(
            t["fps"] == 20 and t["grid_frames"] == 4 for t in turns
        )
        covered = episode_coverage(name, 30, rows[name], native)
        assert episode["gateway_row"]["score"] == rows[name]["score"]
        assert episode["raw_score"] == native["score"]
        errors = {k: episode[k] for k in ("agent_errors", "refused", "dropped")}
        pictures = native["picture_stats"]["drawn"]
        missing = sorted(set(range(4, 600, 4)).difference(frames))
        if gap_clocks is not None:
            gap_clocks[name] = gap_replies(turns, actual.get("profile_clock"))
        games[name] = dict(
            seconds=covered["elapsed_s"],
            pictures=pictures,
            steps=len(turns),
            replies=covered["replies"],
            scheduled=covered["scheduled"],
            missing_frames=missing,
            problems=covered["problems"],
            errors=errors,
            raw_score=native["score"],
            saved_score=rows[name]["score"],
            seed=native["seed"],
        )
    report = dict(notebook=identity, participant=health, games=games)
    if saves:
        original = read(saves / "saves.json")
        assert set(original) == {"nested", "flat"}
        report["saves"] = {}
        for layout in original:
            saved = audit_file(saves / layout / "submission.parquet")
            entry = read(saves / layout / "entry.json")
            assert saved["kind"] == "save_placeholder"
            assert entry["notebook_sha256"] == original[layout]["notebook"] == identity
            assert (
                entry["sdk_path"] == original[layout]["sdk"]
                and saved["rows"] == original[layout]["rows"]
            )
            assert entry["cells"] == original[layout]["cells"]
            helpers = entry["compiled_helpers"]
            if expected_helpers is None:
                # The original six-library records predate the package manifest.
                assert len(set(helpers)) == len(helpers) == 6
            else:
                assert helpers == original[layout]["compiled_helpers"]
                assert sorted(helpers) == sorted(expected_helpers)
            report["saves"][layout] = original[layout]
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("circuit", type=Path)
    cli.add_argument("--saves", type=Path)
    cli.add_argument("--selection", type=Path, default=HERE / "release.json")
    cli.add_argument(
        "--gap-clocks", type=Path, metavar="FILE",
        help="Write preceding reply timings separately. Put the release's practice source on PYTHONPATH.",
    )
    cli.add_argument(
        "--check",
        type=Path,
        help="Compare the recomputed report to a saved measurement",
    )
    args = cli.parse_args()
    selection = read(args.selection)
    gaps = {} if args.gap_clocks else None
    report = summarize(
        args.circuit, selection["notebook"], args.saves, selection.get("native_helpers"),
        gap_clocks=gaps,
    )
    if args.check:
        assert report == read(args.check)
    if args.gap_clocks:
        args.gap_clocks.write_text(json.dumps(gaps, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2, allow_nan=False))
