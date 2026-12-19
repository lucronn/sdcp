"""Verify each physical click, pictured status and forecast against original browser frames."""

import json
import os
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

import tile_toggle as trial
from replay_game import identities

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "split-grid-lines"), str(ROOT / "animated-flips"), str(ROOT)]
from check_borders import load_trial  # noqa: E402
from check_outcomes import compare_printed_openings, settled_state  # noqa: E402
from verify import board_state  # noqa: E402
from read_status import read_status  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def read_run(folder):
    with tarfile.open(folder / "take1.tar.gz") as tape:

        def contents(file):
            return tape.extractfile("take1/" + file).read()

        def picture(file):
            return Image.open(BytesIO(contents(file))).convert("RGB")

        rows = list(map(json.loads, contents("turns.jsonl").splitlines()))
        names = set(tape.getnames())
        if "take1/result.json" in names:
            result = json.loads(contents("result.json"))
        else:
            # The older harness could lose its summary when closing a failed
            # connection. Leave missing counters and release receipts unknown.
            assert read(folder / "job.json")["exit"] != 0
            failure = (folder / "controller.log").read_text()
            assert (
                "'code': 'stale_lease'" in failure
                and "'code': 'device_unavailable'" in failure
            )
            result = {
                "stop": "interrupted",
                "error": "stale_lease; device_unavailable at close",
            }
        if result["stop"] == "interrupted":
            last = json.loads(contents("last-request.json"))
            if not rows or rows[-1]["frame"] < last["frame"]:
                rows.append(last)
        images = {}
        for row in rows:
            key = row["image"]
            if key not in images:
                raw = contents("pictures/" + key + ".jpg")
                assert sha256(raw).hexdigest() == key
                images[key] = Image.open(BytesIO(raw)).convert("RGB")
        forecasts = (
            list(map(json.loads, contents("predictions.jsonl").splitlines()))
            if "take1/predictions.jsonl" in names
            else []
        )
        end = (
            picture("board-after.png")
            if "take1/board-after.png" in tape.getnames()
            else None
        )
        return rows, images, result, forecasts, json.loads(contents("meta.json")), end


def confirmed_input(row, viewport, last_seq):
    p = row["input"]
    x, y = (row["params"][k] for k in ("x", "y"))
    assert p["point"] == [viewport["board"][0] + x, viewport["board"][1] + y]
    assert all(abs(a - b) < 1.5 for a, b in zip(p["cursor"], p["point"], strict=True))
    move, down, up = (p[k] for k in ("pointer", "down", "up"))
    assert last_seq < move["seq"] < down["seq"] < up["seq"]
    assert down["emissions"] == up["emissions"] == 2
    assert (
        row["ns"] < int(move["start_ns"]) <= int(move["end_ns"]) <= p["before_down_ns"]
    )
    assert (
        p["before_down_ns"]
        < int(down["start_ns"])
        <= int(down["end_ns"])
        < int(up["start_ns"])
        <= int(up["end_ns"])
    )
    return up["seq"]


def observed_states(indices, rows, images, end, result):
    sampled = {}

    def measure(key):
        if key not in sampled:
            sampled[key] = settled_state(images[key], 5)
        return sampled[key]

    for k, i in enumerate(indices):
        next_i = indices[k + 1] if k + 1 < len(indices) else len(rows) - 1
        states = [measure(rows[j]["image"]) for j in range(i + 1, next_i + 1)]
        # The final independent crop also precedes release of the input lease.
        if k + 1 == len(indices) and end is not None:
            assert result["final_ns"] > int(rows[i]["input"]["up"]["end_ns"])
            states.append(settled_state(end, 5))
        boundary = None
        if k + 1 < len(indices):
            boundary = board_state(images[rows[next_i]["image"]], 5)
        elif end is not None:
            boundary = board_state(end, 5)
        yield states, boundary


def verify(folder, fixture, role, protocol, original):
    artifact = read(folder / "job.json")
    ids = identities(original, role)
    assert (artifact["board"], artifact["role"], artifact["notebook"]) == (
        fixture,
        role,
        ids["candidate"],
    )
    assert (
        artifact["surface"] != artifact["previous_surface"]
        and artifact["end_ns"] > artifact["start_ns"]
    )
    assert (folder / "launch-url.txt").read_text().strip() == read(
        ROOT / "protocol.json"
    )["source"] + "#" + fixture
    rows, images, result, forecasts, meta, end = read_run(folder)
    assert (
        meta["surface"] == artifact["surface"]
        and meta["helper_sha256"] == ids["module"]
    )
    assert meta["agent_sha256"] == ids["candidate_agent"] and meta["click_limit"] == 50
    assert all(meta["info"][k] == protocol[k] for k in ("controls", "description"))
    viewport = read(folder / "viewport.json")
    assert (viewport["columns"], viewport["rows"]) == (5, 5)
    if os.environ.get("RECHECK_PUZZLE_OCR") == "1":
        opening_status = read_status(folder / "status-before.png")
        assert opening_status["moves"] == 0 and not opening_status["completed"]
    assert meta["board"] == viewport["board"] and meta["status"] == viewport["status"]
    solver = (trial if role == "candidate" else load_trial()).TogglePuzzle(True)
    by_frame = {f["frame"]: f for f in forecasts}
    assert len(by_frame) == len(forecasts)
    seen = set()
    moves, indices = [], []
    last_seq = -1
    for i, row in enumerate(rows):
        assert row["view"] == rows[0]["view"] and row["surface"] == meta["surface"]
        assert 0 < int(row["source_frame"]) <= row["frame"]
        if i:
            old = rows[i - 1]
            assert old["ns"] < row["ns"] and old["frame"] < row["frame"]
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
            last_action=row["last_action"],
            elapsed_s=row["elapsed_s"],
        )
        action = solver.decide(images[row["image"]], obs)
        assert action == (row["tool"], row["params"])
        if row["tool"] == "skip":
            assert "input" not in row and row["frame"] not in by_frame
            continue
        before, cell, _, frame = solver.pending
        assert before == board_state(images[row["image"]], 5) and frame == row["frame"]
        expected = (
            solver.forecast
            if role == "candidate"
            else {
                "effect": solver.effects[cell],
                "expected": before ^ solver.effects[cell],
            }
            if cell in solver.effects
            else None
        )
        forecast = by_frame.pop(row["frame"], None)
        if forecast is not None:
            assert expected is not None and all(
                forecast[k] == value for k, value in expected.items()
            )
            assert (
                forecast["before"] == before
                and forecast["cell"] == cell
                and row["ns"] < forecast["made_ns"]
            )
            assert forecast["expected"] == before ^ forecast["effect"]
        elif "unissued" not in row:
            assert expected is None
        if "input" not in row:
            assert i == len(rows) - 1 and (
                result["stop"] == "interrupted" or "unissued" in row
            )
            continue
        last_seq = confirmed_input(row, viewport, last_seq)
        if forecast is not None:
            assert forecast["made_ns"] < int(row["input"]["pointer"]["start_ns"])
        moves.append(
            {
                "cell": cell,
                "first": cell not in seen,
                "frame": frame,
                "forecast": forecast,
            }
        )
        indices.append(i)
        seen.add(cell)
    assert not by_frame
    if "clicks" in result:
        assert result["clicks"] == len(indices)
    if "release" in result:
        assert (
            result["release"]["seq"] > last_seq and result["release"]["emissions"] == 0
        )
    else:
        assert artifact["exit"] and result["stop"] == "interrupted"
    if "observations" in result:
        assert result["observations"] == len(rows)
    outcomes = list(observed_states(indices, rows, images, end, result))
    for move, (states, boundary) in zip(moves, outcomes, strict=True):
        forecast = move["forecast"]
        if forecast:
            predicted = forecast["expected"]
            move["matched_two_frames_before_next_input"] = any(
                a == b == predicted for a, b in zip(states, states[1:])
            )
            move["at_next_input_or_final_crop"] = (
                boundary == predicted if boundary is not None else None
            )
    valid = [m for m in moves if m["forecast"]]
    first = [
        m for m in valid if m["first"] and m["forecast"].get("source") == "diagram"
    ]
    confirmed = [m for m in first if m["forecast"]["calibrated"]]

    def totals(group):
        return {
            "forecasts": len(group),
            "matched_twice_before_another_press": sum(
                m["matched_two_frames_before_next_input"] for m in group
            ),
            "at_next_input_or_final_crop": sum(
                m["at_next_input_or_final_crop"] is True for m in group
            ),
            "missing_boundary_picture": sum(
                m["at_next_input_or_final_crop"] is None for m in group
            ),
        }

    info = {
        "board": fixture,
        "role": role,
        "stop": result["stop"],
        "error": result.get("error"),
        "physical_clicks": len(moves),
        "observations": len(rows),
        "release_receipt_present": "release" in result,
        "all_forecasts": totals(valid),
        "first_click_diagrams": totals(first),
        "calibrated_first_clicks": totals(confirmed),
        "seconds_to_last_physical_release": round(
            (int(rows[indices[-1]]["input"]["up"]["end_ns"]) - rows[0]["ns"]) / 1e9, 3
        )
        if indices
        else None,
        "unconfirmed_frames": [
            m["frame"] for m in valid if not m["matched_two_frames_before_next_input"]
        ],
    }
    if artifact["exit"]:
        assert result["stop"] == "interrupted" and result["error"] and end is None
        info["completed"] = info["displayed_moves"] = None
    else:
        status = read(folder / "status-reads.json")
        for when, label in status.items():
            assert (
                label["sha256"]
                == sha256(
                    (folder / ("status-" + when + ".png")).read_bytes()
                ).hexdigest()
            )
            if os.environ.get("RECHECK_PUZZLE_OCR") == "1":
                assert read_status(folder / ("status-" + when + ".png")) == label
        assert status["before"]["moves"] == 0 and not status["before"]["completed"]
        info.update(
            completed=status["after"]["completed"],
            displayed_moves=status["after"]["moves"],
            final_lit=board_state(end, 5).bit_count(),
        )
    binding = read(folder / "candidate-replay.json")
    assert (
        binding["module_sha256"] == ids["module"]
        and binding["agent_sha256"] == ids["candidate_agent"]
    )
    assert binding["decision_count"] == len(rows) and binding["click_requests"] == sum(
        r["tool"] == "click" for r in rows
    )
    alternate = read(folder / "parent-replay.json")
    assert (
        alternate["module_sha256"] == ids["previous_module"]
        and alternate["agent_sha256"] == ids["parent_agent"]
    )
    return info


def check():
    protocol, ids = (read(HERE / name) for name in ("protocol.json", "identity.json"))
    assert (
        ids["candidate"] == protocol["candidate"]
        and ids["parent"] == protocol["parent"]
    )
    assert sha256((HERE / "tile_toggle.py").read_bytes()).hexdigest() == ids["module"]
    runs = {
        name: verify(HERE / name, board, role, protocol, ids)
        for name, board, role in protocol["games"]
    }
    previous_end = 0
    for name, _, _ in protocol["games"]:
        job = read(HERE / name / "job.json")
        assert job["start_ns"] > previous_end
        previous_end = job["end_ns"]
    pairs = {}
    for mode in ("fixed", "random"):
        name = "repeat-" + mode
        previous = ROOT / "split-grid-lines" / ("fresh5" + mode)
        assert (
            runs[name]["board"]
            == (previous / "launch-url.txt").read_text().strip().split("#", 1)[1]
        )
        past = read(ROOT / "split-grid-lines/status-reads.json")["fresh5" + mode]
        assert (
            past["completed"]
            and past["sha256"]
            == sha256((previous / "status-after.png").read_bytes()).hexdigest()
        )
        pairs[name] = {
            **compare_printed_openings(previous, HERE / name, 5),
            "parent_moves": past["moves"],
            "trial_moves": runs[name]["displayed_moves"],
        }
        name = "new-" + mode
        a, b = (name + "-parent", name + "-trial")
        assert runs[a]["board"] == runs[b]["board"]
        pairs[name] = {
            **compare_printed_openings(HERE / a, HERE / b, 5),
            "parent_moves": runs[a]["displayed_moves"],
            "trial_moves": runs[b]["displayed_moves"],
        }
    separately_registered = read(HERE / "recovery.json")
    assert separately_registered["candidate"] == ids["candidate"]
    recovery = {}
    for name, board, role in separately_registered["games"]:
        assert read(HERE / name / "job.json")["start_ns"] > previous_end
        assert board == runs["repeat-random"]["board"] and role == "candidate"
        recovery[name] = {
            **verify(HERE / name, board, role, protocol, ids),
            "same_seed_opening": compare_printed_openings(
                HERE / "repeat-random", HERE / name, 5
            ),
        }
    return {"runs": runs, "paired_boards": pairs, "separate_recovery": recovery}


if __name__ == "__main__":
    if sys.argv[1:]:
        name = sys.argv[1]
        spec = read(HERE / "protocol.json")
        _, board, role = next(
            row
            for row in spec["games"] + read(HERE / "recovery.json")["games"]
            if row[0] == name
        )
        result = verify(HERE / name, board, role, spec, read(HERE / "identity.json"))
    else:
        result = check()
    print(json.dumps(result, indent=2))
