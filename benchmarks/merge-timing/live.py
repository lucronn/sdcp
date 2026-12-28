"""Summarize four serial run_board.py recordings on issue 359's fourth board."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from math import ceil, isfinite
from pathlib import Path
import re
from runpy import run_path
from statistics import median


PARENT = "5a7b7d25245458d3464682c41190ba6da5b51c5a8bbcf6e7717da5e60b37ce28"
FOURTH = "892a8cd10dacedc82b2f8fb3eafccc99c8a82e2904f66775a8b9fb115c12981a"
EARLY = "8516527870e6392ee40827c845117d08ea069175d9d484c796685d90c8f0a102"
ORDER = ("a1", "b1", "b2", "a2")
MATCH = ("seed", "seed_salt", "date", "seconds", "kit_sha256", "controls", "browser", "first_picture")
GRID = range(4, 600, 4)


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {path.name}")
    return data


def timing(samples):
    ordered = sorted(samples)
    if not ordered or not all(isfinite(ms) and ms >= 0 for ms in ordered):
        raise ValueError("Missing or invalid relay time")
    ranks = {f"p{p}": ordered[ceil(len(ordered) * p / 100) - 1] for p in (50, 95, 99)}
    return dict(**ranks, max=ordered[-1], total=round(sum(ordered), 3), decisions=len(ordered),
                over_50_ms=sum(ms > 50 for ms in ordered), over_100_ms=sum(ms > 100 for ms in ordered))


def check_inputs(rows, measured, summary, attempts, confirmed):
    frames = [r["frame"] for r in rows]
    missing = sorted(set(GRID) - set(frames))
    if (frames != sorted(set(frames).intersection(GRID))
            or missing != measured["missing_frames"] or missing != summary["missing_decisions"]
            or len(rows) != measured["steps"] or len(rows) - 1 != measured["receipts"]
            or rows[0]["image_sha256"] != measured["first_picture"]):
        raise ValueError("Decision grid or opening picture disagrees with the report")

    actions = Counter(r["tool"] for r in rows)
    keys = [(r["frame"], r["params"]["key"]) for r in rows if r["tool"] == "press_key"]
    if (actions != measured["actions"] or set(actions) - {"skip", "press_key"}
            or keys != [(a["frame"], a["key"]) for a in attempts]
            or len(keys) != summary["attempts"]):
        raise ValueError("Key records or action counts disagree with the report")
    bad = [right["frame"] for left, right in pairwise(rows)
           if not confirmed(right["previous"], left["tool"], right["frame"])]
    if len(bad) != measured["failures"]["unconfirmed"] or not set(bad) <= set(summary["bad_receipt_frames"]):
        raise ValueError("Receipt failures disagree with the report")


def check_score(attempts, summary, early, slide):
    counts = Counter(a["outcome"] for a in attempts)
    unknown = {str(a["frame"]): a["reason"] for a in attempts if a["outcome"] == "unknown"}
    points = 0
    for attempt in attempts:
        if attempt["outcome"] == "verified":
            early["successors"](slide, attempt)
            points += attempt["gain"]
    if (counts != Counter(verified=summary["verified"], unknown=summary["unknown"], no_op=summary["no_ops"])
            or points != summary["merge_points"] or unknown != summary["unresolved"]):
        raise ValueError("Confirmed score or unresolved moves disagree with the press records")


def measure(folder, notebook, settings, early, referee):
    path = folder / "result.json"
    raw = path.read_bytes()
    result = json.loads(raw)
    measured, summary, attempts = result["original_measure"], result["summary"], result["attempts"]
    if measured["notebook"] != notebook or any(measured[k] != settings[k] for k in MATCH):
        raise ValueError("Notebook or fourth-board settings differ")

    inputs = json.loads(verified(folder / "numbers/inputs.json", measured["inputs_sha256"]))
    kit = sha256(json.dumps(inputs["kit"], sort_keys=True).encode()).hexdigest()
    if (inputs["notebook"] != notebook or kit != settings["kit_sha256"]
            or any(inputs[k] != settings[k] for k in ("date", "seed_salt", "controls", "seconds"))):
        raise ValueError("Recorded inputs differ from the fourth-board settings")

    game = folder / "numbers/game"
    evidence = measured["evidence"]
    turns = verified(game / "turns.jsonl", evidence["turns.jsonl"])
    rows = list(map(json.loads, turns.splitlines()))
    practice = json.loads(verified(game / "practice.json", evidence["practice.json"]))
    details = verified(game / "gga_run_details.json", evidence["gga_run_details.json"])
    detail, = json.loads(details)["per_game_results"]
    cadence = detail["cadence_stats"]
    render = detail["render_stats"]
    failures = measured["failures"]
    if not (practice["notebook_sha256"] == notebook and practice["seed"] == detail["seed"] == settings["seed"]
            and practice["game"] == detail["game_id"] == inputs["game"]
            and practice["practice_date"] == inputs["date"] and practice["practice_seed_salt"] == inputs["seed_salt"]
            and practice["steps"] == detail["steps"] == len(rows) and detail["status"] == "ok"
            and render["browser"] == settings["browser"] and render["game_s"] == practice["game_s"] == 30
            and all(practice[k] == failures[k] for k in ("refused", "dropped", "agent_errors"))
            and render["input_timeouts"] == failures["timeouts"]):
        raise ValueError("Practice and gateway records disagree with the report")
    check_inputs(rows, measured, summary, attempts, referee["confirmed"])
    check_score(attempts, summary, early, referee["slide"])

    samples = [r["relay_ms"] for r in rows]
    relay = timing(samples)
    if any(relay[k] != measured["relay_ms"][k] for k in ("p50", "p95", "p99")):
        raise ValueError("Relay percentiles disagree with the report")
    gaps = []
    for prior, row in pairwise(rows):
        if row["frame"] == prior["frame"] + 4:
            continue
        clock = row.get("preceding_gap_clock", {})
        gaps.append(dict(issued_frame=prior["frame"], next_frame=row["frame"], relay_ms=prior["relay_ms"],
                         missed=(row["frame"] - prior["frame"]) // 4 - 1,
                         agent_thread_cpu_ns=clock.get("participant", {}).get("agent_thread_cpu_ns"),
                         accounting=clock.get("accounting"), **clock.get("intervals", {})))

    complete = (len(rows) == cadence["replies"] == len(GRID) and summary["camera_frames"] == 596
                and not summary["bad_receipt_frames"] and not any(failures.values())
                and not detail["action_errors"] and not measured["outcome"]["agent_errors"]
                and not any(cadence[k] for k in ("behind", "refused", "dropped", "replaced", "relaunches", "reloads")))
    # Only an uncredited final press may lack a settled picture or receipt.
    tail = summary["unresolved"]
    tail_ok = not tail or (len(tail) == 1 and tail.get(str(attempts[-1]["frame"])) in early["TAIL"])
    audit = None
    if complete and attempts and not summary["no_ops"] and tail_ok:
        audit = early["audit"](path, referee["slide"])
    eligible = audit is not None and not audit["blocked_spawns"] and not audit["early_without_verified_prior"]
    decisions = [(row["frame"], row["image_sha256"], row["tool"], row["params"]) for row in rows]
    sequence = json.dumps(decisions, sort_keys=True, separators=(",", ":")).encode()
    report = dict(notebook=notebook, result_sha256=sha256(raw).hexdigest(), turns_sha256=evidence["turns.jsonl"],
                  pictures_and_controls_sha256=sha256(sequence).hexdigest(),
                  summary=summary, actions=measured["actions"], receipts=measured["receipts"], failures=failures,
                  action_errors=detail["action_errors"], cadence=cadence, full_coverage=complete,
                  missed_decisions=len(summary["missing_decisions"]), gap_clocks_ns=gaps,
                  episode_wall_s=render["episode_wall_s"], relay_ms=relay, audit=audit, eligible=eligible)
    return report, samples


def compare(benchmarks, runs, challenger):
    if challenger == PARENT or not re.fullmatch("[0-9a-f]{64}", challenger):
        raise ValueError("Expected a distinct challenger notebook SHA-256")
    motion = benchmarks / "merge-motion"
    original = json.loads(verified(motion / "fourth.json", FOURTH))["original_measure"]
    settings = {key: original[key] for key in MATCH}
    if settings["seed"] != 3103923284 or original["notebook"] != PARENT:
        raise ValueError("Unexpected fourth-board reference")
    verified(motion / "check_early.py", EARLY)
    early = run_path(str(motion / "check_early.py"))
    checker = benchmarks / "animated-number-merge/check.py"
    verified(checker, early["REFEREE"])
    referee = run_path(str(checker))

    reports, errors = {}, {}
    samples = {"a": [], "b": []}
    recordings = set()
    for label in ORDER:
        notebook = PARENT if label[0] == "a" else challenger
        try:
            report, times = measure(runs / label, notebook, settings, early, referee)
            if report["turns_sha256"] in recordings:
                raise ValueError("Reused a previous recording")
            recordings.add(report["turns_sha256"])
            reports[label] = report
            samples[label[0]].extend(times)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            errors[label] = exc.strerror if isinstance(exc, OSError) else str(exc)
    pooled = {}
    for role, values in samples.items():
        if values:
            games = [r for name, r in reports.items() if name[0] == role]
            totals = [r["relay_ms"]["total"] for r in games]
            pooled[role] = dict(**timing(values), median_game_total=round(median(totals), 4),
                                missed_decisions=sum(r["missed_decisions"] for r in games),
                                skip_replies=sum(r["actions"].get("skip", 0) for r in games))
    # A measured control interruption remains in the comparison.
    eligible = not errors and reports["b1"]["eligible"] and reports["b2"]["eligible"]
    return dict(order=list(ORDER), settings=settings, control=PARENT, challenger=challenger,
                runs=reports, errors=errors, pooled_relay_ms=pooled, eligible=eligible)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path, metavar="BENCHMARKS")
    parser.add_argument("runs", type=Path, metavar="RUN_DIRECTORY")
    parser.add_argument("challenger", metavar="CHALLENGER_SHA")
    args = parser.parse_args()
    result = compare(args.benchmarks, args.runs, args.challenger)
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["errors"]:
        raise SystemExit(1)
