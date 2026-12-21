"""Recover the score, first divergent move and retry sequence from the recorded games."""

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PRIOR = run_path(str(HERE.parent / "room-tradeoff/compare.py"))
BASE = PRIOR["BASE"]
OPTICAL = run_path(str(HERE / "optical.py"))
TRANSCRIPT = run_path(str(OPTICAL["PREVIOUS"]["OPTICAL"] / "measure.py"))["transcript"]
IDS = json.loads((HERE / "identity.json").read_bytes())


def check_notebook():
    parent = OPTICAL["PARENT"].read_bytes()
    trial = (HERE / "candidate.ipynb").read_bytes()
    assert (
        sha256(parent).hexdigest() == IDS["parent"]
        and sha256(trial).hexdigest() == IDS["candidate"]
    )
    original = json.loads(parent)
    changed = json.loads(trial)
    # Replacing precisely one cell must reproduce every byte of the published notebook.
    (cell,) = [c for c in original["cells"] if c["id"] == "agent"]
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert (
        magic == "%%writefile agent.py"
        and sha256(source.encode()).hexdigest() == IDS["parent_agent"]
    )
    with TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / "agent.py"
        path.write_text(source)
        subprocess.run(
            ["patch", "-s", "-p0", "-i", str(HERE / "candidate.patch")],
            cwd=root,
            check=True,
        )
        assert sha256(path.read_bytes()).hexdigest() == IDS["candidate_agent"]
        cell["source"] = (magic + "\n" + path.read_text()).splitlines(keepends=True)
        assert (json.dumps(original, indent=1) + "\n").encode() == trial
        for c in changed["cells"]:
            command, _, body = "".join(c["source"]).partition("\n")
            if command.startswith("%%writefile "):
                name = command.split()[1]
                assert Path(name).name == name and name.endswith(".py")
                (root / name).write_text(body)
        shutil.copyfile(
            HERE / "test_maze_retry_pair.py", root / "test_maze_retry_pair.py"
        )
        subprocess.run(
            [sys.executable, "-m", "unittest", "test_maze_retry_pair"],
            cwd=root,
            check=True,
        )


def check_optical(report, rows, role, recorded):
    assert report["notebook"] == IDS[role] and report["recorded_notebook"] == recorded
    matched = report["matching_turns"]
    assert report["controls_sha256"] == TRANSCRIPT(rows, matched)
    if report["status"] == "matched":
        assert len(rows) == matched == 2999
    else:
        assert (
            report["status"] == "different_action"
            and report["frame"] == (matched + 1) * 4
        )
        row = rows[report["frame"]]
        assert [row["tool"], row["params"]] == report["recorded"] != report["replayed"]


def load_game(day, role):
    if day == "april" and role == "parent":
        return PRIOR["load_game"]("april", "parent")
    date = PRIOR["DATES"][day]
    return BASE["checked_run"](
        HERE, date + "-" + role, role, IDS[role], IDS[role + "_agent"], date
    )


def first_at_least(game, threshold):
    for row in game[1].values():
        hud = row.get("hud") or {}
        score, floor, food = (hud.get(k) for k in ("score", "floor", "nutrients"))
        if (
            all(type(n) is int for n in (score, floor, food))
            and score == floor * food
            and score >= threshold
        ):
            attempt = next(
                a for a in reversed(game[3]) if a["opening"]["frame"] <= row["frame"]
            )
            start = attempt["opening"]["frame"] / 20
            return dict(
                frame=row["frame"],
                seconds=row["seconds"],
                score=score,
                attempt=attempt["ordinal"],
                start_s=start,
                into_attempt_s=round(row["seconds"] - start, 1),
            )
    return None


def attempts(game, trace):
    runs = game[3]
    choices = trace["retry_choices"]
    assert len(choices) == len(runs) - 1
    result = []
    initial = dict(setting=[5, 10], charged=True)
    for i, a in enumerate(runs):
        policy = (
            initial
            if i == 0
            else dict(
                setting=choices[i - 1]["next_setting"],
                charged=choices[i - 1]["next_charged"],
            )
        )
        if i < len(choices):
            assert choices[i]["completed"] == dict(**policy, peak=a["peak"]["score"])
        end = (a["depletion"] or {}).get("frame", max(game[1]))
        result.append(
            dict(
                ordinal=a["ordinal"],
                origin=a["origin"],
                **policy,
                start_s=a["opening"]["frame"] / 20,
                end_s=end / 20,
                peak_s=a["peak"]["frame"] / 20,
                score=a["peak"]["score"],
                peak_floor=a["peak"]["floor"],
                status=a["status"],
            )
        )
    return result


def archived_layouts():
    other = json.loads((HERE / "other-layouts.json").read_bytes())
    dates = {
        "june": "2026-06-19",
        "december11": "2026-12-11",
        "december21": "2026-12-21",
    }
    assert set(other) == set(dates)
    results = {}
    for board, day in dates.items():
        archive = OPTICAL["RECORDINGS"][board][0]
        with tarfile.open(archive, "r:xz") as source:
            served = json.load(source.extractfile("served.json"))
        slot = archive.name.removesuffix(".tar.xz")
        game = BASE["checked_run"](
            archive.parent, slot, "candidate", served["notebook"], served["agent"], day
        )
        pair = other[board]
        for role in ("parent", "candidate"):
            report = pair[role]
            check_optical(report, game[1], role, served["notebook"])
            assert report["status"] == "matched"
            attempts(game, report)
        assert pair["candidate"]["retry_choices"] == pair["parent"]["retry_choices"]
        results[day] = dict(
            matching_turns=pair["candidate"]["matching_turns"],
            matched_retry_choices=len(pair["candidate"]["retry_choices"]),
            archived_peak=game[0]["peak"]["score"],
            opening_walls_sha256=game[0]["opening_walls_sha256"],
        )
    return results


def compare(day):
    parent, trial = (load_game(day, r) for r in ("parent", "candidate"))
    assert (
        parent[0]["seed"] == trial[0]["seed"]
        and parent[0]["opening_walls_sha256"] == trial[0]["opening_walls_sha256"]
    )
    forks = BASE["CHECK"]["PAIR"]["forks"](parent[1], trial[1])
    before, after = (PRIOR["summarize"](g) for g in (parent, trial))
    score_change = after["peak"]["score"] - before["peak"]["score"]
    old_peak = before["peak"]["score"]
    complete = all(
        g["game_seconds"] == 600 and g["full_and_clean"] for g in (before, after)
    )
    result = dict(
        date=PRIOR["DATES"][day],
        seed=parent[0]["seed"],
        parent=before,
        candidate=after,
        score_change=score_change,
        gate_passed=complete
        and (score_change > 0 if day == "april" else score_change >= 0),
        differences=forks,
        opening_walls_sha256=parent[0]["opening_walls_sha256"],
        first_to_installed_high={
            "threshold": old_peak,
            "parent": first_at_least(parent, old_peak),
            "candidate": first_at_least(trial, old_peak),
        },
    )
    if day == "june":
        return result
    assert before["peak"]["score"] == 352
    reports = json.loads((HERE / "optical-replays.json").read_bytes())
    check_optical(reports["parent-april"], parent[1], "parent", IDS["parent"])
    check_optical(reports["candidate-april"], parent[1], "candidate", IDS["parent"])
    check_optical(reports["candidate-trial"], trial[1], "candidate", IDS["candidate"])
    result["other_layouts"] = archived_layouts()
    first = forks["first_changed_reply_on_shared_picture"]
    prefix = reports["candidate-april"]
    assert (
        prefix["matching_turns"] == forks["identical_prefix"]
        and first["frame"] == prefix["frame"]
    )
    assert (
        prefix["recorded"][1]["key"] == first["parent_key"]
        and prefix["replayed"][1]["key"] == first["trial_key"]
    )
    picture = PRIOR["picture_evidence"](trial[1], trial[2], first["frame"])
    assert picture and picture["full_grid_matches_logged_cells"]
    result.update(
        first_picture=picture,
        parent_attempts=attempts(parent, reports["parent-april"]),
        candidate_attempts=attempts(trial, reports["candidate-trial"]),
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=("april", "june"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = compare(args.board)
    if args.check:
        check_notebook()
        assert result == json.loads((HERE / (args.board + ".json")).read_bytes())
        print(
            "Checked the notebook, recorded controls and pictured scores",
            result["parent"]["peak"]["score"],
            result["candidate"]["peak"]["score"],
        )
    else:
        print(json.dumps(result, indent=2))
