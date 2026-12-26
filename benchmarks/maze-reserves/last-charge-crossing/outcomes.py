"""Compare the frozen notebooks on complete practice clocks and trace an actual changed retry."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
QUAL = (
    HERE.parents[1]
    / "maze-flower-approach/shared-arrow/pictured-landings/qualification"
)
sys.path.insert(0, str(QUAL))
from measure import compare_day
from native import TEN_MINUTES, read, save

sys.path.insert(0, str(TEN_MINUTES))
from audit import ledger


def memory(folder, package, kit, *, compare=False):
    with TemporaryDirectory() as temp:
        path = Path(temp) / "trace.json"
        args = [
            sys.executable,
            HERE / "memory.py",
            folder,
            package,
            kit,
            path,
            "--retries",
        ]
        if compare:
            args.append("--compare")
        subprocess.run(args, check=True)
        return read(path)


def attempt_moves(folder, pair):
    """Align two original input streams at each corresponding pictured attempt opening."""
    rows = {role: ledger(folder / role) for role in ("parent", "trial")}
    indices = {
        role: {r["frame"]: i for i, r in enumerate(items)}
        for role, items in rows.items()
    }

    def segment(role, attempt):
        begin = attempt["opening_frame"]
        if begin not in indices[role]:
            return []
        stop = next(
            (
                indices[role][a["opening_frame"]]
                for a in pair["players"][role]["attempt_peaks"]
                if a["opening_frame"] in indices[role] and a["opening_frame"] > begin
            ),
            len(rows[role]),
        )
        if attempt["depletion"]:
            stop = min(stop, indices[role][attempt["depletion"]["frame"]] + 1)
        return rows[role][indices[role][begin] : stop]

    results = []
    arms = [pair["players"][role]["attempt_peaks"] for role in ("parent", "trial")]
    for a, b in zip(*arms):
        assert a["attempt"] == b["attempt"]
        old, new = segment("parent", a), segment("trial", b)
        if not old or not new:
            continue
        agreed = 0
        changed = None
        for earlier, later in zip(old, new):
            if (earlier["tool"], earlier["params"]) != (later["tool"], later["params"]):
                changed = {
                    "same_jpeg": earlier["image_sha256"] == later["image_sha256"],
                    "parent_frame": earlier["frame"],
                    "trial_frame": later["frame"],
                    "selected": [earlier["tool"], earlier["params"]],
                    "trial": [later["tool"], later["params"]],
                }
                break
            agreed += 1
        results.append(
            {
                "attempt": a["attempt"],
                "same_opening_jpeg": old[0]["image_sha256"] == new[0]["image_sha256"],
                "parent_length": len(old),
                "trial_length": len(new),
                "equal_replies_from_opening": agreed,
                "first_different_reply": changed,
                "parent_peak": (a["peak"] or {}).get("score"),
                "trial_peak": (b["peak"] or {}).get("score"),
            }
        )
    parent = {r["frame"]: r for r in rows["parent"]}
    common = [(parent[r["frame"]], r) for r in rows["trial"] if r["frame"] in parent]
    frame_matches = {
        "shared_frames": len(common),
        "same_jpeg": sum(a["image_sha256"] == b["image_sha256"] for a, b in common),
        "same_reply": sum(
            (a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in common
        ),
    }
    return results, frame_matches


def day(case, records, packages, kit, study, pins):
    folder = records / case
    pair = compare_day(
        case, folder, days=study["days"], pins=pins, seconds=study["seconds"]
    )
    for role, side in pair["players"].items():
        original = read(folder / role / "audit.json")
        side["attempt_peaks"] = [
            {
                "attempt": a["ordinal"],
                "origin": a["origin"],
                "ending": a["status"],
                "opening_frame": a["opening"]["frame"] if a["opening"] else None,
                "peak": a["peak"],
                "depletion": a["depletion"],
                "restart": a["restart"],
            }
            for a in original["attempts"]
        ]
        if not side["complete"]:
            continue
        trace = memory(folder / role, packages[role], kit)
        assert trace["notebook"] == trace["camera"] == side["notebook"]
        side["empty_ascents"] = trace["empty_ascents"]
        side["returns_to_previously_empty_floor"] = trace[
            "returns_to_a_previous_empty_floor"
        ]
        side["recalled_reserves"] = trace["recalled_reserves_after_empty_ascent"]
    trial = pair["players"]["trial"]
    if trial["complete"]:
        counter = memory(folder / "trial", packages["parent"], kit, compare=True)
        branch = counter["first_difference"]
        if branch:
            attempt = next(
                (
                    a
                    for a in reversed(trial["attempt_peaks"])
                    if a["opening_frame"] is not None
                    and a["opening_frame"] <= branch["frame"]
                ),
                None,
            )
            branch["attempt"] = attempt["attempt"] if attempt else None
            branch["after_empty_ascent_on_previous_attempt"] = bool(
                attempt
                and attempt["origin"] == "verified_restart"
                and any(
                    e["arrival"]["frame"] < attempt["opening_frame"]
                    for e in trial["empty_ascents"]
                )
            )
        pair["released_on_trial_camera"] = {
            "matching_prefix": counter["actions_reproduced"],
            "first_difference": branch,
        }
    pair["aligned_attempts"], pair["matching_frames"] = attempt_moves(folder, pair)
    return pair


def results(records, packages, kit):
    study = read(HERE / "study.json")
    pins = {role: HERE / file for role, file in study["pins"].items()}
    pairs = {
        case: day(case, records, packages, kit, study, pins) for case in study["days"]
    }
    diag = pairs["diagnostic"]
    branch = diag.get("released_on_trial_camera", {}).get("first_difference")
    above = diag["players"]["parent"]["pictured_peak"]["score"]
    changed_retry_scores = []
    if branch and branch["after_empty_ascent_on_previous_attempt"]:
        attempts = {a["attempt"]: a for a in diag["players"]["trial"]["attempt_peaks"]}
        for comparison in diag["aligned_attempts"]:
            index = comparison["attempt"]
            attempt = attempts[index]
            if index < branch["attempt"] or attempt["origin"] != "verified_restart":
                continue
            changed = comparison["first_different_reply"]
            first = (
                branch["frame"]
                if index == branch["attempt"]
                else changed["trial_frame"]
                if changed and changed["same_jpeg"]
                else None
            )
            peak = attempt["peak"]
            if first is not None and peak and peak["frame"] >= first:
                changed_retry_scores.append(peak["score"])
    criteria = {
        "all_six_complete_matched_clocks": all(p["eligible"] for p in pairs.values()),
        "higher_diagnostic_peak_on_changed_retry": bool(
            changed_retry_scores
            and max(changed_retry_scores) > above
            and diag["trial_minus_selected"] > 0
        ),
        "neither_fresh_peak_lower": (
            all(
                pairs[case]["trial_minus_selected"] >= 0
                for case in ("fresh12", "fresh13")
            )
            if all(pairs[case]["eligible"] for case in ("fresh12", "fresh13"))
            else None
        ),
    }
    return {
        "practice_gain_qualified": all(criteria.values()),
        "criteria": criteria,
        "pairs": pairs,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("records", "parent", "trial", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = results(
        args.records, {"parent": args.parent, "trial": args.trial}, args.kit
    )
    save(args.output, result)
