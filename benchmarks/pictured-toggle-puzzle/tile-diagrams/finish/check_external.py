"""Reconcile the frozen puzzle decisions, physical input receipts, pictures and move counters."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import confirmed_input, observed_states, read_run
from check_outcomes import compare_printed_openings
from read_status import read_status
from verify import board_state


def read(path):
    return json.loads(path.read_bytes())


def reader(role):
    if role == "learning":
        source = runpy.run_path(
            str(HERE.parents[1] / "split-grid-lines/split_lines.py")
        )["module_source"]()
    else:
        source = (
            (HERE if role == "guarded" else HERE.parent) / "tile_toggle.py"
        ).read_bytes()
    if isinstance(source, str):
        source = source.encode()
    assert (
        sha256(source).hexdigest()
        == read(HERE / "identity.json")[role]["module_sha256"]
    )
    module = {}
    exec(compile(source, "tile_toggle.py", "exec"), module)
    return module["TogglePuzzle"](True)


def inspect(name, board, role, statuses, spec):
    folder = HERE / name
    job = read(folder / "job.json")
    identity = spec["roles"][role]
    assert (job["board"], job["role"], job["notebook"]) == (
        board,
        role,
        identity["notebook_sha256"],
    )
    assert (
        (folder / "launch-url.txt").read_text().strip().endswith("flip.html#" + board)
    )
    result = {"board": board, "role": role, "exit": job["exit"], "completed": False}
    if not (folder / "take1.tar.gz").exists():
        assert job["exit"] != 0
        return {**result, "error": job.get("error")}
    rows, images, receipt, forecasts, meta, end = read_run(folder)
    viewport = read(folder / "viewport.json")
    assert (meta["board"], meta["status"], meta["surface"]) == (
        viewport["board"],
        viewport["status"],
        job["surface"],
    )
    assert (
        meta["agent_sha256"] == spec["roles"]["agent_sha256"]
        and meta["helper_sha256"] == identity["module_sha256"]
    )
    assert all(meta["info"][key] == spec[key] for key in ("controls", "description"))
    assert job["previous_surface"] != job["surface"] and job["end_ns"] > job["start_ns"]
    solver, used = reader(role), set()
    by_frame = {p["frame"]: p for p in forecasts}
    assert len(by_frame) == len(forecasts)
    moves, indices, seq = [], [], -1
    for i, row in enumerate(rows):
        assert row["surface"] == meta["surface"] and row["view"] == rows[0]["view"]
        assert 0 < row["source_frame"] <= row["frame"]
        if i:
            old = rows[i - 1]
            assert row["frame"] > old["frame"] and row["ns"] > old["ns"]
            assert row["last_action"] == {
                "tool": old["tool"],
                "ok": True,
                "frame": row["frame"],
            }
            if "input" in old:
                assert int(old["input"]["up"]["end_ns"]) < row["ns"]
        obs = SimpleNamespace(
            info=meta["info"],
            frame=row["frame"],
            elapsed_s=row["elapsed_s"],
            last_action=row["last_action"],
        )
        assert solver.decide(images[row["image"]], obs) == (row["tool"], row["params"])
        forecast = by_frame.pop(row["frame"], None)
        if "input" not in row:
            assert row["tool"] == "skip" or job["exit"] or "unissued" in row
            continue
        assert row["tool"] == "click"
        seq = confirmed_input(row, viewport, seq)
        before, cell, _, frame = solver.pending
        assert frame == row["frame"] and before == board_state(images[row["image"]], 5)
        if forecast:
            assert forecast["before"] == before and forecast["cell"] == cell
            assert forecast["expected"] == before ^ forecast["effect"]
            assert (
                row["ns"]
                <= forecast["made_ns"]
                < int(row["input"]["pointer"]["start_ns"])
            )
            if role != "learning":
                assert all(forecast[k] == v for k, v in solver.forecast.items())
        first = cell not in used
        moves.append((first, forecast))
        indices.append(i)
        used.add(cell)
    assert not by_frame and receipt.get("clicks", len(indices)) == len(indices)
    if job["exit"] == 0:
        assert receipt["observations"] == len(rows) and receipt["release"]["seq"] > seq
    outcomes = list(observed_states(indices, rows, images, end, receipt))
    comparisons = []
    for (first, forecast), (_, boundary) in zip(moves, outcomes, strict=True):
        if (
            first
            and forecast
            and forecast.get("source") == "diagram"
            and forecast.get("calibrated")
        ):
            comparisons.append(
                None if boundary is None else boundary == forecast["expected"]
            )
    result.update(
        clicks=len(indices),
        replayed_observations=len(rows),
        first_use_forecasts=len(comparisons),
        matched=sum(x is True for x in comparisons),
        contradicted=sum(x is False for x in comparisons),
        missing=comparisons.count(None),
        stop=receipt["stop"],
    )
    if end is not None:
        for phase in ("before", "after"):
            assert (
                statuses[phase]["sha256"]
                == sha256((folder / f"status-{phase}.png").read_bytes()).hexdigest()
            )
        assert not statuses["before"]["completed"] and statuses["before"]["moves"] == 0
        result.update(
            completed=statuses["after"]["completed"],
            displayed_moves=statuses["after"]["moves"],
            last_picture_lit=board_state(end, 5).bit_count(),
        )
    return result


def check():
    spec = read(HERE / "protocol.json")
    assert spec["roles"] == read(HERE / "identity.json")
    statuses = read(HERE / "status-readings.json")
    games = {
        n: inspect(n, b, r, statuses.get(n, {}), spec) for n, b, r in spec["games"]
    }
    pairs = {}
    for a, b in (
        ("previous-finish", "guarded-finish"),
        ("fixed-learning", "fixed-guarded"),
        ("random-learning", "random-guarded"),
    ):
        if all((HERE / t / "take1.tar.gz").exists() for t in (a, b)):
            pairs[a + "/" + b] = compare_printed_openings(HERE / a, HERE / b, 5)
    candidates = [r for r in games.values() if r["role"] == "guarded"]
    completed = all(r["completed"] and r["exit"] == 0 for r in candidates)
    compare = ("fixed-learning", "fixed-guarded", "random-learning", "random-guarded")
    paired = all(games[n]["completed"] and games[n]["exit"] == 0 for n in compare)
    gates = dict(
        all_four_guards_finished=completed,
        counter_and_clicks_agree=completed
        and all(
            r["clicks"] == r["displayed_moves"] and r["last_picture_lit"] == 25
            for r in candidates
        ),
        both_repeats_below_36=all(
            games[n]["completed"] and games[n]["displayed_moves"] < 36
            for n in ("guarded-finish", "random-repeat")
        ),
        fresh_pairs_improved=paired
        and sum(games[n]["displayed_moves"] for n in compare[1::2])
        < sum(games[n]["displayed_moves"] for n in compare[::2]),
        all_first_use_forecasts_confirmed=completed
        and all(
            r["first_use_forecasts"] > 0 and r["matched"] == r["first_use_forecasts"]
            for r in candidates
        ),
    )
    return {
        "games": games,
        "same_openings": pairs,
        "gates": gates,
        "qualified": all(gates.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read-counters", action="store_true")
    parser.add_argument("--native-reader", type=Path)
    args = parser.parse_args()
    if args.read_counters:
        statuses = {}
        for name, _, _ in read(HERE / "protocol.json")["games"]:
            statuses[name] = {
                phase: read_status(path, args.native_reader)
                for phase in ("before", "after")
                if (path := HERE / name / f"status-{phase}.png").exists()
            }
        print(json.dumps(statuses, indent=2))
    else:
        print(json.dumps(check(), indent=2))
