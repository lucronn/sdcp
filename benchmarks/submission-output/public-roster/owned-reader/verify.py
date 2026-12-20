"""Rebuild the stock organizer comparison from both hosts' original files."""

import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
ROSTER = HERE.parent
SUBMISSION = ROSTER.parent
RACING = SUBMISSION.parent / "racing-health"
sys.path.insert(0, str(SUBMISSION))
from submission_output import (
    audit_file,
    by_game,
    classify,
    participant_health,
    roster_coverage,
)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def games(folder, registry, minutes=None):
    import polars as pl

    detail = read(folder / "gateway/gga_run_details.json")
    rows = pl.read_parquet(folder / "gateway/submission.parquet").to_dicts()
    scores = classify(rows, detail)
    requested = (
        registry
        if minutes is None
        else {
            **registry,
            "games": {
                k: {**v, "minutes": minutes} for k, v in registry["games"].items()
            },
        }
    )
    coverage = roster_coverage(scores, detail, requested)
    by_id = by_game(coverage["games"])
    episodes = by_game(detail["per_game_results"])
    log = (folder / "gateway/process.log").read_text()
    order = sorted(
        registry["games"],
        key=lambda game: hashlib.sha256(("gga-order-v1:" + game).encode()).hexdigest(),
    )
    starts = re.findall(r"^\[GGA\] Game (\d+)/(\d+): (\w+) ", log, re.MULTILINE)
    assert starts == [
        (str(i), str(len(order)), game) for i, game in enumerate(order, 1)
    ]
    assert len(order) == 4 and set(order) == set(episodes) == set(by_game(rows))
    assert "[GGA Gateway] Evaluation complete" in log
    (duration,) = re.findall(
        r"^\[GGA Gateway\]   Total time: ([0-9.]+)s ", log, re.MULTILINE
    )
    health = participant_health(folder / "participant/process.log")
    report = []
    for game in order:
        recorded, episode = by_id[game], episodes[game]
        problems = recorded["problems"].copy()
        cadence = episode.get("cadence_stats") or {}
        render = episode.get("render_stats") or {}
        replies, refused, skips = (
            cadence.get(k) for k in ("replies", "refused", "skipped")
        )
        counts_valid = all(type(v) is int and v >= 0 for v in (replies, refused, skips))
        applied = (
            replies - refused if counts_valid and skips + refused <= replies else None
        )
        scheduled = recorded["scheduled"]
        if applied is None or applied * 100 < 99 * scheduled:
            problems.append(
                "fewer than 99% of scheduled decisions have an applied reply"
            )
        retried = "first_attempt" in episode or episode.get("crashed_twice", False)
        if retried or "replay" in episode or f"[GGA][{game}] The game crashed" in log:
            problems.append("gateway reported a game crash or replay")
        report.append(
            dict(
                game=game,
                requested_s=recorded["expected_s"],
                game_s=recorded["rendered_s"],
                scheduled_frames=round(recorded["expected_s"] * 20),
                scheduled_decisions=scheduled,
                gateway_steps=recorded["steps"],
                applied_replies=applied,
                legal_skips=skips,
                other_applied=applied - skips if applied is not None else None,
                reply_percent=round(100 * applied / scheduled, 3)
                if applied is not None
                else None,
                action_errors=recorded["action_errors"],
                refused=refused,
                dropped=recorded["dropped"],
                cadence_dropped=recorded["cadence_dropped"],
                wall_capped_s=recorded["wall_capped_s"],
                game_retry=retried,
                browser_relaunches=cadence.get("relaunches"),
                input_timeouts=render.get("input_timeouts"),
                episode_wall_s=render.get("episode_wall_s"),
                raw_score=recorded.get("raw_score"),
                reading=recorded["reading"],
                parquet_score=recorded["file_score"],
                problems=problems,
            )
        )
    return dict(
        qualified=health["clean"] and all(not g["problems"] for g in report),
        gateway_wall_s=float(duration),
        participant=health,
        games=report,
    )


def verify():
    mac, linux = HERE / "mac", HERE / "linux"
    registry = read(ROSTER / "games.json")
    notebook = RACING / "color-planes/owned/candidate.ipynb"
    identity = digest(notebook)
    cells = [c for c in read(notebook)["cells"] if c["cell_type"] == "code"]
    (agent_cell,) = [c for c in cells if c["id"] == "agent"]
    agent_code = "".join(agent_cell["source"]).split("\n", 1)[1]
    agent_hash = hashlib.sha256(agent_code.encode()).hexdigest()
    helpers = sorted(
        [
            "change_grid_v1.so",
            "clear_search_v1.so",
            "jpeg_rows_v1.so",
            "mask_windows_v1.so",
            "merge_board_v1.so",
            "race_resize_v1.so",
        ]
    )
    for host in ("mac", "linux"):
        assert (
            read(RACING / "color-planes/owned/selection.json")[host]["active"]
            == identity
        )
    mac_note, lin_note = read(mac / "notebook.json"), read(linux / "notebook.json")
    assert mac_note["notebook_sha256"] == lin_note["sha256"] == identity
    assert mac_note["code_cells"] == lin_note["code_cells"] == [c["id"] for c in cells]
    assert mac_note["launcher_sha256"] == digest(HERE / "rehearse_local_stock.py")
    with tarfile.open(RACING / "visible-cap/runner.tar.xz") as archive:
        practice = archive.extractfile("runner/practice_notebook.py").read()
        assert (
            hashlib.sha256(practice).hexdigest() == mac_note["practice_runner_sha256"]
        )
    listener = read(mac / "participant/listening.json")
    assert (
        listener["notebook_sha256"] == identity
        and listener["pid"] == read(mac / "participant/entry.json")["pid"]
    )
    assert 0 < listener["port"] < 65536
    for folder in (
        mac / "participant",
        linux / "participant",
        linux / "save-dataset",
        linux / "save-competition",
    ):
        entry = read(folder / "entry.json")
        assert (
            entry["notebook_sha256"] == identity and entry["agent_sha256"] == agent_hash
        )
        assert entry["compiled_helpers"] == helpers
        if folder.parent == linux:
            assert entry["cells"] == len(cells)
            mount = (
                "generalist-gaming-agent"
                if folder.name == "save-dataset"
                else "competitions/generalist-gaming-agent"
            )
            assert (
                entry["sdk_path"]
                == f"/kaggle/input/{mount}/kaggle_evaluation/gga/gga_inference_server.py"
            )
    placeholders = {}
    for layout in ("save-dataset", "save-competition"):
        check = audit_file(linux / layout / "submission.parquet")
        assert check["kind"] == "save_placeholder"
        placeholders[layout] = check["rows"]
    request = read(linux / "launch.json")
    kits = [read(folder / "kit.json") for folder in (mac, linux)]
    assert (
        request["sha256"]
        == kits[1]["rehearse.py"]
        == digest(SUBMISSION / "rehearse.py")
    )
    assert (
        request["notebook_sha256"] == identity
        and request["launcher"] == "rehearse_public.py"
    )
    assert request["options"] == ["--roster-minutes", "0.5"]
    assert kits[1]["verified_game_assets"] == kits[0]["verified_game_assets"] > 0
    assert kits[0]["games.json"] == digest(ROSTER / "games.json")
    assert kits[0]["dataset_provenance.json"] == digest(linux / "provenance.json")
    for key, value in {**kits[1], **request["sdk"]}.items():
        if key != "rehearse.py":
            assert kits[0][key] == value, key
    for key, value in read(ROSTER / "linux/kit.json").items():
        if key != "rehearse.py":
            assert kits[0][key] == value, key
    status = read(mac / "gateway/process.json")
    assert (
        status["exit_code"] == 0
        and status["schedule_overrides"] == {}
        and status["elapsed_s"] > 0
    )
    assert read(linux / "gateway/result.json") == {"Succeeded": True}
    return dict(
        notebook_sha256=identity,
        organizer_zip_sha256=mac_note["organizer_zip_sha256"],
        verified_organizer_assets=kits[0]["verified_game_assets"],
        saves=placeholders,
        mac=games(mac, registry),
        linux=games(linux, registry, float(request["options"][1])),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, allow_nan=False))
