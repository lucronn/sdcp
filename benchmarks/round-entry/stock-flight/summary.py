"""Reconcile the four arm grades, their directed comparisons and patrol replays with the frozen study."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from score import FRAMES, GAME, accepted, digest, read, require
from study import register


def balances(arm):
    reliable = [leg["balance"] for leg in arm["legs"] if leg["reliable"]]
    best = max(reliable, default=None)
    complete = bool(reliable) and len(reliable) == len(arm["legs"])
    require(arm["best_single_cash"] == best, "Best balance differs from the corroborated leg evidence")
    require(arm["sum_across_restarts"] == (sum(reliable) if complete else None),
            "Restart total differs from the corroborated leg evidence")
    return complete


def trace(arm, replay, role):
    require(replay["passed"] and replay["recorded_arm"] == role
            and replay["ledger_sha256"] == arm["files"]["turns.jsonl"]
            and replay["verified_pictures"] == replay["recorded_steering_matches"] == len(FRAMES),
            "Patrol replay differs from this recorded arm")
    events = {e["frame"]:e for e in arm["reserve_drops"]}
    require(len(events) == arm["confirmed_single_reserve_drops"], "Reserve event count differs")
    switches = replay["switches"]
    require(len(switches) == replay["switch_count"], "Patrol switch count differs")
    for switch in switches:
        losses = switch["losses"]
        require(len(losses) == 2 and losses[0]["first_lower_frame"] < losses[1]["first_lower_frame"] < switch["frame"],
                "A patrol switch must follow two distinct earlier losses")
        for loss in losses:
            event = events[loss["first_lower_frame"]]
            require(event["picture_frames"] == [p["frame"] for p in loss["pictures"]]
                    and event["pictures"] == [p["sha256"] for p in loss["pictures"]]
                    and loss["reserves"] == [event["before"]]*2 + [event["after"]]*2,
                    "Patrol loss witnesses differ from the independently regraded reserve drop")
            require(loss["accepted"] and accepted({"frame":loss["source_frame"], "tool":"sequence"},
                    {"frame":loss["source_frame"]+4, "previous":loss["source_receipt"]}),
                    "Missing accepted source movement")
    return switches


def first_switch(comparison, traces):
    change = comparison["first_changed_control"]
    if change is None or not change["shared_camera_direction_change_with_following_receipts"]:
        return None
    require(change["same_jpeg"] and change["identical_pointer_program"] and change["identical_control_except_directions"]
            and change["matching_camera_prefix_through_decision"], "First divergence lacks a shared camera and pointer")
    for role, switches in traces.items():
        require(switches, "First divergence has no corresponding replay switch")
        switch = switches[0]
        action = change[role]
        require(change["frame"] == switch["frame"] and action["jpeg"] == switch["jpeg"]
                and action["following_receipt"] == switch["following_receipt"], "Live and replay first switches differ")
        keys = switch["old_keys" if role == "parent" else "new_keys"]
        require(action["tool"] == "sequence" and all(set(step["keys"]) == set(keys) for step in action["params"]["steps"]),
                "First live directional keys differ from the replay")
    require(traces["parent"][0]["sources"] == traces["trial"][0]["sources"], "Triggering loss sources differ")
    return dict(frame=change["frame"], seconds=change["seconds"], jpeg=change["trial"]["jpeg"],
                source_frames=traces["trial"][0]["sources"], exact_pointer_program_identical=True)


def summarize(plan, grades):
    freeze, registration = read(plan / "freeze.json"), read(plan / "registration.json")
    freeze_sha = digest((plan / "freeze.json").read_bytes())
    require(digest((HERE / "study.py").read_bytes()) == freeze["study"], "Study source differs from freeze")
    require(registration == register(freeze, registration["public_comment"], freeze_sha), "Course registration differs")
    require((freeze["game"], freeze["minutes"], freeze["fps"], freeze["frames_per_decision"],
             freeze["expected_requests"], freeze["expected_following_receipts"]) ==
            (GAME, 10, 20, 4, len(FRAMES), len(FRAMES)-1), "Unsupported evaluation duration or grid")
    result = dict(game=GAME, freeze=freeze_sha, registration=digest((plan / "registration.json").read_bytes()),
                  primary_criterion=freeze["primary"], courses={}, technical_failures=[], interruptions=[], grades={})

    def grade(name):
        path = grades / (name + ".json")
        result["grades"][name + ".json"] = digest(path.read_bytes())
        return read(path)

    diffs = []
    for course in ("stock", "fresh"):
        compared = grade(course)
        raw_salt = registration["fresh_salt"] if course == "fresh" else None
        day = registration["fresh_date"] if course == "fresh" else None
        context = (GAME, registration[course+"_seed"], raw_salt, day)
        complete = True
        traces, measured = {}, {}
        for role, revision in (("parent", "r35"), ("trial", "r36")):
            name = course + "-" + revision
            arm = grade(name)
            require(arm["identity"] == freeze["notebooks"][revision], "Frozen identity mismatch in " + name)
            for report in (arm, compared):
                require(tuple(report[k] for k in ("game", "seed", "seed_salt", "practice_date")) == context,
                        "Course or date mismatch in " + name)
            require(all(arm[k] == value for k, value in compared[role].items()), "Pair and arm grades differ in " + name)
            require(all(k in compared[role] for k in ("status", "identity", "files", "timing", "best_single_cash",
                        "sum_across_restarts", "confirmed_restarts", "confirmed_single_reserve_drops")),
                    "Pair is missing referenced arm evidence")
            keys = ("best_single_cash", "sum_across_restarts", "confirmed_restarts", "confirmed_single_reserve_drops")
            measured[role] = {k:arm[k] for k in keys}
            if arm["status"] != "verified":
                complete = False
                continue
            require(not arm["timing"]["failures"] and arm["timing"]["decisions"] == len(FRAMES)
                    and arm["timing"]["accepted_following_receipts"] == len(FRAMES)-1, "Incomplete receipt evidence")
            complete = balances(arm) and complete
            replay = grade("patrol-" + name)
            traces[role] = trace(arm, replay, "candidate" if role == "trial" else "parent")
            measured[role]["organizer_raw"] = arm["organizer_raw"]
            measured[role]["gateway_row"] = arm["gateway_row"]
        both_verified = len(traces) == 2
        require((compared["status"] == "verified") == both_verified, "Pair completion conflicts with its arms")
        delta = {k:measured["trial"][k] - measured["parent"][k] if both_verified and all(
                 measured[role][k] is not None for role in measured) else None for k in keys}
        require(delta == compared["trial_minus_parent"], "Directed pair subtraction differs")
        result["courses"][course] = dict(seed=context[1], status=compared["status"], all_cash_legs_confirmed=complete,
            **measured, trial_minus_parent=delta,
            reconciled_first_switch=first_switch(compared["comparison"], traces) if both_verified else None,
            first_changed_jpeg=(compared["comparison"] or {}).get("first_changed_jpeg"),
            candidate_diversions=len(traces["trial"]) if "trial" in traces else None)
        diffs.append(delta["best_single_cash"] if complete else None)
    result["primary_target_met"] = None if None in diffs else min(diffs) >= 0 and max(diffs) > 0
    for path in sorted((grades / "failed").glob("*.json")):
        report = grade("failed/" + path.stem)
        course, = [c for c in result["courses"] if result["courses"][c]["seed"] == report["seed"]]
        revision, = [r for r, identity in freeze["notebooks"].items() if identity == report["identity"]]
        require(report["status"] == "technical_failure" and report["timing"]["failures"],
                "Excluded recording lacks a documented technical failure")
        require(report["game"] == GAME and report["seed_salt"] == (None if course == "stock" else registration["fresh_salt"])
                and report["practice_date"] == (None if course == "stock" else registration["fresh_date"]),
                "Excluded recording belongs to a different course")
        keys = ("failures", "decisions", "accepted_following_receipts", "missing_frames", "invalid_receipt_frames",
                "max_receipt_wall_s", "organizer_lag_in_grid_points")
        result["technical_failures"].append(dict(grade="failed/" + path.name, arm=course+"-"+revision,
                                                **{k:report["timing"][k] for k in keys}))
    for path in sorted((grades / "interrupted").glob("*.json")):
        report = grade("interrupted/" + path.stem)
        revision, = [r for r, identity in freeze["notebooks"].items() if identity == report["identity"]]
        require(report["status"] == "interrupted" and report["missing_organizer_or_closing_files"],
                "Interrupted recording has no documented missing organizer evidence")
        keys = ("last_frame", "last_observation_s", "decisions", "accepted_following_receipts",
                "missing_frames_through_last", "expected_decisions_after_last", "missing_organizer_or_closing_files")
        result["interruptions"].append(dict(grade="interrupted/" + path.name, installed_revision=revision,
                                            **{k:report[k] for k in keys}))
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path, help="directory containing freeze.json and registration.json")
    cli.add_argument("grades", type=Path, help="directory containing the four single grades, four replays and two pairs")
    cli.add_argument("--verify", type=Path, help="require equality with an existing outcome.json")
    args = cli.parse_args()
    result = summarize(args.plan, args.grades)
    if args.verify:
        require(result == read(args.verify), "Published outcome differs from the verified grades")
    print(json.dumps(result, indent=2, allow_nan=False))
