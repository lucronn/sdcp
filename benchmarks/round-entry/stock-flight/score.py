"""Regrade a complete ten-minute Asteroid Capitalist camera recording or a directed pair."""

from argparse import ArgumentParser
import base64
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import traceback
import zlib


GAME = "asteroid_capitalist"
FRAMES = range(4, 12000, 4)
DIRECTIONS = {"a", "s", "w", "d", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"}


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def error_detail(exc):
    frame = traceback.extract_tb(exc.__traceback__)[-1]
    return dict(error=type(exc).__name__, detail=str(exc), location=f"{Path(frame.filename).name}:{frame.lineno}",
                check=frame.line)


def identity(folder, notebook, episode=None):
    raw = notebook.read_bytes()
    book = digest(raw)
    ready = read(folder / "notebook/listening.json")
    require(ready["notebook_sha256"] == book, "Notebook identity mismatch")
    installed = (folder / "notebook/agent.py").read_bytes()
    agent = digest(installed)
    if episode is not None:
        require(episode["notebook_sha256"] == book and episode["source_sha256"] == agent,
                "Practice receipt differs from the installed player")
    modules = 0
    for cell in json.loads(raw)["cells"]:
        first, _, program = "".join(cell["source"]).partition("\n")
        if first == "%%writefile agent.py":
            payload = program.encode()
        elif first == "# Packed Python module agent.py":
            match = re.search(r"b64decode\('([a-zA-Z0-9+/=]+)', validate=True\)", program)
            require(match is not None, "Unrecognized packed agent.py")
            payload = zlib.decompress(base64.b64decode(match[1], validate=True))
        else:
            continue
        modules += 1
        require(payload == installed, "Installed agent differs from frozen notebook")
    require(modules == 1, "Expected exactly one packaged agent")
    return {"notebook": book, "agent": agent}


def accepted(previous, following):
    """The organizer applies an input at the first grid point *after* its counted frame."""
    reply = following.get("previous")
    if not isinstance(reply, dict):
        return False
    run, received = reply.get("run_frame"), reply.get("received_frame")
    latency = reply.get("wall_latency_s")
    return (
        reply.get("ok") is True and reply.get("tool") == previous["tool"]
        and "error" in reply and reply["error"] is None
        and not any(reply.get(k) for k in ("notice", "replaced", "dropped"))
        and type(reply.get("frame")) is int and reply["frame"] == following["frame"]
        and type(run) is int and type(received) is int
        and previous["frame"] <= run <= received < following["frame"]
        and received // 4 + 1 == following["frame"] // 4
        and type(latency) in (int, float) and math.isfinite(latency) and latency >= 0
    )


def timing(rows, episode, game):
    from practice_grid import decision_grid

    frames = [r["frame"] for r in rows]
    missing = sorted(set(FRAMES) - set(frames))
    failures = []

    def check(condition, reason):
        if not condition:
            failures.append(reason)

    check(frames == list(FRAMES), "decision frames differ from frames 4..11996 in steps of four")
    check(episode["decision_grid"] == decision_grid(rows), "decision grid summary differs from the ledger")
    check(rows and rows[0].get("previous") == {}, "unexpected initial action receipt")
    bad_frames = []
    offsets, rendered_offsets, latencies = Counter(), Counter(), []
    for prior, row in zip(rows, rows[1:]):
        if not accepted(prior, row):
            bad_frames.append(row["frame"])
            continue
        reply = row["previous"]
        offsets[reply["received_frame"] - prior["frame"]] += 1
        rendered_offsets[reply["run_frame"] - prior["frame"]] += 1
        latencies.append(reply["wall_latency_s"])
    check(not bad_frames and len(latencies) == len(FRAMES) - 1, "missing or invalid following receipts")
    cadence, render, camera = game["cadence_stats"], game["render_stats"], game["picture_stats"]
    check(episode["minutes"] == 10 and game["status"] == "ok"
          and episode["game_s"] == render["game_s"] == game["elapsed_s"] == 600
          and episode["wall_capped_s"] is render["wall_capped_s"] is None, "incomplete 600-second episode")
    check(episode["steps"] == game["steps"] == cadence["replies"] == len(rows) == len(FRAMES),
          "organizer decision or reply total differs")
    check(camera["drawn"] == 12000, "organizer rendered frame count differs")
    check(cadence["lag"] == {"1": len(rows)}, "one or more organizer replies missed the next grid")
    check(cadence["skipped"] == sum(r["tool"] == "skip" for r in rows), "skip count differs")
    check(not any(cadence[k] for k in ("dropped", "replaced", "refused", "relaunches", "reloads")),
          "organizer recorded a delivery error or restart")
    check(not any(episode[k] for k in ("agent_errors", "refused", "dropped"))
          and not game["action_errors"] and not game["dropped"] and not any("agent_error" in r for r in rows),
          "agent or organizer reported an action error")
    check(not render["hangs"] and not render["input_timeouts"] and not render["observer_failures"]
          and not render["reader_lost"] and not render["relaunch_reasons"], "organizer reported a renderer failure")
    check(episode["frame_hashes"] == {"frames": len(rows), "jpeg_bytes": sum(r["image_bytes"] for r in rows)},
          "camera ledger byte or frame total differs")
    # The final decision has no subsequent camera receipt. Its response exists only in organizer totals.
    return dict(failures=failures, decisions=len(rows), first_frame=frames[0] if frames else None,
                last_frame=frames[-1] if frames else None, missing_frames=missing,
                accepted_following_receipts=len(latencies), invalid_receipt_frames=bad_frames,
                run_frames_after_request=dict(sorted(rendered_offsets.items())),
                received_frames_after_request=dict(sorted(offsets.items())),
                max_receipt_wall_s=max(latencies, default=None),
                organizer_replies=cadence["replies"], organizer_lag_in_grid_points=cadence["lag"],
                organizer_elapsed_s=game["elapsed_s"], renderer=render, picture_stats=camera)


def losses(rows):
    """Count only contiguous old, old, old-1, old-1 readings, excluding menus and restarts."""
    events = []
    for a, b, c, d in zip(rows, rows[1:], rows[2:], rows[3:]):
        four = (a, b, c, d)
        if any(r.get("menu") or type(r.get("ships")) is not int for r in four):
            continue
        if ([r["frame"] - a["frame"] for r in four] == [0, 4, 8, 12]
                and a["ships"] == b["ships"] == c["ships"] + 1 == d["ships"] + 1):
            events.append(dict(frame=c["frame"], before=a["ships"], after=c["ships"],
                               picture_frames=[r["frame"] for r in four],
                               pictures=[r["image_sha256"] for r in four]))
    return events


def ledger(folder):
    lines = (folder / "turns.jsonl").read_bytes()
    rows = [json.loads(line) for line in lines.splitlines()]
    require(rows, "No delivered decisions")
    for row in rows:
        require(type(row["frame"]) is int and row["fps"] == 20 and row["grid_frames"] == 4
                and row["seconds"] == row["frame"] / 20, "Invalid decision frame or clock")
        require(isinstance(row["image_sha256"], str) and re.fullmatch("[0-9a-f]{64}", row["image_sha256"])
                and type(row["image_bytes"]) is int and row["image_bytes"] > 0, "Invalid camera reference")
        require(all(row.get(k) is None or type(row[k]) is int for k in ("cash", "ships", "result_cash"))
                and ("menu" not in row or type(row["menu"]) is bool), "Invalid HUD value type")
    return rows, digest(lines)


def interrupted(folder, notebook):
    from balances import photo

    closing = ("practice.json", "gga_run_details.json", "submission.parquet", "last-pair.json")
    missing = [name for name in closing if not (folder / name).is_file()]
    require(missing, "Complete organizer files require the single recording grader")
    who = identity(folder, notebook)
    rows, ledger_sha = ledger(folder)
    frames = [r["frame"] for r in rows]
    require(frames == sorted(set(frames)) and all(f in FRAMES for f in frames), "Invalid partial decision order")
    require(rows[0].get("previous") == {}, "Unexpected initial receipt")
    pictures = folder / "decision-pictures"
    hashes = set()
    for row in rows:
        jpeg = photo(pictures, row["image_sha256"])
        require(len(jpeg) == row["image_bytes"], "Partial camera ledger byte count differs")
        hashes.add(row["image_sha256"])
    extras = sorted(p.stem for p in pictures.glob("*.jpg") if p.stem not in hashes)
    offsets = Counter()
    invalid = []
    for prev, row in zip(rows, rows[1:]):
        if accepted(prev, row):
            offsets[row["previous"]["received_frame"] - prev["frame"]] += 1
        else:
            invalid.append(row["frame"])
    return dict(status="interrupted", identity=who, files={"turns.jsonl":ledger_sha,
                "notebook/listening.json":digest((folder / "notebook/listening.json").read_bytes()),
                "notebook/agent.py":who["agent"]},
                missing_organizer_or_closing_files=missing, first_frame=frames[0], last_frame=frames[-1],
                last_observation_s=rows[-1]["seconds"], decisions=len(rows),
                missing_frames_through_last=sorted(set(range(4, frames[-1]+1, 4)) - set(frames)),
                expected_decisions_after_last=(FRAMES[-1] - frames[-1]) // 4,
                accepted_following_receipts=offsets.total(), invalid_receipt_frames=invalid,
                received_frames_after_request=dict(sorted(offsets.items())),
                decision_jpegs_verified=len(hashes), decision_jpeg_bytes=sum(r["image_bytes"] for r in rows),
                extra_jpeg_files=extras)


def measure(folder, notebook):
    from balances import evaluate

    episode = read(folder / "practice.json")
    game, = read(folder / "gga_run_details.json")["per_game_results"]
    who = identity(folder, notebook, episode)
    salt = episode.get("practice_seed_salt")
    seed = zlib.crc32(f"{salt or 'gga-v1'}:{GAME}".encode())
    require(episode["game"] == game["game_id"] == GAME, "Unexpected game")
    require(episode["seed"] == game["seed"] == seed, "Seed does not match the organizer's derivation")
    rows, ledger_sha = ledger(folder)
    clock = timing(rows, episode, game)
    report = dict(status="technical_failure" if clock["failures"] else "verified",
                  identity=who, game=GAME, seed=seed, seed_salt=salt,
                  practice_date=episode.get("practice_date"), timing=clock,
                  best_single_cash=None, sum_across_restarts=None, confirmed_restarts=None,
                  confirmed_single_reserve_drops=None, files={"turns.jsonl": ledger_sha})
    try:
        for name in ("practice.json", "gga_run_details.json", "submission.parquet", "last-pair.json"):
            report["files"][name] = digest((folder / name).read_bytes())
        final = read(folder / "last-pair.json")
        last = rows[-1]
        require(len(final) == 2 and final[-1] == [last["seconds"], last["image_sha256"]]
                and final[0][0] == (last["frame"] - 1) / 20
                and re.fullmatch("[0-9a-f]{64}", final[0][1]), "Closing camera pair differs from last delivered frames")
        # The released grader hashes and decodes every original JPEG, checks every saved HUD
        # reading, rebuilds all legs and corroborates the closing pair and actual Parquet row.
        balance = evaluate(folder)
        events = losses(rows)
        report.update(best_single_cash=balance["best_game"], sum_across_restarts=balance["sum_across_games"],
                      cash_evidence=balance["reference"]["comparisons"], confirmed_restarts=balance["confirmed_restarts"],
                      legs=balance["legs"], confirmed_single_reserve_drops=len(events), reserve_drops=events,
                      jpeg_files_reread=balance["original_pictures"], jpeg_bytes_reread=balance["original_bytes"],
                      last_pair=final, organizer_raw=balance["raw"], gateway_row=episode["gateway_row"])
    except (OSError, ValueError, AssertionError, KeyError, IndexError, TypeError) as exc:
        if not clock["failures"]:
            report["status"] = "evidence_error"
        report["evidence_error"] = error_detail(exc)
    return report, rows


def controls(row):
    """Preserve step order, durations, buttons and coordinates. Key and button lists denote sets."""
    tool, params = row["tool"], row["params"]
    if tool != "sequence":
        return tool, params
    steps = []
    for step in params["steps"]:
        item = dict(step)
        for key in ("keys", "buttons"):
            if key in item:
                item[key] = sorted(item[key])
        steps.append(item)
    return tool, dict(params, steps=steps)


def omit_direction(row):
    tool, params = controls(row)
    if tool != "sequence":
        return tool, params
    steps = [dict(s, keys=[k for k in s.get("keys", []) if k not in DIRECTIONS]) for s in params["steps"]]
    return tool, dict(params, steps=steps)


def pointer(row):
    tool, params = controls(row)
    if tool != "sequence":
        return tool, params
    return tool, [{k:v for k, v in s.items() if k != "keys"} for s in params["steps"]]


def compare(left, right):
    require(len(left) == len(right) == len(FRAMES)
            and all(a["frame"] == b["frame"] == f for f, a, b in zip(FRAMES, left, right)), "Incomplete paired grid")
    first_control = first_picture = None
    same_pictures = same_controls = 0
    for i, (a, b) in enumerate(zip(left, right)):
        if a["image_sha256"] == b["image_sha256"]:
            same_pictures += 1
        elif first_picture is None:
            first_picture = dict(frame=a["frame"], seconds=a["seconds"],
                                 parent=a["image_sha256"], trial=b["image_sha256"])
        if controls(a) == controls(b):
            same_controls += 1
        elif first_control is None:
            same_picture = a["image_sha256"] == b["image_sha256"]
            evidence = {}
            for role, r, rows in (("parent", a, left), ("trial", b, right)):
                later = rows[i+1] if i+1 < len(rows) else None
                evidence[role] = dict(jpeg=r["image_sha256"], tool=r["tool"], params=r["params"],
                                      following_receipt=later["previous"] if later else None)
            # Equality here tests every physical field except directional keys, including
            # the pointer/button program across every step and the exact step durations.
            direction_only = omit_direction(a) == omit_direction(b)
            proven = same_picture and first_picture is None and direction_only and i+1 < len(left)
            first_control = dict(frame=a["frame"], seconds=a["seconds"], same_jpeg=same_picture,
                                 matching_camera_prefix_through_decision=first_picture is None,
                                 identical_pointer_program=pointer(a) == pointer(b),
                                 identical_control_except_directions=direction_only,
                                 shared_camera_direction_change_with_following_receipts=proven, **evidence)
    return dict(shared_frames=len(left), identical_jpegs=same_pictures, identical_controls=same_controls,
                first_changed_control=first_control, first_changed_jpeg=first_picture)


def pair(left, right):
    (a, rows_a), (b, rows_b) = left, right
    clean = a["status"] == b["status"] == "verified"
    require((a["game"], a["seed"], a["seed_salt"], a["practice_date"]) ==
            (b["game"], b["seed"], b["seed_salt"], b["practice_date"]), "Paired course or date differs")
    fields = ("status", "identity", "files", "best_single_cash", "sum_across_restarts",
              "confirmed_single_reserve_drops", "confirmed_restarts", "timing")
    status = "technical_failure" if any(r["status"] == "technical_failure" for r in (a,b)) else "evidence_error"
    result = dict(status="verified" if clean else status, game=a["game"], seed=a["seed"],
                  seed_salt=a["seed_salt"], practice_date=a["practice_date"],
                  parent={k:a[k] for k in (*fields, "cash_evidence", "evidence_error") if k in a},
                  trial={k:b[k] for k in (*fields, "cash_evidence", "evidence_error") if k in b},
                  comparison=compare(rows_a, rows_b) if clean else None)
    result["trial_minus_parent"] = {
        k:b[k]-a[k] if clean and a[k] is not None and b[k] is not None else None
        for k in ("best_single_cash", "sum_across_restarts", "confirmed_single_reserve_drops", "confirmed_restarts")
    }
    return result


def self_test():
    from balances import photo
    from practice_hud import confirmed_flight_earnings

    prior = dict(frame=4, tool="sequence")
    good = dict(ok=True, error=None, tool="sequence", frame=8, received_frame=5, run_frame=5, wall_latency_s=.02)
    assert accepted(prior, dict(frame=8, previous=good))
    for changes in (dict(tool="click"), dict(ok=False), dict(replaced=True), dict(dropped=True),
                    dict(notice="late"), dict(error="invalid"), dict(frame=7), dict(received_frame=8),
                    dict(run_frame=3), dict(run_frame=6), dict(wall_latency_s=-1)):
        assert not accepted(prior, dict(frame=8, previous=dict(good, **changes))), changes
    cases = [{"seconds":.2, "menu":True}]
    for i, (cash, ships) in enumerate(((0,8), (0,8), (50,7), (50,7)), start=2):
        cases.append(dict(seconds=i/5, frame=i*4, cash=cash, ships=ships, image_sha256=str(i)))
    assert len(losses(cases[1:])) == 1
    assert not losses([*cases[1:4], dict(cases[-1], frame=72)])
    assert not losses([*cases[1:4], dict(cases[-1], menu=True)])
    steer = dict(tool="sequence", params={"steps":[dict(keys=["a", "w"], buttons=["left"], x=12, y=17, duration_frames=0)]})
    step, = steer["params"]["steps"]
    reversed_order = dict(tool="sequence", params={"steps":[dict(step, keys=["w", "a"])]})
    changed_keys = dict(tool="sequence", params={"steps":[dict(step, keys=["d"])]})
    changed_pointer = dict(tool="sequence", params={"steps":[dict(step, y=18)]})
    assert controls(steer) == controls(reversed_order) and controls(steer) != controls(changed_keys)
    assert pointer(steer) == pointer(changed_keys) and omit_direction(steer) == omit_direction(changed_keys)
    assert pointer(steer) != pointer(changed_pointer) and omit_direction(steer) != omit_direction(changed_pointer)
    cases += [dict(seconds=1.2, menu=True, result_cash=50), dict(seconds=1.4, menu=True, result_cash=50)]
    cases += [dict(seconds=8/5, cash=0, ships=8), dict(seconds=9/5, cash=0, ships=8)]
    cases += [dict(seconds=2, cash=30, ships=8), dict(seconds=11/5, cash=30, ships=8)]
    totals = confirmed_flight_earnings(cases)
    assert totals["confirmed_dollars"] == 80 and totals["confirmed_restarts"] == 1
    assert max(x["confirmed_peak"] for x in totals["legs"]) == 50
    assert confirmed_flight_earnings(cases[:-2] + [dict(seconds=2, cash=999, ships=8)])["confirmed_dollars"] == 50
    with TemporaryDirectory() as temp:
        expected = b"original"
        key = digest(expected)
        (Path(temp) / (key + ".jpg")).write_bytes(b"changed")
        try:
            photo(Path(temp), key)
        except ValueError:
            pass
        else:
            raise AssertionError("Changed camera bytes were accepted")
    return {"status":"verified", "checks":["following receipt and clocks", "confirmed reserve drop",
            "menu and gap abstention", "steering and exact pointer program", "separate restart balances",
            "unconfirmed one-picture balance", "tampered JPEG"]}


def recording_checks(run, notebook):
    """Perturb a temporary ledger while reading the unchanged organizer files and originals."""
    original, rows = measure(run, notebook)
    require(original["status"] == "verified", "Regression tests require an intact reference capture")
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for name in ("decision-pictures", "last-pair.json", "practice.json", "gga_run_details.json",
                     "submission.parquet", "notebook"):
            (folder / name).symlink_to((run / name).resolve())

        def reread(changed):
            (folder / "turns.jsonl").write_text("".join(json.dumps(r) + "\n" for r in changed))
            return measure(folder, notebook)[0]

        index = next(i for i, r in enumerate(rows) if type(r.get("cash")) is int)
        wrong = list(rows)
        wrong[index] = dict(rows[index], cash=rows[index]["cash"] + 1)
        cash = reread(wrong)
        assert cash["status"] == "evidence_error" and cash["best_single_cash"] is None
        wrong[index] = dict(rows[index], previous=dict(rows[index]["previous"], ok=False))
        receipt = reread(wrong)
        assert receipt["status"] == "technical_failure"
        assert receipt["timing"]["invalid_receipt_frames"] == [rows[index]["frame"]]
        missing = reread(rows[:index] + rows[index+1:])
        assert missing["status"] == "technical_failure" and missing["timing"]["missing_frames"] == [rows[index]["frame"]]
        return dict(original_turns_sha256=original["files"]["turns.jsonl"], frame=rows[index]["frame"],
                    altered_cash=cash["status"], failed_receipt=receipt["status"], missing_decision=missing["status"])


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, required=True, help="released practice source with practice_hud.py")
    cli.add_argument("--helpers", type=Path, required=True, help="released flight-closing/stock-clock directory")
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("single", "interrupted"):
        single = modes.add_parser(mode)
        single.add_argument("run", type=Path)
        single.add_argument("notebook", type=Path)
    paired = modes.add_parser("pair")
    for name in ("parent", "trial", "parent_notebook", "trial_notebook"):
        paired.add_argument(name, type=Path)
    tests = modes.add_parser("self-test")
    tests.add_argument("--recording", nargs=2, type=Path, metavar=("RUN", "NOTEBOOK"),
                       help="also run three end-to-end fault checks against an intact public capture")
    args = cli.parse_args()
    sys.path[:0] = [str(args.helpers.resolve()), str(args.source.resolve())]
    try:
        require(__debug__, "The released grader requires Python assertions")
        if args.mode == "self-test":
            result = self_test()
            if args.recording:
                result["recording_checks"] = recording_checks(*args.recording)
        elif args.mode == "single":
            result, _ = measure(args.run, args.notebook)
        elif args.mode == "interrupted":
            result = interrupted(args.run, args.notebook)
        else:
            result = pair(measure(args.parent, args.parent_notebook), measure(args.trial, args.trial_notebook))
    except (OSError, ValueError, AssertionError, KeyError, IndexError, TypeError) as exc:
        result = dict(status="evidence_error", **error_detail(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
