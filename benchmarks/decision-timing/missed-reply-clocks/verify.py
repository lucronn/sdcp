"""Rebuild gap ranges and intervals from original organizer and participant receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median


def read(path):
    return json.loads(path.read_bytes())


def inspect(folder, *, receipt=None, native=None, notebook_dir=None):
    if receipt is None:
        receipt = read(folder / "practice.json")
    if native is None:
        native, = read(folder / "gga_run_details.json")["per_game_results"]
    notebook_dir = notebook_dir or folder / "notebook"
    startup = read(notebook_dir / "listening.json")
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    assert receipt["steps"] == native["steps"] == len(rows)
    assert native["status"] == "ok" and receipt["notebook_sha256"] == startup["notebook_sha256"]
    assert len({r["frame"] for r in rows}) == len(rows)
    assert not any("gateway_clock" in row for row in rows)
    assert not list(notebook_dir.glob("agent-timings.*"))
    slot = notebook_dir / "last-callback.bin"
    revised = slot.is_file()
    assert revised == ("missed_reply_clocks" in receipt)
    if revised:
        assert slot.stat().st_size == 88
    gaps = []
    for before, after in zip(rows, rows[1:]):
        cadence = before["grid_frames"]
        assert cadence == after["grid_frames"] and before["frame"] % cadence == after["frame"] % cadence == 0
        missing = list(range(before["frame"] + cadence, after["frame"], cadence))
        detail = after.get("preceding_gap_clock")
        assert (detail is not None) == bool(revised and missing)
        if not missing:
            continue
        summary = dict(issued=before["frame"], missing=missing, round_trip_ms=before["relay_ms"])
        if detail:
            assert detail["issued_frame"] == before["frame"] and detail["next_frame"] == after["frame"]
            assert detail["missed"] == len(missing)
            if "unavailable" in detail:
                assert "intervals" not in detail
                summary["unavailable"] = detail["unavailable"]
            else:
                event, gateway = detail["participant"], detail["gateway_clock"]
                assert event["frame"] == before["frame"] and event["seconds"] == before["seconds"]
                assert after["previous"]["tool"] == before["tool"] and after["previous"]["frame"] == after["frame"]
                assert detail["accounting"]["received_frame"] == after["previous"]["received_frame"]
                callback = event["agent_clock"]
                assert callback["session"] == gateway["session"] == startup["profile_clock"]["session"]
                stamps = [gateway["request_start_ns"], gateway["request_ready_ns"],
                          callback["start_ns"], callback["end_ns"], gateway["reply_ns"]]
                assert stamps == sorted(stamps)
                times = [end - start for start, end in zip(stamps, stamps[1:])]
                keys = ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")
                assert times == [detail["intervals"][key] for key in keys]
                assert sum(times) == detail["intervals"]["elapsed_ns"]
                assert abs(sum(times) / 1e6 - before["relay_ms"]) <= .000501
                assert times[2] == event["agent_wall_ns"]
                summary["stage_ms"] = {key: round(ns/1e6, 3) for key, ns in zip(
                    ("preparation", "to_player", "player", "return"), times)}
                summary["player_cpu_ms"] = round(event["agent_thread_cpu_ns"]/1e6, 3)
                summary["preparation_cpu_ms"] = round(gateway["preparation_cpu_ns"]/1e6, 3)
        gaps.append(summary)
    missing_count = sum(len(gap["missing"]) for gap in gaps)
    assert missing_count == receipt["decision_grid"]["unobserved_points"]
    if revised:
        found = sum("stage_ms" in gap for gap in gaps)
        assert receipt["missed_reply_clocks"] == dict(gaps=len(gaps), measured=found,
            unavailable=len(gaps)-found, missed_observations=missing_count)
    return dict(notebook=receipt["notebook_sha256"], seed=receipt["seed"], game=receipt["game"],
                seconds=receipt["game_s"], drawn=native["picture_stats"]["drawn"], turns=len(rows),
                first=rows[0]["frame"], last=rows[-1]["frame"], slot_bytes=slot.stat().st_size if revised else 0,
                score=receipt["practice_score"], errors=receipt["agent_errors"], refused=receipt["refused"],
                dropped=receipt["dropped"], median_reply_ms=median(r["relay_ms"] for r in rows), gaps=gaps)


def pauses(result, prepare, player, *, require_clocks):
    for frame, stage in [(prepare, "preparation"), (player, "player")]:
        gap, = [g for g in result["gaps"] if g["issued"] == frame]
        assert len(gap["missing"]) >= 1
        if require_clocks:
            measured = gap["stage_ms"]
            assert measured[stage] >= 400 and max(measured, key=measured.get) == stage, gap
        else:
            assert "stage_ms" not in gap


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.game), indent=2))
