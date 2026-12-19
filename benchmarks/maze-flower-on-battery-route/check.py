"""Verify the floor scores, original pictures, acknowledged actions and the dated comparisons."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
week = run_path(str(BENCH / "maze-week-later/check.py"))
compare = week["compare"]
read_game = week["read_game"]
read_picture = week["read_picture"]
printed_date = week["printed_date"]


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def describe(game):
    summary, rows = game
    best = summary.get("best") or max(summary["attempts"], key=lambda v: v["peak"])
    full = summary["wall_capped_s"] is None
    grid = week["GRID"] if full else range(min(rows), max(rows) + 1, 4)
    return dict(
        points=best["peak"],
        floor=best["peak_floor"],
        food=best["peak_nutrients"],
        score_picture=best["peak_picture"],
        attempts=[r["peak"] for r in summary["attempts"]]
        if summary["attempts"] is not None
        else None,
        game_seconds=summary["game_s"],
        full_ten_minutes=full,
        delivered=len(rows),
        gateway_replies=summary["gateway_replies"],
        missing=[n for n in grid if n not in rows],
        errors=summary["errors"],
        bad_receipts=summary["bad_receipts"],
        clean=full and summary["clean"],
        raw_score=summary["raw_score"],
        gateway_score=summary["gateway_score"],
    )


def load_game(folder, day, role, ids, packed):
    archive = read(folder / "run.json.gz")
    record = archive["practice"]
    (official,) = archive["official"]
    cap = official["render_stats"]["wall_capped_s"]
    if "wall_capped_s" in record:
        assert record["wall_capped_s"] == cap
    reader = read_game
    if cap is not None:
        from partial import read_capped

        reader = read_capped
    summary, ordered = reader(folder, day, ids[role], ids[role + "_agent"])
    summary.update(
        game_s=record["game_s"],
        wall_capped_s=cap,
        gateway_replies=archive["official"][0]["cadence_stats"]["replies"],
    )
    rows = {r["frame"]: r for r in ordered}
    if packed:
        evidence = read(folder / "run.json.gz")
        raw = read(folder / "practice.json.gz")
        assert all(raw[k] == value for k, value in evidence["practice"].items())
        assert raw.get("maze_attempts", []) == evidence["attempts"]
        assert raw["minutes"] == 10 and raw["wall_capped_s"] == cap
        assert raw["practice_request_builder"] == "reuse-tool-catalog"
        assert (
            read(folder / "gga_run_details.json.gz")["per_game_results"]
            == evidence["official"]
        )
        job = read(folder / "job.json")
        assert job["date"] == day and job["notebook"] == ids[role]
        assert (job["exit"] == 0) == (cap is None) and 0 < job["start_ns"] < job[
            "end_ns"
        ]
        opening = read(folder / "opening.json")
        summary["confirmed_walls"] = opening["walls"]
        assert day == opening["pictured_date"]
        assert (
            len(opening["frames"]) == 2
            and opening["frames"][1] - opening["frames"][0] == 4
        )
        for frame, name in zip(opening["frames"], opening["images"], strict=True):
            picture = folder / "pictures" / (name + ".jpg")
            assert (
                sha256(picture.read_bytes()).hexdigest()
                == name
                == rows[frame]["image_sha256"]
            )
            assert printed_date(picture) == day
            board, hud = read_picture(picture)
            assert (hud["floor"], hud["nutrients"]) == (1, 1)
            assert "".join("#" if c == "#" else "." for c in board) == opening["walls"]
        for frame, name in read(folder / "comparison.json").items():
            picture = folder / "pictures" / (name + ".jpg")
            assert (
                sha256(picture.read_bytes()).hexdigest()
                == rows[int(frame)]["image_sha256"]
                == name
            )
    return summary, rows


def comparison(reference, trial):
    assert reference[0]["seed"] == trial[0]["seed"]
    if "confirmed_walls" in reference[0] and "confirmed_walls" in trial[0]:
        assert reference[0]["confirmed_walls"] == trial[0]["confirmed_walls"]
    else:
        assert reference[0]["opening_layout"] == trial[0]["opening_layout"]
    report = compare(reference[1], trial[1])
    end = min(max(reference[1]), max(trial[1]))
    first = report["first_difference"]
    if first is not None and first["frame"] > end:
        report["first_difference"] = first = None
    if first is not None:
        first["reference"] = first.pop("selected")
        if "following_counters" in first:
            later = first["following_counters"]
            later["reference"] = later.pop("selected")
    full = all(arm[0]["wall_capped_s"] is None for arm in (reference, trial))
    prefix = [
        max(r["hud"]["score"] for f, r in arm[1].items() if f <= end and r.get("hud"))
        for arm in (reference, trial)
    ]
    return dict(
        reference=describe(reference),
        trial_minus_reference=trial[0]["peak"] - reference[0]["peak"] if full else None,
        through_shared_frame=dict(
            frame=end, seconds=end / 20, reference_peak=prefix[0], trial_peak=prefix[1]
        ),
        **report,
    )


def known(entry, ids):
    day = entry["date"]
    folder = HERE / day
    trial = load_game(folder, day, "candidate", ids, True)
    assert read(folder / "job.json")["role"] == "trial"
    parent = load_game(BENCH / entry["reference"], day, "parent", ids, False)
    info = dict(trial=describe(trial), versus_parent=comparison(parent, trial))
    if "control" in entry:
        baseline = load_game(BENCH / entry["control"], day, "selected", ids, False)
        info["versus_installed"] = comparison(baseline, trial)
        floor = min(describe(g)["floor"] for g in (baseline, trial))
        milestones = {}
        for label, (_, turns) in (("installed", baseline), ("trial", trial)):
            pickups = []
            for r in turns.values():
                hud = r.get("hud") or {}
                if hud.get("floor") == floor and (
                    not pickups or hud["nutrients"] > pickups[-1]["nutrients"]
                ):
                    pickups.append(
                        dict(seconds=r["seconds"], picture=r["image_sha256"], **hud)
                    )
            milestones[label] = pickups
        info["shared_peak_floor_readings"] = milestones
    receipt = read(folder / "comparison.json")
    kept = {int(f) for f in receipt}
    assert set(entry["keep_frames"]).intersection(trial[1]) <= kept
    info["minimum_points"] = entry["minimum_points"]
    info["passed_score_and_delivery"] = (
        trial[0]["peak"] >= entry["minimum_points"] and info["trial"]["clean"]
    )
    return info


def first_changed_walk(folder, game, difference):
    if (
        not difference
        or difference["reason"] != "different control on the same picture"
    ):
        return None
    frame = difference["frame"]
    old, new = (game[role][1][frame] for role in ("selected", "trial"))
    board = old.get("maze_tiles")
    if not board or not old.get("hud") or any(r.get("key") is None for r in (old, new)):
        return None
    assert board == new["maze_tiles"] and old["hud"] == new["hud"]
    assert old["image_sha256"] == new["image_sha256"]
    evidence = run_path(str(HERE / "inspect_fork.py"))
    steps = evidence["distances"](board, board.index("@"))
    return dict(
        frame=frame,
        picture=old["image_sha256"],
        retained_original_jpeg=any(
            (folder / role / "pictures" / (old["image_sha256"] + ".jpg")).is_file()
            for role in game
        ),
        starting_charge=old["hud"]["battery"],
        trial_key=new["key"],
        installed_key=old["key"],
        exit_charge_by_key=evidence["first_moves"](board, old["hud"]["battery"]),
        walking_steps_to_flowers=sorted(n for j, n in steps.items() if board[j] == "f"),
        walking_steps_to_batteries=sorted(
            n for j, n in steps.items() if board[j] == "b"
        ),
    )


def fresh(ids, folder):
    protocol = read(HERE / "fresh/protocol.json")
    assert (protocol["trial"], protocol["selected"]) == (
        ids["candidate"],
        ids["selected"],
    )
    (entry,) = protocol["dates"]
    game, jobs = {}, []
    for role in entry["order"]:
        name = "candidate" if role == "trial" else "selected"
        game[role] = load_game(folder / role, entry["date"], name, ids, True)
        job = read(folder / role / "job.json")
        assert job["role"] == role
        jobs.append(job)
    assert jobs[0]["end_ns"] <= jobs[1]["start_ns"]
    report = comparison(game["selected"], game["trial"])
    delta = report["trial_minus_reference"]
    result = dict(
        date=entry["date"],
        trial=describe(game["trial"]),
        versus_installed=report,
        clean_win=delta is not None
        and delta > 0
        and all(g[0]["clean"] for g in game.values()),
    )
    rendering = {}
    for role, (summary, rows) in game.items():
        (official,) = read(folder / role / "gga_run_details.json.gz")[
            "per_game_results"
        ]
        stats = official["render_stats"]
        rendering[role] = {
            k: stats[k] for k in ("game_s", "episode_wall_s", "wall_s", "speed", "cpus")
        }
        assert rendering[role]["game_s"] == summary["game_s"]
        assert stats["wall_s"] == 840
        if summary["wall_capped_s"] is not None:
            rendering[role]["missed_turn_timing"] = summary["gap_timing"]
        if folder == HERE / "fresh":
            sample = read(folder / (role + "-cpu.json"))
            assert sample["notebook"] == summary["notebook"]
            assert sample["first_frame"] in rows and sample["last_frame"] in rows
            assert (
                sample["first_frame"] <= sample["last_frame"]
                and sample["interval_ns"] > 0
            )
            assert len(set(sample["available_cpus"])) == stats["cpus"]
            second = sample["interval_ns"] / 1e9
            rendering[role]["cpu_sample_seconds"] = round(second, 3)
            rendering[role]["sampled_cores"] = {
                name: round(ticks / sample["clock_ticks_per_second"] / second, 2)
                for name, ticks in sample["cpu_ticks"].items()
            }
    if folder == HERE / "fresh/mac":
        result["first_changed_walk"] = first_changed_walk(
            folder, game, report["first_difference"]
        )
    result["rendering"] = rendering
    return result


def check(only=None):
    ids = read(HERE / "identity.json")
    prior = read(BENCH / "maze-july-board-filter/identity.json")
    stable = read(BENCH / "maze-flower-rescue/identity.json")
    ids.update(selected=stable["selected"], selected_agent=stable["selected_agent"])
    assert (prior["candidate"], prior["candidate_agent"]) == (
        ids["parent"],
        ids["parent_agent"],
    )
    assert sha256((HERE / "route.patch").read_bytes()).hexdigest() == ids["route_patch"]
    protocol = read(HERE / "protocol.json")
    assert all(ids[k] == protocol[k] for k in ("selected", "parent", "candidate"))
    result = {}
    jobs = []
    for entry in protocol["games"]:
        day = entry["date"]
        if only in (None, day):
            result[day] = known(entry, ids)
            jobs.append(read(HERE / day / "job.json"))
    if len(jobs) == 2:
        assert jobs[0]["end_ns"] <= jobs[1]["start_ns"]
    if only in (None, "fresh", "fresh-linux"):
        linux = fresh(ids, HERE / "fresh")
        result["fresh_linux"] = linux
        full = (
            linux["trial"]["full_ten_minutes"]
            and linux["versus_installed"]["reference"]["full_ten_minutes"]
        )
        if not full and only != "fresh-linux":
            completion = read(HERE / "fresh/completion.json")
            assert completion["date"] == linux["date"] and completion["order"] == [
                "trial",
                "selected",
            ]
            result["fresh_mac"] = fresh(ids, HERE / "fresh/mac")
    if only in (None, "fresh"):
        registry = read(HERE / "registry.json")
        installed = registry["registry_after_host_finished"]
        assert set(installed) == {"mac", "linux"}
        assert registry["registered_selected"] == ids["selected"]
        for record in installed.values():
            assert record["sha256"] == ids["selected"]
            assert record["resolved_filename"] == ids["selected"] + ".ipynb"
            assert record["filename"] == "current.ipynb" and record["bytes"] > 0
        assert installed["mac"]["bytes"] == installed["linux"]["bytes"]
    if not result:
        raise ValueError("Unknown game")
    return result


if __name__ == "__main__":
    print(json.dumps(check(*sys.argv[1:]), indent=2))
