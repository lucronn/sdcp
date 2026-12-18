"""Rebuild the release decision from the original picture and practice journals."""

import gzip
import json
import re
import tarfile
from hashlib import sha256
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PREVIOUS = BASE.parent / "decision-timing/race-request-preparation/picture-strips"
GAMES = {"blarglike", "cavebots", "off_line", "asteroid_capitalist"}


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay(host, ids):
    original = read(PREVIOUS / "linux-installation.json")["turns"][:16]
    assert [row["frame"] for row in original] == list(range(4, 65, 4))
    full = read(HERE / f"{host}-optics.json.gz")
    opening = read(HERE / f"{host}-opening-optics.json.gz")
    assert full == read(BASE / f"{host}-optics.json.gz")
    assert len(full["rows"]) == 269 and len(opening["rows"]) == 16
    assert opening["formats"] == full["formats"] and len(full["formats"]) == 5
    assert opening["synthetic"] == full["synthetic"] and len(full["synthetic"]) == 12
    assert opening == read(HERE / "mac-opening-optics.json.gz")
    assert [(r["frame"], r["sha256"]) for r in opening["rows"]] == [
        (r["frame"], r["image_sha256"]) for r in original
    ]
    data = read(HERE / f"{host}-opening.json.gz")
    assert len(data["pairs"]) == 9
    numbers = {}
    for mode, source_name in (
        ("parent", "previous_sources"),
        ("candidate", "candidate_sources"),
    ):
        assert data["source"][mode] == ids[source_name]["agent.py"]
        runs = [pair[mode] for pair in data["pairs"]]
        stages = data["diagnostics"][mode]
        for rows in [*runs, stages]:
            for row, old in zip(rows, original, strict=True):
                assert (row["frame"], row["image"], row["tool"], row["params"]) == (
                    old["frame"],
                    old["image_sha256"],
                    old["tool"],
                    old["params"],
                )
                assert row["cpu_ns"] > 0 and row["wall_ns"] > 0
        numbers[mode] = dict(
            total_cpu_ms=median(sum(r["cpu_ns"] for r in run) for run in runs) / 1e6,
            last_turn_cpu_ms=median(run[-1]["cpu_ns"] for run in runs) / 1e6,
            last_turn_diagnostic_ms={
                k: v / 1e6 for k, v in stages[-1]["stages_ns"].items()
            },
        )
    for parent, candidate in zip(
        *[data["diagnostics"][mode] for mode in ("parent", "candidate")], strict=True
    ):
        if parent["frame"] > 4:
            assert (
                len(parent["cells"]) == 600
                and len(parent["board"]) == len(parent["levels"]) == 64
            )
            assert all(
                k in parent and k in candidate
                for k in ("board", "levels", "cells", "hud")
            )
        for field in ("board", "levels", "cells", "hud"):
            assert parent.get(field) == candidate.get(field)
    p, c = numbers["parent"], numbers["candidate"]
    reduction = 100 * (1 - c["total_cpu_ms"] / p["total_cpu_ms"])
    return dict(
        **numbers,
        reduction_pct=round(reduction, 2),
        passed=reduction >= 15 and c["last_turn_cpu_ms"] <= p["last_turn_cpu_ms"],
    )


def score_game(game, duration):
    ep, rows = game["receipt"], game["turns"]
    grid = ep["decision_grid"]
    assert ep["minutes"] * 60 == duration
    assert all(
        row["fps"] == 20
        and row["grid_frames"] == 4
        and row["seconds"] == row["frame"] / 20
        for row in rows
    )
    assert (
        ep["practice_date"] == "2026-03-11"
        and ep["practice_request_builder"] == "reuse-tool-catalog"
    )
    frames = [r["frame"] for r in rows]
    assert (
        sorted(set(frames)) == frames
        and len(frames)
        == ep["steps"]
        == grid["observed_points"]
        == ep["decision_timing"]["paired_calls"]
    )
    scheduled = set(range(4, round(20 * duration), 4))
    assert set(frames) <= scheduled
    assert (grid["first_frame"], grid["last_frame"]) == (frames[0], frames[-1])
    assert grid["unobserved_points"] == (frames[-1] - frames[0]) // 4 + 1 - len(frames)
    assert all(
        r["agent_cpu_ns"] >= 0 and 0 <= r["agent_wall_ns"] <= r["relay_ms"] * 1e6 + 501
        for r in rows
    )
    clean = (
        game["gateway_status"] == "ok"
        and ep["game_s"] == duration
        and ep["wall_capped_s"] is None
        and all(row["ok"] for row in rows)
        and not any(ep[k] for k in ("agent_errors", "refused", "dropped"))
    )
    result = dict(
        turns=len(frames),
        scheduled=len(scheduled),
        missing=sorted(scheduled - set(frames)),
        clean=clean,
        elapsed_game_s=ep["game_s"],
        median_agent_cpu_ms=round(median(r["agent_cpu_ns"] for r in rows) / 1e6, 4),
    )
    by_frame = {r["frame"]: r for r in rows}
    delays = []
    for gap in grid["gap_receipts"]:
        turn = by_frame[gap["issued_frame"]]
        elapsed = turn["agent_wall_ns"] / 1e6
        delays.append(
            dict(
                frame=turn["frame"],
                next_frame=gap["next_frame"],
                tool=turn["tool"],
                picture=turn["image_sha256"],
                relay_ms=turn["relay_ms"],
                agent_wall_ms=round(elapsed, 4),
                agent_cpu_ms=round(turn["agent_cpu_ns"] / 1e6, 4),
                outside_agent_ms=round(turn["relay_ms"] - elapsed, 4),
                already_rendered=gap["already_rendered"],
                elapsed_clock=gap["wall_clock_only"],
                unresolved=gap["unresolved"],
            )
        )
    result["late_replies"] = delays
    if ep["game"] == "blarglike":
        start = ep["opening_layout"]
        assert (start["columns"], start["rows"], len(start["walls"])) == (30, 20, 600)
        assert start["pictured_date"] == ep["practice_date"]
        assert all(
            by_frame[frame]["image_sha256"] == picture
            for frame, picture in zip(start["frames"], start["images"], strict=True)
        )
        peak = ep["displayed_peak"]
        [row] = [r for r in rows if r["frame"] == peak["frame"]]
        assert (
            row["image_sha256"] == game["peak_image"]
            and row["hud"]["score"] == peak["score"]
        )
        assert peak["score"] == max(r["hud"]["score"] for r in rows if "hud" in r)
        result.update(
            seed=ep["seed"],
            opening_walls_sha256=sha256(start["walls"].encode()).hexdigest(),
            peak=peak["score"],
            peak_frame=row["frame"],
            peak_image=game["peak_image"],
            floor_changes=[r["frame"] for r in rows if r.get("floor_transition")],
        )
    return result


def game_records(host, label, ids):
    source = read(HERE / "games" / f"{host}-{label}.json.gz")
    assert source["notebook"] == ids["parent" if label == "parent" else "candidate"]
    times = read(HERE / "run-order.json")[host][label]
    assert times["practice_sha256"] == source["sources"]["practice.json"]
    assert times["notebook"] == source["notebook"]
    assert times["listener_ready_unix_ns"] < times["receipt_written_unix_ns"]
    kind = "previous_sources" if label == "parent" else "candidate_sources"
    assert (
        source["agent"] == ids[kind]["agent.py"]
        and source["jpeg_module"] == ids[kind]["jpeg_rows.py"]
    )
    entries = {g["receipt"]["game"]: g for g in source["games"]}
    assert len(source["parquet"]) == len(entries) == len(source["games"])
    assert all(
        g["receipt"]["gateway_row"] in source["parquet"] for g in entries.values()
    )
    return entries


def assess():
    ids = read(HERE / "identity.json")
    fields = read(HERE / "opening-fields.json")
    with tarfile.open(PREVIOUS / "linux-new.wires.tar.gz") as tape:
        assert (
            fields["wire_sha256"]
            == sha256(tape.extractfile("blarglike/4.pb").read()).hexdigest()
        )
    assert (
        digest(HERE / "opening-fields.json")
        == "d367a920d04e799940a58b7e432bb3cf75b96a5a7e405b49df26fc1ef87843b9"
    )
    result = {}
    for host in ("mac", "linux"):
        times = read(HERE / "run-order.json")[host]
        order = (
            ["candidate", "parent", "circuit"]
            if host == "mac"
            else ["parent", "candidate", "circuit"]
        )
        for first, second in zip(order, order[1:]):
            assert (
                times[first]["receipt_written_unix_ns"]
                <= times[second]["listener_ready_unix_ns"]
            )
        paired = {}
        runs = {}
        for label in ("parent", "candidate"):
            games = game_records(host, label, ids)
            assert set(games) == {"blarglike"}
            paired[label] = score_game(games["blarglike"], 48)
            runs[label] = games["blarglike"]["turns"]
        # Same delivered frame, same full source image and identical chosen control.
        # A shifted decision after a miss is excluded even if the maze looks similar.
        parent_frames = {r["frame"]: r for r in runs["parent"]}
        paired_clocks = []
        for r in runs["candidate"]:
            other = parent_frames.get(r["frame"])
            if other and all(
                other[key] == r[key] for key in ("image_sha256", "tool", "params")
            ):
                paired_clocks.append((other["agent_cpu_ns"], r["agent_cpu_ns"]))
        matched = dict(calls=len(paired_clocks))
        if paired_clocks:
            matched.update(
                zip(
                    ("parent_cpu_ms", "candidate_cpu_ms"),
                    (round(median(v) / 1e6, 4) for v in zip(*paired_clocks)),
                )
            )
        full = game_records(host, "circuit", ids)
        assert set(full) == GAMES
        circuit = {k: score_game(v, 30) for k, v in full.items()}
        log = (HERE / f"{host}-suite.log").read_text()
        matches = re.findall(r"^Ran (\d+) tests? in [\d.]+s$", log, re.MULTILINE)
        assert len(matches) == 1 and int(matches[0]) > 0
        r = replay(host, ids)
        parent, candidate = paired["parent"], paired["candidate"]
        assert parent["seed"] == candidate["seed"] == circuit["blarglike"]["seed"]
        assert (
            parent["opening_walls_sha256"]
            == candidate["opening_walls_sha256"]
            == circuit["blarglike"]["opening_walls_sha256"]
        )
        paired_ok = (
            parent["clean"]
            and candidate["clean"]
            and candidate["peak"] >= parent["peak"]
            and len(candidate["missing"]) <= len(parent["missing"])
        )
        circuit_ok = all(
            g["clean"] and not g["missing"] and g["turns"] == 149
            for g in circuit.values()
        )
        suite_ok = log.strip().endswith("OK")
        result[host] = dict(
            replay=r,
            paired=paired,
            same_frame_picture_and_action=matched,
            circuit=circuit,
            tests=int(matches[0]),
            suite_ok=suite_ok,
            passed=r["passed"] and paired_ok and circuit_ok and suite_ok,
        )
    return dict(
        parent=ids["parent"],
        candidate=ids["candidate"],
        hosts=result,
        qualified=all(h["passed"] for h in result.values()),
    )


if __name__ == "__main__":
    outcome = assess()
    ids = read(HERE / "identity.json")
    registrations = read(HERE / "registries.json")
    expected = ids["candidate" if outcome["qualified"] else "parent"]
    expected_sources = ids[
        "candidate_sources" if outcome["qualified"] else "previous_sources"
    ]
    for host in ("mac", "linux"):
        selected = registrations[host]
        assert (
            selected["notebook"] == expected
            and selected["target"] == f"by-sha256/{expected}.ipynb"
        )
        assert all(
            selected["selected_modules"][k] == expected_sources[k]
            for k in ("agent.py", "jpeg_rows.py")
        )
        if host == "mac":
            assert selected["editable"] == expected_sources
    frame_image = digest(HERE / "turn-180.jpg")
    comparisons = {}
    for label in ("parent", "candidate"):
        turns = game_records("mac", label, ids)["blarglike"]["turns"]
        [idx] = [i for i, r in enumerate(turns) if r["frame"] == 180]
        r = turns[idx]
        assert (
            r["image_sha256"] == frame_image
            and r["tool"] == "skip"
            and r["params"] == {}
        )
        comparisons[label] = dict(
            next_frame=turns[idx + 1]["frame"],
            relay_ms=r["relay_ms"],
            agent_wall_ms=round(r["agent_wall_ns"] / 1e6, 4),
            agent_cpu_ms=round(r["agent_cpu_ns"] / 1e6, 4),
        )
    outcome["mac_frame_180"] = dict(image=frame_image, **comparisons)
    print(json.dumps(outcome, indent=2))
