"""Recheck the organizer games and time each missing observation from both clocks."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
check_games = runpy.run_path(str(HERE.parent / "maze-next-refill/circuit.py"))["check"]


def check(folder, identity):
    ids = json.loads(identity.read_bytes())
    participant = json.loads((folder / "participant.json").read_bytes())
    raw = gzip.decompress((folder / "practice.json.gz").read_bytes())
    practice = json.loads(raw)
    assert sha256(raw).hexdigest() == participant["practice_sha256"]
    assert participant["notebook"] == practice["notebook_sha256"] == ids["candidate"]
    assert participant["modules"].get("tile_toggle.py") == ids.get("module")
    assert participant["modules"]["agent.py"] == practice["source_sha256"] == ids["candidate_agent"]
    assert sha256((folder / "submission.parquet").read_bytes()).hexdigest() == participant["submission_sha256"]
    assert practice["practice_date"] == "2026-07-23"
    assert practice["practice_request_builder"] == "reuse-tool-catalog"
    games = check_games(folder, identity)
    recorded = json.loads(gzip.decompress((folder / "circuit.json.gz").read_bytes()))
    clocks = json.loads(gzip.decompress((folder / "clocks.json.gz").read_bytes()))
    assert recorded["order"] == practice["game_order"]
    missing = []
    for ep in practice["episodes"]:
        name = ep["game"]
        data = recorded["games"][name]
        assert ep == data["receipt"] and ep["steps"] == len(clocks[name])
        for index, (row, clock) in enumerate(zip(data["turns"], clocks[name], strict=True)):
            assert row["frame"] == clock["frame"] and clock["ok"]
            outer, agent = row["gateway_clock"], clock["agent_clock"]
            assert outer["session"] == agent["session"] == ep["decision_timing"]["clock_session"]
            marks = (outer["request_start_ns"], outer["request_ready_ns"], agent["start_ns"],
                     agent["end_ns"], outer["reply_ns"])
            parts = dict(zip(("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns"),
                             (b-a for a, b in zip(marks, marks[1:])), strict=True))
            assert all(ns >= 0 and clock["intervals"][k] == ns for k, ns in parts.items())
            assert sum(parts.values()) == clock["intervals"]["elapsed_ns"]
            assert abs(clock["relay_ms"] * 1e6 - sum(parts.values())) <= 501
            if "following_gap" in clock:
                gap = clock["following_gap"]
                assert data["turns"][index+1]["previous"] == gap["receipt"]
                assert gap["accounting"] in ep["decision_grid"]["gap_receipts"]
                missing.append({
                    "game": name, "issued_frame": row["frame"], "missed_turns": gap["count"],
                    "round_trip_ms": clock["relay_ms"],
                    "participant_wall_ms": round(parts["agent_ns"] / 1e6, 3),
                    "participant_thread_cpu_ms": round(clock["agent_thread_cpu_ns"] / 1e6, 3),
                    "request_ready_to_participant_ms": round(parts["ready_to_agent_ns"] / 1e6, 3),
                })
    return {"games": games, "timed_gaps": missing}


def check_saved_notebook(folder, ids, role, book):
    """Bind every served module to the notebook before reading the game outcomes."""
    health = runpy.run_path(str(HERE.parent / "submission-output/submission_output.py"))[
        "participant_health"
    ]
    practice = json.loads(gzip.decompress((folder / "practice.json.gz").read_bytes()))
    assert (
        practice["practice_date"] == "2026-07-23"
        and practice["practice_request_builder"] == "reuse-tool-catalog"
    )
    assert all(ep["game_s"] == 30 for ep in practice["episodes"])
    modules = {}
    for cell in json.loads(book.read_bytes())["cells"]:
        source = "".join(cell["source"])
        if source.startswith("%%writefile "):
            filename, code = source.removeprefix("%%writefile ").split("\n", 1)
            modules[filename] = sha256(code.encode()).hexdigest()
    bound = json.loads((folder / "participant.json").read_bytes())
    assert bound["notebook"] == practice["notebook_sha256"] == ids[role] == sha256(book.read_bytes()).hexdigest()
    assert bound["modules"] == modules and modules["agent.py"] == ids[role + "_agent"]
    current = {
        "candidate": ids[role],
        "candidate_agent": ids[role + "_agent"],
        "module": modules.get("tile_toggle.py"),
    }
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "participant.json"
        file.write_text(json.dumps(current))
        audit = check(folder, file)
    r = audit["games"]
    return r, health(folder / "server.log")["clean"], audit["timed_gaps"]


if __name__ == "__main__":
    print(json.dumps(check(*map(Path, sys.argv[1:])), indent=2))
