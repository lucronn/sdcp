"""Compare two saved four-game practice captures with the released reference."""
import argparse
import base64
import collections
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile
import zlib


REFERENCE_ZIP = "a7c010dccf55d8bf7f31f47a7669212ebeb7373b3391d8ece55b3ffd1a3ca049"
NOTEBOOK = {
    "reference": "cc03f0b21e4fadc634ab90915b00f438f3b1dccf6608b4db0000ad4346ee69e2",
    "R34": "126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293",
    "R35": "647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f",
}
AGENT = {
    "reference": "c61d1ad78f52f2a8c38bfecfcf26a5974e6307936c8df8572585d0d0a72e092a",
    "R34": "3b4ca1a398aff658328782cdc69f0bbe2ed86c11660380c9377e24c2166add1d",
    "R35": "baa13393b9ecac8b69cfdde16098a33b4102faa25446c4c9717559bfa9ed99b2",
}
SEEDS = {"off_line": 3116767263, "blarglike": 2813565030,
         "cavebots": 1663227241, "asteroid_capitalist": 921567722}
FRAMES = list(range(4, 600, 4))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_fields(problems, location, actual, /, **expected):
    for field, value in expected.items():
        if field not in actual or actual[field] != value:
            problems.append({"at": location, "field": field, "expected": value,
                             "actual": actual.get(field), "present": field in actual})


def check_build(build, run, role):
    """Recover the module bytes from the pinned notebook without executing it."""
    book = (build / "sdcp-contest.ipynb").read_bytes()
    manifest = json.loads((build / "build.json").read_bytes())
    if digest(book) != NOTEBOOK[role] or manifest["notebook"] != NOTEBOOK[role]:
        raise ValueError(f"{role} notebook identity mismatch")
    if role == "R35" and manifest["previous"] != NOTEBOOK["R34"]:
        raise ValueError("R35 build does not identify R34 as its previous notebook")
    modules = {}
    for cell in json.loads(book)["cells"]:
        first, _, code = "".join(cell["source"]).partition("\n")
        if first.startswith("%%writefile "):
            name = first.removeprefix("%%writefile ")
            source = code.encode()
        elif first.startswith("# Packed Python module "):
            name = first.removeprefix("# Packed Python module ")
            encoded = re.search(r"b64decode\('([A-Za-z0-9+/=]+)', validate=True\)", code)[1]
            source = zlib.decompress(base64.b64decode(encoded, validate=True))
        else:
            continue
        if (build / "modules" / name).read_bytes() != source:
            raise ValueError(f"{role} built module differs from notebook: {name}")
        if (run / "notebook" / name).read_bytes() != source:
            raise ValueError(f"{role} capture installation differs from notebook: {name}")
        modules[name] = digest(source)
    if len(modules) != 34 or modules != manifest["files"] or modules["agent.py"] != AGENT[role]:
        raise ValueError(f"{role} notebook module manifest mismatch")
    return modules


def check_game(role, game, episode, gateway, lines, read_jpeg, local, problems):
    where = f"{role}/{game}"
    rows = [json.loads(line) for line in lines.splitlines()]
    by_frame = {r["frame"]: r for r in rows}
    actual_frames = [r["frame"] for r in rows]
    if actual_frames != FRAMES:
        problems.append({"at": where, "field": "ordered_decision_frames", "actual": actual_frames})
    check_fields(problems, where, episode, game=game, seed=SEEDS[game], minutes=0.5,
                 game_s=30.0, steps=len(rows), last_observation_s=29.8, wall_capped_s=None,
                 agent_errors=0, refused=0, dropped=0, notebook_sha256=NOTEBOOK[role],
                 source_sha256=AGENT[role])
    check_fields(problems, where + "/grid", episode["decision_grid"], first_frame=4,
                 last_frame=596, grid_frames=4, observed_points=len(rows), unobserved_points=0, gaps=0)
    check_fields(problems, where + "/missed", episode["missed_reply_clocks"], gaps=0,
                 missed_observations=0)
    check_fields(problems, where + "/gateway", gateway, game_id=game, seed=SEEDS[game],
                 elapsed_s=30.0, steps=len(rows), status="ok", action_errors=0, dropped=0)
    cadence = gateway["cadence_stats"]
    check_fields(problems, where + "/cadence", cadence, replies=len(rows),
                 refused=0, dropped=0, replaced=0, relaunches=0, reloads=0, behind=0,
                 skipped=sum(r["tool"] == "skip" for r in rows), lag={"1": len(rows)})
    check_fields(problems, where + "/renderer", gateway["render_stats"], game_s=30.0,
                 wall_capped_s=None, hangs=0, input_timeouts=0, observer_failures=None,
                 reader_lost=None, relaunch_reasons=[])
    check_fields(problems, where + "/pictures", gateway["picture_stats"], drawn=600, late=0)
    jpeg_total = sum(r["image_bytes"] for r in rows)
    check_fields(problems, where, episode["frame_hashes"], frames=len(rows), jpeg_bytes=jpeg_total)
    offsets = collections.Counter()
    for index, row in enumerate(rows):
        frame = row["frame"]
        pos = f"{where}/{frame}"
        check_fields(problems, pos, row, fps=20, grid_frames=4, seconds=frame / 20)
        if (not re.fullmatch(r"[\da-f]{64}", row["image_sha256"]) or row["image_bytes"] <= 0
                or not isinstance(row["tool"], str) or not isinstance(row["params"], dict)):
            problems.append({"at": pos, "field": "action_or_camera_record"})
        prev = row["previous"]
        if index == 0:
            if prev != {}:
                problems.append({"at": pos, "field": "initial_receipt", "actual": prev})
            continue
        request = rows[index - 1]
        check_fields(problems, pos + "/receipt", prev, tool=request["tool"], ok=True,
                     error=None, frame=frame)
        run_frame, received = prev.get("run_frame"), prev.get("received_frame")
        latency = prev.get("wall_latency_s")
        if (type(run_frame) is not int or type(received) is not int
                or not request["frame"] <= run_frame <= received < frame
                or not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0):
            problems.append({"at": pos, "field": "receipt_clock", "actual": prev})
        else:
            offsets[received - request["frame"]] += 1

    # The raw captures retain 60 opening pictures plus the final HUD. The reference
    # supplies the final HUD bytes for each game and every decision's JPEG hash.
    saved = [(596, "last-hud.jpg")]
    if local:
        saved += [(f, f"opening/{f:05}.jpg") for f in FRAMES[:60]]
    for frame, name in saved:
        jpeg = read_jpeg(name)
        if frame not in by_frame:
            problems.append({"at": where, "field": "missing_picture_decision", "frame": frame})
            continue
        check_fields(problems, where + "/" + name, by_frame[frame],
                     image_sha256=digest(jpeg), image_bytes=len(jpeg))
    metrics = {"seed": SEEDS[game], "turns_jsonl_sha256": digest(lines),
               "observed_decisions": len(rows), "first_frame": actual_frames[0] if rows else None,
               "last_frame": actual_frames[-1] if rows else None, "jpeg_bytes": jpeg_total,
               "retained_jpegs_checked": len(saved), "gateway_replies": cadence["replies"],
               "previous_reply_receipts": sum(bool(r["previous"]) for r in rows),
               "received_frames_after_request": dict(sorted(offsets.items())),
               "agent_errors": episode["agent_errors"], "gateway_action_errors": gateway["action_errors"],
               "gateway_refused": cadence["refused"], "gateway_dropped": cadence["dropped"],
               "reported_raw_score": episode["raw_score"]}
    return by_frame, metrics


def inspect(role, read, problems, *, local=False):
    summary = read("practice.json")
    details = read("gga_run_details.json")
    practice = json.loads(summary)
    gateway = json.loads(details)["per_game_results"]
    check_fields(problems, role, practice, game_order=list(SEEDS), practice_date="2026-12-23",
                 practice_seed_salt="selected-entry-dec23", notebook_sha256=NOTEBOOK[role],
                 source_sha256=AGENT[role])
    episodes = {e["game"]: e for e in practice["episodes"]}
    results = {g["game_id"]: g for g in gateway}
    for label, order in (("episodes", [e["game"] for e in practice["episodes"]]),
                         ("per_game_results", [g["game_id"] for g in gateway])):
        if order != list(SEEDS):
            problems.append({"at": role, "field": label, "actual_game_order": order})
    if local:
        check_fields(problems, role + "/listening", json.loads(read("notebook/listening.json")),
                     notebook_sha256=NOTEBOOK[role])
        log = read("notebook/server.log").decode()
        failures = [line for line in log.splitlines() if re.search(
            r"Traceback \(most recent call last\)|callback (?:failed|error)|agent exception",
            line, re.IGNORECASE)]
        participant = {"loaded_agents": log.count("[GGA InferenceServer] Loaded agent:"),
                       "failure_messages": failures}
        check_fields(problems, role + "/server", participant, loaded_agents=1, failure_messages=[])
    else:
        reference = json.loads(read("report.json"))
        participant = reference["participant"]
        check_fields(problems, role + "/server", participant, loaded_agents=1, callback_errors=0,
                     clean=True)
    report = {"notebook_sha256": NOTEBOOK[role], "agent_sha256": AGENT[role],
              "practice_json_sha256": digest(summary), "run_details_sha256": digest(details),
              "participant": participant, "games": {}}
    records = {}
    for game in SEEDS:
        prefix = ("games/" if local else "") + game + "/"
        if local:
            if json.loads(read(prefix + "practice.json")) != episodes[game]:
                problems.append({"at": f"{role}/{game}", "field": "individual_practice_summary"})
            lines = read(prefix + "turns.jsonl")
        else:
            check_fields(problems, f"{role}/{game}/release", reference["games"][game],
                         missing_frames=[], problems=[], scheduled=149, replies=149,
                         errors={"agent_errors": 0, "refused": 0, "dropped": 0})
            lines = gzip.decompress(read(prefix + "turns.jsonl.gz"))
        records[game], report["games"][game] = check_game(
            role, game, episodes[game], results[game], lines,
            lambda name: read(prefix + name), local, problems)
    report["totals"] = {k: sum(g[k] for g in report["games"].values()) for k in
                        ("observed_decisions", "gateway_replies", "previous_reply_receipts",
                         "retained_jpegs_checked", "agent_errors", "gateway_action_errors",
                         "gateway_refused", "gateway_dropped")}
    return report, records


def effect(receipt):
    # Handout-to-receipt latency may differ within one decision interval.
    # The applied tool, verdict, and effective grid frame must still agree.
    return {k: v for k, v in receipt.items()
            if k not in ("run_frame", "received_frame", "wall_latency_s")}


def compare(left, right):
    mismatches = {}
    games = {}
    for game in SEEDS:
        a, b = left[game], right[game]
        game_detail = {}
        counts = collections.Counter()
        for frame in sorted(a.keys() | b.keys()):
            if frame not in a or frame not in b:
                game_detail.setdefault("missing", []).append({"frame": frame,
                    "missing_from": "left" if frame not in a else "right"})
                continue
            first, second = a[frame], b[frame]
            for label, fields in (("action", ("tool", "params")),
                                  ("camera", ("image_sha256", "image_bytes")),
                                  ("decision_clock", ("frame", "seconds", "fps", "grid_frames"))):
                lv, rv = [[r[key] for key in fields] for r in (first, second)]
                if lv == rv:
                    counts[label + "_matches"] += 1
                else:
                    game_detail.setdefault(label, []).append({"frame": frame, "left": lv, "right": rv})
            prev_a, prev_b = first["previous"], second["previous"]
            if not prev_a and not prev_b:
                continue
            if effect(prev_a) != effect(prev_b):
                game_detail.setdefault("effect", []).append({"frame": frame,
                    "left": effect(prev_a), "right": effect(prev_b)})
            else:
                counts["effect_matches"] += 1
            counts["arrival_frame_differences"] += prev_a.get("received_frame") != prev_b.get("received_frame")
            counts["run_frame_differences"] += prev_a.get("run_frame") != prev_b.get("run_frame")
        games[game] = dict(counts)
        if game_detail:
            mismatches[game] = game_detail
    totals = collections.Counter()
    for counts in games.values():
        totals.update(counts)
    return {"games": games, "totals": dict(totals), "discrepancies": mismatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference_zip", "r34_build", "r34_run", "output_json"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--candidate", nargs=2, type=Path, metavar=("R35_BUILD", "R35_RUN"))
    args = parser.parse_args()
    problems = []
    comparisons = {}
    runs = {}
    report = {"runs": runs, "comparisons": comparisons, "validation_problems": problems}
    try:
        report["reference_zip_sha256"] = digest(args.reference_zip.read_bytes())
        if report["reference_zip_sha256"] != REFERENCE_ZIP:
            raise ValueError("released reference ZIP identity mismatch")
        with zipfile.ZipFile(args.reference_zip) as archive:
            runs["reference"], reference = inspect("reference", archive.read, problems)
        captures = [("R34", args.r34_build, args.r34_run)]
        if args.candidate:
            captures.append(("R35", *args.candidate))
        previous = previous_modules = None
        for role, build, run in captures:
            modules = check_build(build, run, role)
            runs[role], records = inspect(role, lambda path: (run / path).read_bytes(), problems, local=True)
            runs[role]["verified_installed_modules"] = len(modules)
            comparisons["reference_to_" + role] = compare(reference, records)
            if previous is not None:
                comparisons["R34_to_R35"] = compare(previous, records)
                changed = sorted(k for k in modules.keys() | previous_modules.keys()
                                 if modules.get(k) != previous_modules.get(k))
                report["changed_installed_modules"] = changed
                if changed != ["agent.py"]:
                    problems.append({"field": "changed_installed_modules", "actual": changed})
            previous, previous_modules = records, modules
    except (OSError, KeyError, IndexError, TypeError, ValueError, zipfile.BadZipFile, zlib.error) as exc:
        problems.append({"input_error": f"{type(exc).__name__}: {exc}"})
    report["passed"] = not problems and all(not c["discrepancies"] for c in comparisons.values())
    with args.output_json.open("x", encoding="utf-8") as output:
        output.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
