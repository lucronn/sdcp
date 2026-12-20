"""Reconcile the first real-game attempts and apply the published selection gates."""

from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from pathlib import Path
from runpy import run_path
import gzip
import json
import re
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
ROTATION = BENCH / "falling-blocks/placement/rotation"
sys.path[:0] = [
    str(BENCH / d)
    for d in ("maze-exits", "unfamiliar-paddle", "growing-trail/long-games")
]
from check_circuits import PUBLIC_GAMES, circuit, compare
from check_external import contents
from maze_pixels import counters, read_picture
from ordinary_outcomes import weak

JULY = "2026-07-23"
first_moves = run_path(str(BENCH / "maze-reserves/current-april/verify.py"))[
    "first_moves"
]
reply_intervals = run_path(
    str(BENCH / "decision-timing/notebook-cpu/practice_timing.py")
)["reply_intervals"]


def load(path):
    return json.loads(path.read_bytes())


def clock_parts_ms(row, timing):
    session = row["gateway_clock"]["session"]
    spans = reply_intervals(row, timing, session)
    assert spans == timing["intervals"]
    return {k.removesuffix("_ns"): round(v / 1e6, 3) for k, v in spans.items()}


def unscored_opening(files, directory, rows):
    """Recover the pictured zero when the participant never leaves its opening tile."""
    seen = {r["image_sha256"] for r in rows}
    originals = {
        sha256(data).hexdigest(): data
        for name, data in files.items()
        if name.startswith(directory) and name.endswith(".jpg")
    }
    assert seen <= originals.keys()
    decoded = {}
    for digest in seen:
        try:
            with Image.open(BytesIO(originals[digest])) as image:
                decoded[digest] = counters(image.convert("RGB"))
        except ValueError:
            continue  # The title and its transition have no readable board counters.
    visible = [
        (r, decoded[r["image_sha256"]]) for r in rows if r["image_sha256"] in decoded
    ]
    assert visible and all(
        h == dict(battery=50, nutrients=1, floor=1, score=0) for _, h in visible
    )
    first, hud = visible[0]
    last, final = visible[-1]
    assert last["frame"] == rows[-1]["frame"]
    peak = dict(seconds=first["seconds"], frame=first["frame"], **hud)
    return dict(frame=last["frame"], **final), dict(
        points=0,
        last_points=0,
        pictured_peak=peak,
        distinct_images=len(seen),
        readable_hud_frames=len(visible),
    )


def measured(folder, tag, identity, *, maze=False, day=JULY, selected_control=False):
    archive = folder / (tag + ".tar.xz")
    report, turns = circuit(
        archive,
        identity,
        {"blarglike"} if maze else PUBLIC_GAMES,
        600 if maze else 30,
        practice_date=day,
        unscored_maze=unscored_opening
        if identity == load(HERE / "identity.json")["candidate"]
        else None,
    )
    files = contents(archive)
    job = load(folder / (tag + ".job.json"))
    assert (job["slot"], job["date"], job["notebook"]) == (
        tag,
        day,
        identity,
    )
    host = folder.parent.name if selected_control else folder.name
    assert job["host"] == ("holdout" if day != JULY else host)
    assert job["role"] == (
        "parent" if selected_control or tag.endswith("-selected") else "candidate"
    )
    assert 0 < job["start_ns"] < job["end_ns"]
    official = json.loads(files["gga_run_details.json"])["per_game_results"]
    calls = iter(
        json.loads(line)
        for line in files.get("notebook/agent-timings.jsonl", b"").splitlines()
    )
    for episode in official:
        game = episode["game_id"]
        record = report["games"][game]
        cadence = episode["cadence_stats"]
        rows = turns[game]
        assert cadence["replies"] == episode["steps"] == len(rows)
        errors = [r for r in rows.values() if r.get("agent_error")]
        assert len(errors) == record["errors"]
        if errors:
            record["first_callback_error"] = dict(
                frame=errors[0]["frame"],
                message=errors[0]["agent_error"].split(" (")[0],
                returned_tool=errors[0]["tool"],
            )
        bad = sum(
            ack.get("ok") is not True
            or bool(ack.get("error"))
            or ack.get("tool") != prior["tool"]
            or ack.get("frame") != current["frame"]
            for prior, current in pairwise(rows.values())
            for ack in (current["previous"],)
        )
        record["bad_acknowledgements"] = bad
        record["clean_controls"] = not any(
            (
                record["errors"],
                record["refused"],
                record["dropped"],
                bad,
                episode["action_errors"],
                episode["dropped"],
                cadence["refused"],
                cadence["replaced"],
                cadence["dropped"],
            )
        )
        record["missing_frames"] = sorted(
            set(range(4, (600 if maze else 30) * 20, 4)) - rows.keys()
        )
        record["input_timeouts"] = episode["render_stats"]["input_timeouts"]
        record["late_pictures"] = episode["picture_stats"]["late"]
        if not maze:
            record["first_frame"] = min(rows)
            record["last_frame"] = max(rows)
            record["interior_gaps"] = {
                str(a): dict(next_frame=b, round_trip_ms=rows[a]["relay_ms"])
                for a, b in pairwise(rows)
                if b - a > 4
            }
        timing = "games/" + game + "/decision-timings.jsonl"
        if tag == "profiled":
            log = [json.loads(line) for line in files[timing].splitlines()]
            assert {r["frame"] for r in log} == rows.keys() and len(log) == len(rows)
            assert all(
                bool(r["ok"]) == (not rows[r["frame"]].get("agent_error")) for r in log
            )
            for sample in log:
                call = next(calls)
                assert all(sample[k] == v for k, v in call.items())
                assert (
                    rows[sample["frame"]]["gateway_clock"]["session"]
                    == call["agent_clock"]["session"]
                )
                gap = record["interior_gaps"].get(str(sample["frame"]))
                if gap is not None:
                    gap["participant_wall_ms"] = round(sample["agent_wall_ns"] / 1e6, 3)
                    gap["participant_cpu_ms"] = round(
                        sample["agent_thread_cpu_ns"] / 1e6, 3
                    )
                    gap["intervals_ms"] = clock_parts_ms(rows[sample["frame"]], sample)
        elif not maze:
            assert timing not in files
    assert next(calls, None) is None
    assert (job["exit"] == 0) == all(
        g["clean_controls"] for g in report["games"].values()
    )
    return report, turns, files


def maze_run(role, identity, source, day=JULY, folder=HERE):
    record, turns, files = measured(
        folder / "mac", day + "-" + role, identity, maze=True, day=day
    )
    rows = turns["blarglike"]
    raw = json.loads(files["practice.json"])
    assert raw["source_sha256"] == record["served"]["agent"] == source
    peak = raw["displayed_peak"]
    if peak is None:
        assert (raw["practice_score"] or {}).get("value") is None and raw[
            "agent_errors"
        ] > 0
        peak = record["games"]["blarglike"]["outcome"]["pictured_peak"]
    else:
        with Image.open(BytesIO(files["best.jpg"])) as image:
            hud = counters(image.convert("RGB"))
        assert all(peak[k] == v for k, v in hud.items())
        assert peak == json.loads(files["best.json"])
        assert max(q["peak"]["score"] for q in raw["maze_attempts"]) == hud["score"]
        assert peak["score"] == raw["practice_score"]["value"]
    junctions = {}
    for name, picture in files.items():
        if not name.startswith("junction-"):
            continue
        frame = int(name[9:-4])
        row = rows[frame]
        assert sha256(picture).hexdigest() == row["image_sha256"]
        cells, hud_at_frame = read_picture(BytesIO(picture))
        if raw["displayed_peak"] is None:
            assert (
                hud_at_frame == {k: peak[k] for k in hud_at_frame}
                and row.get("hud") is None
            )
        else:
            assert cells == row["maze_tiles"] and hud_at_frame == row["hud"]
        position = cells.index("@")
        junctions[frame] = dict(
            key=row.get("key"),
            position=[position % 30, position // 30],
            hud=hud_at_frame,
            image_sha256=row["image_sha256"],
        )
    summary = dict(
        peak=peak,
        attempts=[
            q["peak"]["score"] for q in raw["maze_attempts"] or [] if q.get("peak")
        ],
        first_depletion=(raw["maze_attempts"] or [{}])[0].get("depletion"),
        **record["games"]["blarglike"],
    )
    return summary, rows, junctions


def choice(rows, pictures, frame):
    before = pictures[frame]
    acknowledged = rows[frame + 4]["previous"]
    assert acknowledged["tool"] == rows[frame]["tool"] and acknowledged["ok"]
    effect = next(
        event
        for r in rows.values()
        for event in r.get("arrow_feedback", ())
        if event["issued_frame"] == frame and event["status"] == "observed"
    )
    assert effect["key"] == before["key"] and effect["before"] == before["hud"]
    after = pictures[effect["decision_frame"]]
    assert after["hud"] == effect["after"]
    current = before["hud"]
    refills = []
    endpoint = None
    for row in rows.values():
        hud = row.get("hud")
        if row["frame"] <= frame or not hud:
            continue
        if hud["floor"] != before["hud"]["floor"] or hud["battery"] == 0:
            endpoint = dict(frame=row["frame"], **hud)
            break
        if hud["battery"] > current["battery"]:
            refills.append(
                dict(frame=row["frame"], previous_charge=current["battery"], **hud)
            )
        current = hud
    assert endpoint is not None
    return dict(
        before=before,
        acknowledged_at=frame + 4,
        first_changed_frame=effect["first_new_frame"],
        next_observed_position=after["position"],
        after=after["hud"],
        subsequent_charge_gains=refills,
        room_outcome=endpoint,
    )


def opening_regression(left, right, study):
    fixed = HERE / "route-only"
    selected = load(fixed / "opening-selected.json")
    trial = load(
        fixed / ("opening-failed.json" if study == HERE else "opening-corrected.json")
    )
    which = load(study / "identity.json")
    assert not selected["packaged_imports"]["missing"]
    if study == HERE:
        assert trial["packaged_imports"]["missing"] == ["jpeg_rows.MazeBoardFilter"]
    else:
        assert trial["packaged_imports"] == selected["packaged_imports"]
    assert (
        selected["notebook"] == which["parent"]
        and trial["notebook"] == which["candidate"]
    )
    with tarfile.open(fixed / "opening.tar.xz") as tape:
        turns = json.load(tape.extractfile("turns.json"))
        for r in turns:
            raw = tape.extractfile(r["image_sha256"] + ".jpg").read()
            actual = left[r["frame"]]
            assert (
                sha256(raw).hexdigest() == actual["image_sha256"] == r["image_sha256"]
            )
            assert all(
                actual[k] == r[k] for k in ("tool", "params", "previous", "seconds")
            )
    assert (
        selected["matches"] == selected["turns"] == trial["turns"] == len(turns)
        and not selected["errors"]
    )
    assert selected["first_arrow"] == turns[-1]["frame"]
    assert trial["first_arrow"] == next(
        (
            step["frame"]
            for step in turns
            if right[step["frame"]]["tool"] == "press_key"
            and right[step["frame"]]["params"].get("key", "").startswith("Arrow")
        ),
        None,
    )
    normal_failures = {}
    normal_matches = 0
    for r in turns:
        row = right[r["frame"]]
        assert r["image_sha256"] == row["image_sha256"]
        if row.get("agent_error"):
            normal_failures[r["frame"]] = row["agent_error"].split(" (")[0]
        else:
            normal_matches += (row["tool"], row["params"]) == (r["tool"], r["params"])
    assert normal_failures == {e["frame"]: e["message"] for e in trial["errors"]}
    assert normal_matches == trial["matches"]
    return dict(
        turns=len(turns),
        selected_matches=selected["matches"],
        candidate_matches=normal_matches,
        candidate_packaged_imports=trial["packaged_imports"],
        callback_errors=len(normal_failures),
        selected_first_arrow=selected["first_arrow"],
        candidate_first_arrow=trial["first_arrow"],
    )


def maze_pair(ids, study):
    parent, left, a = maze_run("selected", ids["parent"], ids["parent_agent"])
    trial, right, b = maze_run(
        "trial", ids["candidate"], ids["candidate_agent"], folder=study
    )
    assert parent["seed"] == trial["seed"]
    comparison = compare({"maze": left}, {"maze": right})["maze"]
    frame = comparison["first_move_difference"]
    fork = None
    if (
        frame in a
        and frame in b
        and a[frame]["image_sha256"] == b[frame]["image_sha256"]
    ):
        fork = dict(
            frame=frame,
            seconds=frame / 20,
            selected=choice(left, a, frame),
            candidate=choice(right, b, frame),
            stationary_exit_charge_by_key=first_moves(
                left[frame]["maze_tiles"], a[frame]["hud"]["battery"]
            ),
        )
    donor = json.loads(
        gzip.decompress((HERE.parent / JULY / "run.json.gz").read_bytes())
    )
    assert donor["served"] == ids["donor"]
    older = {r["frame"]: r for r in donor["turns"]}
    historical = compare({"maze": older}, {"maze": right})["maze"]
    gaps = []
    for frame, following in pairwise(right):
        if following == frame + 4:
            continue
        row = right[frame]
        previous_run = older.get(frame)
        matched = previous_run and all(
            previous_run[k] == row[k] for k in ("image_sha256", "tool", "params")
        )
        gaps.append(
            dict(
                after_frame=frame,
                seconds=row["seconds"],
                missing=list(range(frame + 4, following, 4)),
                next_frame=following,
                picture=row["image_sha256"],
                tool=row["tool"],
                params=row["params"],
                return_ms=row["relay_ms"],
                acknowledgement=right[following]["previous"],
                donor_return_ms_on_same_picture_and_action=(
                    previous_run["relay_ms"] if matched else None
                ),
            )
        )
    passed = (
        trial["peak"]["score"] > parent["peak"]["score"]
        and trial["peak"]["score"] >= 4266
        and trial["peak"]["floor"] >= 54
        and trial["turns"] == 2999
        and trial["clean_controls"]
    )
    return dict(
        selected=parent,
        candidate=trial,
        points_gained=trial["peak"]["score"] - parent["peak"]["score"],
        paired_turns=comparison,
        first_different_choice=fork,
        earlier_trial_vs_candidate=historical,
        candidate_interior_gaps=gaps,
        opening_callback=opening_regression(left, right, study),
        passed=passed,
    )


def ordinary_mode(folder, tag, ids, baseline, *, selected_control=False):
    role = "parent" if selected_control else "candidate"
    record, rows, _ = measured(
        folder, tag, ids[role], selected_control=selected_control
    )
    assert record["served"]["agent"] == ids[role + "_agent"]
    assert all(
        record["served"][k] == baseline["served"][k]
        for k in ("paddle", "growing_trail", "falling_blocks")
    )
    for game, entry in record["games"].items():
        old = baseline["games"][game]
        assert old["seed"] == entry["seed"]
        entry["selected_outcome"] = old["outcome"]
        entry["outcome_held"] = not weak(game, entry["outcome"], old["outcome"])
        entry["passed"] = (
            entry["outcome_held"] and entry["turns"] == 149 and entry["clean_controls"]
        )
    return dict(
        turns=record["turns"],
        games=record["games"],
        passed=all(g["passed"] for g in record["games"].values()),
    ), rows


def diagnostic_mode(modes):
    for tag in ("profiled", "ordinary"):
        if any(
            g["turns"] < 149 or not g["outcome_held"]
            for g in modes[tag]["games"].values()
        ):
            return tag
    return None


def matched_linux_replies(profiled, trial_rows, ids):
    control_folder = HERE / "linux/selected-control"
    control, baseline, files = measured(
        control_folder, "profiled", ids["parent"], selected_control=True
    )
    answers = []
    for game, candidate in profiled["games"].items():
        assert candidate["seed"] == control["games"][game]["seed"]
        journal = files["games/" + game + "/decision-timings.jsonl"]
        samples = {r["frame"]: r for r in map(json.loads, journal.splitlines())}
        for key, gap in candidate["interior_gaps"].items():
            frame = int(key)
            reference = baseline[game].get(frame)
            actual = trial_rows[game][frame]
            same = reference is not None and all(
                reference[k] == actual[k] for k in ("image_sha256", "tool", "params")
            )
            answers.append(
                dict(
                    game=game,
                    frame=frame,
                    picture=actual["image_sha256"],
                    action=[actual["tool"], actual["params"]],
                    same_picture_and_action=same,
                    corrected=gap,
                    selected=dict(
                        round_trip_ms=reference["relay_ms"],
                        participant_cpu_ms=round(
                            samples[frame]["agent_thread_cpu_ns"] / 1e6, 3
                        ),
                        intervals_ms=clock_parts_ms(reference, samples[frame]),
                        received_next_scheduled_turn=frame + 4 in baseline[game],
                    )
                    if same
                    else None,
                )
            )
    return answers


def check(study=HERE):
    ids = load(study / "identity.json")
    assert ids == load(study / "linux/build.json")
    basis = load(ROTATION / "linux-build.json")["gates"]
    gates = load(HERE / "phase-hashes.json")
    assert len(gates) == len(basis) == 6
    for phase, digest in gates.items():
        assert basis["tests/verify_phase_" + phase + ".sh"] == dict(
            exit_code=0, manifest=digest
        )
    result = dict(maze=maze_pair(ids, study), hosts={})
    cases = load(study / "mac/board-cases.json")
    assert cases == load(HERE.parent / "cases.json") and not any(
        cases["withheld"].values()
    )
    result["policy_cases"] = dict(
        pictured_boards=len(cases["boards"]),
        unsupported_moves_withheld=len(cases["withheld"]),
    )
    passed = result["maze"]["passed"]
    for host in ("mac", "linux"):
        folder = study / host
        tests = re.search(
            r"^Ran (\d+) tests in [\d.]+s\s+(OK(?: \([^\n]+\))?|FAILED \([^\n]+\))$",
            (folder / "suite.txt").read_text(),
            re.M,
        )
        assert tests
        baseline, _ = circuit(ROTATION / (host + "-trial.tar.xz"), ids["parent"])
        modes = {}
        schedule = (
            ["2026-07-23-selected", "2026-07-23-trial", "ordinary", "profiled"]
            if host == "mac"
            else ["profiled", "ordinary"]
        )
        jobs = [
            load(
                (HERE / "mac" if name.endswith("-selected") else folder)
                / (name + ".job.json")
            )
            for name in schedule
        ]
        assert all(a["end_ns"] <= b["start_ns"] for a, b in zip(jobs, jobs[1:]))
        active = load(folder / "active.json")
        assert active["observed_ns"] >= jobs[-1]["end_ns"]
        assert active["notebook"] == ids["parent"]
        assert active["target"] == "by-sha256/" + ids["parent"] + ".ipynb"
        rows = {}
        for tag in ("ordinary", "profiled"):
            modes[tag], rows[tag] = ordinary_mode(folder, tag, ids, baseline)
            passed = passed and modes[tag]["passed"]
        if host == "linux" and study == HERE and (tag := diagnostic_mode(modes)):
            control_folder = folder / "selected-control"
            job = load(control_folder / (tag + ".job.json"))
            assert job["start_ns"] >= jobs[-1]["end_ns"]
            control, original = ordinary_mode(
                control_folder, tag, ids, baseline, selected_control=True
            )
            result["linux_selected_control"] = dict(
                mode=tag,
                selected=control,
                selected_vs_candidate=compare(original, rows[tag]),
            )
        if host == "linux" and study != HERE:
            result["linux_profiled_gaps_against_earlier_control"] = (
                matched_linux_replies(modes["profiled"], rows["profiled"], ids)
            )
        test_count = int(tests[1])
        suite_passed = tests[2] == "OK" and test_count >= 350
        passed = passed and suite_passed
        result["hosts"][host] = dict(
            tests=test_count,
            suite_result=tests[2],
            selected_after_circuits=active["notebook"],
            **modes,
        )
    result["eligible_for_holdout"] = passed
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1:] != ["--corrected"]:
        raise SystemExit("Usage: check.py [--corrected]")
    print(json.dumps(check(HERE / "route-only" if sys.argv[1:] else HERE), indent=2))
