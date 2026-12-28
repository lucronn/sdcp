"""Audit completed four-minute practice ledgers and the retained score photographs."""

from argparse import ArgumentParser
from collections import deque
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import zlib

from PIL import Image

from opportunities import board, observed_step, position, reading


PARENT = "aed52b7748489191d4bcdafab4c85e35f71b2f87e7722a3ee3314375e419e84f"
DAY = "2035-12-12"
WALLS = "5ac697f7e1b6e2dac62c2295bafe42a87431d6552d3e9213439850a3bf582579"
ARROWS = {"ArrowLeft": -1, "ArrowRight": 1, "ArrowUp": -30, "ArrowDown": 30}
FIELDS = ("battery", "nutrients", "floor", "score")
FILES = ("practice.json", "turns.jsonl", "gga_run_details.json", "submission.parquet", "best.jpg")

# Frozen public status-row glyphs. Decode saved pictures without running either notebook.
DIGITS = (
    0x78e6878181818187e678, 0x78f818181818181818ff, 0x3c42030302061c3860ff,
    0x3e4203021c060301837c, 0x61e26264646ff06061f, 0x7e4040407e43010103fc,
    0x1f70e080fee78181e77e, 0xff0106060e0808181010, 0x7e87818778878181877e,
    0x78868787877907060ef0,
)


class Invalid(ValueError):
    pass


def require(condition, detail):
    if not condition:
        raise Invalid(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def number(glyphs):
    result = ""
    for glyph in glyphs:
        small = glyph.resize((8, 10), Image.Resampling.BILINEAR)
        bits = int.from_bytes(small.point([0] * 128 + [255] * 128).convert("1").tobytes(), "big")
        best, second, *_ = sorted(((bits ^ sample).bit_count(), i) for i, sample in enumerate(DIGITS))
        require(best[0] <= 13 and second[0] - best[0] >= 2, "Unclear status digit")
        result += str(best[1])
    return result


def pictured(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        strip = image.crop((0, 0, image.width, round(image.height * .04)))
    mask = strip.convert("L").point([0] * 100 + [255] * 156)
    fields = [[]]
    calendar = []
    for span in re.finditer(rb"\x01+", bytes(mask.getprojection()[0])):
        left, right = span.span()
        column = mask.crop((left, 0, right, mask.height))
        letter = column.crop(column.getbbox())
        if left >= mask.width // 2:
            calendar.append(letter)
        elif letter.width <= 3 and letter.height >= .35 * mask.height:
            fields.append([])
        else:
            fields[-1].append(letter)
    require(len(fields) >= 5 and len(calendar) >= 8 and number(fields[0][-2:]) == "50",
            "Unreadable status strip")
    numeric = [fields[0][8:-3], fields[1][10:], fields[2][6:], fields[3][6:]]
    hud = {name: int(number(letters)) for name, letters in zip(FIELDS, numeric)}
    return date.fromisoformat(number(calendar[-8:])).isoformat(), hud


def check_book(folder, book, receipt):
    contents = book.read_bytes()
    pin = sha256(contents).hexdigest()
    require(pin == receipt["notebook_sha256"], "Notebook digest mismatch")
    notebook = json.loads(contents)
    files = {}
    for cell in notebook["cells"]:
        header, _, source = "".join(cell["source"]).partition("\n")
        if header.startswith("%%writefile "):
            name = header.split()[1]
            require(name == Path(name).name and name not in files, "Invalid notebook module")
            files[name] = sha256(source.encode()).hexdigest()
            require(files[name] == digest(folder / "notebook" / name), "Installed module mismatch")
    require(files["agent.py"] == receipt["source_sha256"], "Practice player digest mismatch")
    first = notebook["cells"][0]
    require("".join(first["source"]).startswith("%%writefile agent.py\n"), "Unexpected first cell")
    del first["source"]
    return pin, sha256(json.dumps(notebook, sort_keys=True).encode()).hexdigest()


def check_turns(rows):
    require([row["frame"] for row in rows] == list(range(4, 4800, 4)), "Incomplete decision grid")
    require(rows[0]["previous"] == {}, "Unexpected opening receipt")
    for i, row in enumerate(rows):
        f = row["frame"]
        require(row["seconds"] == f / 20 and (row["fps"], row["grid_frames"]) == (20, 4)
                and row["image_bytes"] > 0 and re.fullmatch("[a-f0-9]{64}", row["image_sha256"]),
                f"Invalid clock or camera hash at {f}")
        require(not row.get("agent_error") and (
            row["tool"] == "skip" and row["params"] == {} and row["key"] is None
            or row["tool"] == "press_key" and row["params"] == {"key": row["key"]}
            and (row["key"] in ARROWS or row["key"] in ("Space", "r", "R"))
        ), f"Invalid command at {f}")
        hud = row.get("hud")
        if hud:
            require(all(type(hud[k]) is int for k in FIELDS) and 0 <= hud["battery"] <= 50
                    and hud["score"] == hud["floor"] * hud["nutrients"] > 0, f"Invalid HUD at {f}")
        if i:
            ack = row["previous"]
            require(ack["tool"] == rows[i-1]["tool"] and ack["ok"] is True and ack["frame"] == f
                    and f-4 <= ack["run_frame"] <= ack["received_frame"] < f
                    and not any(ack.get(k) for k in ("error", "notice", "refused", "dropped", "replaced")),
                    f"Missing, late or rejected receipt at {f}")


def check_clock(receipt, detail, rows):
    cadence, render = detail["cadence_stats"], detail["render_stats"]
    grid = receipt["decision_grid"]
    require(grid["first_frame"] == 4 and grid["last_frame"] == 4796 and grid["grid_frames"] == 4
            and grid["observed_points"] == len(rows) and grid["unobserved_points"] == grid["gaps"] == 0
            and not any(receipt["missed_reply_clocks"].values()), "Recorder reported missed turns")
    feedback = receipt["arrow_feedback"]
    observed = sum(a["status"] == "observed" for r in rows for a in r.get("arrow_feedback", []))
    require(feedback["issued"] == sum(r["key"] in ARROWS for r in rows) and feedback["observed"] == observed
            and receipt["floor_transitions"] == [r["floor_transition"] for r in rows if "floor_transition" in r],
            "Recorder and camera ledger disagree on movement")
    require(receipt["game"] == detail["game_id"] == "blarglike" and detail["status"] == "ok"
            and receipt["minutes"] == 4 and detail["elapsed_s"] == receipt["game_s"] == render["game_s"] == 240
            and render["wall_capped_s"] is receipt["wall_capped_s"] is None
            and detail["picture_stats"]["drawn"] == 4800 and render["headless"]
            and receipt["steps"] == detail["steps"] == cadence["replies"] == len(rows)
            and receipt["last_observation_s"] == rows[-1]["seconds"]
            and receipt["frame_hashes"] == {"frames": len(rows), "jpeg_bytes": sum(r["image_bytes"] for r in rows)}
            and receipt["practice_request_builder"] == "reuse-tool-catalog",
            "Incomplete four-minute organizer run")
    for data, fields in (
        (receipt, ("refused", "dropped", "agent_errors")),
        (detail, ("action_errors", "dropped")),
        (render, ("input_timeouts", "hangs")),
        (cadence, ("refused", "replaced", "dropped", "reloads", "relaunches")),
    ):
        require(all(data[key] == 0 for key in fields), "Gateway or input failure")
    salt = receipt.get("practice_seed_salt", "gga-v1")
    require(detail["seed"] == receipt["seed"] == zlib.crc32(f"{salt}:blarglike".encode()),
            "Seed or seed salt mismatch")
    return {"date": receipt["practice_date"], "seed": detail["seed"], "salt": salt,
            "browser": render["browser"], "renderer": render["gl_renderer"], "game_seconds": detail["elapsed_s"],
            "wall_allowance": render["wall_s"], "drawn": detail["picture_stats"]["drawn"],
            "turns": len(rows), "receipts": len(rows) - 1}


def check_opening(folder, receipt, rows):
    layout = receipt["opening_layout"]
    day = receipt["practice_date"]
    require(layout and layout["pictured_date"] == day and len(layout["walls"]) == 600
            and (layout["columns"], layout["rows"], layout["grid_frames"]) == (30, 20, 4)
            and len(layout["frames"]) == len(layout["images"]) == 2
            and layout["frames"][1] == layout["frames"][0] + 4, "Unconfirmed opening")
    for f, pin in zip(layout["frames"], layout["images"]):
        raw = (folder / "opening" / f"{f:05d}.jpg").read_bytes()
        require(sha256(raw).hexdigest() == pin == rows[f//4-1]["image_sha256"]
                and pictured(raw)[0] == day, f"Date or opening picture mismatch at {f}")
    cells = next(row["maze_tiles"] for row in rows if row.get("maze_tiles"))
    walls = "".join("#" if c == "#" else "." for c in cells)
    require(walls == layout["walls"], "Opening geometry mismatch")
    pin = sha256(walls.encode()).hexdigest()
    if day == DAY:
        require(pin == WALLS and receipt["seed"] == 1899057164, "Different December 12 layout")
    return {"walls_sha256": pin, "images": layout["images"], "frames": layout["frames"]}


def photo(folder, rows, attempt, role, day):
    saved = attempt[role]
    f = saved["frame"]
    row = rows[f//4-1]
    name = f"maze-{attempt['ordinal']:03d}-{role}.jpg"
    jpeg = (folder / name).read_bytes()
    pictured_day, hud = pictured(jpeg)
    require(saved["image"] == name and f == row["frame"] and row["seconds"] == saved["seconds"]
            and sha256(jpeg).hexdigest() == saved["sha256"] == row["image_sha256"]
            and pictured_day == day and hud == {k: saved[k] for k in FIELDS},
            f"Uncorroborated {role} at {f}")
    if role == "opening":
        require(hud["nutrients"] == hud["floor"] == 1 and hud["battery"] == 50
                and hud["score"] in (0, 1), "Incorrect attempt opening")
    else:
        require(row.get("hud") == hud, f"Ledger disagrees with {role} picture at {f}")
    return dict(frame=f, seconds=row["seconds"], sha256=saved["sha256"], **hud)


def check_attempts(folder, receipt, rows):
    attempts = receipt["maze_attempts"]
    retry = receipt["maze_retry_scores"]
    require(attempts and retry["first_uncertain_attempt"] is None
            and retry["verified_restarts"] == len(attempts)-1, "Incomplete attempt history")
    results = []
    for index, attempt in enumerate(attempts):
        opening = photo(folder, rows, attempt, "opening", receipt["practice_date"])
        start = opening["frame"]
        require(attempt["ordinal"] == index + 1 and start == attempt["first_observed_frame"],
                "Broken attempt order")
        restart = attempt["restart"]
        if index == 0:
            require(attempt["origin"] == "first_opening" and restart is None, "Missing first opening")
        else:
            death = results[-1]["depletion"]
            require(death and attempt["origin"] == "verified_restart" and restart, "Unconfirmed retry")
            issued, applied = restart["issued_frame"], restart["acknowledged_frame"]
            require(death["frame"] <= issued < applied <= start and applied == issued + 4
                    and rows[issued//4-1]["key"] in ("r", "R")
                    and rows[applied//4-1]["previous"]["frame"] == applied, "Missing restart key")
        stop = attempts[index + 1]["first_observed_frame"] if index + 1 < len(attempts) else 4800
        observed = [r for r in rows[start//4-1:stop//4-1] if r.get("hud")]
        peak = photo(folder, rows, attempt, "peak", receipt["practice_date"])
        require(observed and peak == reading(max(observed, key=lambda r: r["hud"]["score"])),
                "Attempt peak disagrees with decision history")
        exhausted = next((r for r in observed if r["hud"]["battery"] == 0), None)
        depletion = None
        if exhausted:
            depletion = photo(folder, rows, attempt, "depletion", receipt["practice_date"])
            require(attempt["status"] == "depleted" and depletion == reading(exhausted),
                    "Unconfirmed depletion")
        else:
            require(attempt["status"] == "open" and not attempt["depletion"],
                    "Unobserved attempt ending")
        results.append(dict(opening=opening, peak=peak, depletion=depletion, restart=restart,
                            last_hud=reading(observed[-1]), status=attempt["status"]))
    best = max(results, key=lambda a: a["peak"]["score"])["peak"]
    score = receipt["practice_score"]
    require(best["score"] == score["value"] == receipt["displayed_peak"]["score"]
            and best["frame"] == receipt["displayed_peak"]["frame"]
            and best["sha256"] == score["picture"]["sha256"] == digest(folder / "best.jpg")
            and score["evidence"] == "attempt_hud" and score["lower_bound"] is False,
            "Best photograph and HUD score disagree")
    return results


def check(folder, book):
    receipt = json.loads((folder / "practice.json").read_bytes())
    detail, = json.loads((folder / "gga_run_details.json").read_bytes())["per_game_results"]
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    pin, remainder = check_book(folder, book, receipt)
    check_turns(rows)
    settings = check_clock(receipt, detail, rows)
    opening = check_opening(folder, receipt, rows)
    attempts = check_attempts(folder, receipt, rows)
    require(receipt["raw_score"] == detail["score"] and receipt["gateway_row"]["game_id"] == "blarglike",
            "Gateway score mismatch")
    result = dict(notebook=pin, source=receipt["source_sha256"], other_cells_sha256=remainder, settings=settings,
                  opening=opening, attempts=attempts, first=attempts[0]["peak"]["score"],
                  best=max(a["peak"]["score"] for a in attempts),
                  gateway_raw_score=detail["score"], gateway_row_score=receipt["gateway_row"]["score"],
                  sha256={name: digest(folder / name) for name in FILES})
    if attempts[0]["depletion"]:
        result["first_death"] = last_moves(rows, attempts[0]["depletion"])
    if settings["date"] == DAY:
        result["at_2104"] = decision(rows, 2104//4-1)
    return result, rows


def adjacent(cell, key):
    if key not in ARROWS:
        return None
    target = cell + ARROWS[key]
    if 0 <= target < 600 and abs(cell % 30 - target % 30) <= 1:
        return target
    return None


def distances(cells):
    """Shortest walk to each pictured resource, treating flowers as stationary."""
    start = cells.index("@")
    steps = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cells[cell] == ">":
            continue
        for key in ARROWS:
            target = adjacent(cell, key)
            if target is not None and target not in steps and cells[target] != "#":
                steps[target] = steps[cell] + 1
                queue.append(target)
    return {name: min((d for cell, d in steps.items() if cells[cell] == tile), default=None)
            for name, tile in (("stairs", ">"), ("battery", "b"), ("flower", "f"))}


def witnessed(rows, index, start, destination):
    outcome = observed_step(rows, index, start, destination)
    if not outcome:
        return None
    order, wait, landed = rows[index:index+3]
    feedback, = [a for a in landed["arrow_feedback"] if a["issued_frame"] == order["frame"]]
    require(wait["frame"] <= feedback["last_old_frame"] < feedback["first_new_frame"] <= landed["frame"]
            and (feedback["last_old_frame"] != wait["frame"] or feedback["last_old_sha256"] == wait["image_sha256"])
            and re.fullmatch("[a-f0-9]{64}", feedback["first_new_sha256"]),
            f"Invalid visual feedback at {order['frame']}")
    outcome["first_visible_sha256"] = feedback["first_new_sha256"]
    return outcome


def decision(rows, index):
    row = rows[index]
    result = {"frame": row["frame"], "key": row["key"], "hud": row.get("hud"), "sha256": row["image_sha256"]}
    cells = board(row)
    if len(cells) == 600 and cells.count("@") == cells.count(">") == 1 and row.get("hud"):
        start = cells.index("@")
        result.update(player=position(start), stairs=position(cells.index(">")),
                      batteries=[position(i) for i, c in enumerate(cells) if c == "b"],
                      static_distances=distances(cells))
        dest = adjacent(start, row["key"])
        if dest is not None:
            result["target_tile"] = cells[dest]
            result["step"] = witnessed(rows, index, start, dest)
            if result["step"]:
                result["landed"] = board(rows[index+2]).find("@")
    return result


def last_moves(rows, death):
    end = death["frame"]//4-1
    turns = [i for i in range(end) if rows[i]["key"] in ARROWS and rows[i].get("hud")]
    require(turns, "Depletion without a preceding turn")
    moves = []
    for index in turns[-12:]:
        row = rows[index]
        moves.append(dict(frame=row["frame"], key=row["key"], player=board(row).find("@"), **row["hud"]))
    return dict(depletion=death, last_moves=moves, final_decision=decision(rows, turns[-1]))


def route(rows, index):
    """Require two witnessed presses, a five-unit recharge and a one-unit exit debit."""
    result = {"verified": False}
    if index + 4 >= len(rows):
        return result
    order, wait, landed, pending, arrival = rows[index:index+5]
    cells = board(order)
    if len(cells) != 600 or cells.count("@") != 1 or cells.count(">") != 1 or not order.get("hud"):
        return result
    player, stairs = cells.index("@"), cells.index(">")
    battery = adjacent(player, order["key"])
    if battery is None or cells[battery] != "b" or stairs not in [adjacent(battery, k) for k in ARROWS]:
        return result
    result.update(player=position(player), battery=position(battery), stairs=position(stairs))
    for row in (order, wait, landed):
        require(row.get("hud") and (row.get("maze_tiles") or (row.get("maze_scene") or {}).get("hud") == row["hud"]),
                f"Missing or inconsistent pickup picture at {row['frame']}")
    pickup = witnessed(rows, index, player, battery)
    if board(landed).find("@") != battery or board(landed).find(">") != stairs:
        return result
    require(pickup, "Missing pickup feedback")
    original = order["hud"]
    filled = dict(original, battery=original["battery"] + 5)
    before = cells.replace("f", ".")
    expected_landing = before.replace("@", ".")
    expected_landing = expected_landing[:battery] + "@" + expected_landing[battery+1:]
    if (landed["hud"] != filled or board(wait).replace("f", ".") != before
            or board(landed).replace("f", ".") != expected_landing):
        return result
    result["pickup"] = pickup
    if adjacent(battery, landed["key"]) != stairs:
        return result
    require(pending.get("hud") and board(pending) and arrival.get("hud"), "Missing stair feedback")
    if board(pending).replace("f", ".") != expected_landing:
        return result
    ascent = witnessed(rows, index + 2, battery, stairs)
    next_floor = filled["floor"] + 1
    expected = dict(filled, floor=next_floor, score=next_floor * filled["nutrients"], battery=filled["battery"] - 1)
    transition = arrival.get("floor_transition") or {}
    if arrival["hud"] != expected:
        return result
    require(ascent and transition.get("old_floor") == filled["floor"] and transition.get("new_floor") == next_floor
            and transition.get("first_new_frame") == ascent["first_visible_frame"]
            and transition.get("first_new_sha256") == ascent["first_visible_sha256"], "Unconfirmed floor change")
    result.update(verified=True, ascent=ascent, floor_transition=transition,
                  next_decision=decision(rows, index+4))
    return result


def compare(control, trial, baseline, candidate, diagnostic):
    require(control["notebook"] == PARENT and control["source"] != trial["source"]
            and control["other_cells_sha256"] == trial["other_cells_sha256"], "Unexpected pair of players")
    require(control["settings"] == trial["settings"] and control["opening"] == trial["opening"],
            "Different practice conditions or starting pictures")
    require(diagnostic == (control["settings"]["date"] == DAY), "Use --diagnostic for December 12 only")
    change = next((i for i, (a, b) in enumerate(zip(baseline, candidate))
                   if (a["tool"], a["params"]) != (b["tool"], b["params"])), None)
    picture = next((i for i, (a, b) in enumerate(zip(baseline, candidate))
                    if a["image_sha256"] != b["image_sha256"]), None)
    require(picture is None or change is not None and picture > change, "Pictures differ before matched input ends")
    length = len(baseline) if change is None else change + 1
    for a, b in zip(baseline[:length], candidate[:length]):
        require(a.get("hud") == b.get("hud") and board(a) == board(b)
                and a["image_bytes"] == b["image_bytes"], f"Different camera readings at {a['frame']}")

    first_reply = None
    first_picture = None
    path = None
    if picture is not None:
        first_picture = dict(frame=baseline[picture]["frame"], control=baseline[picture]["image_sha256"],
                             trial=candidate[picture]["image_sha256"])
    if change is None:
        require(control["attempts"] == trial["attempts"], "Same controls and pictures yielded different attempts")
    else:
        first_reply = dict(frame=baseline[change]["frame"], seconds=baseline[change]["seconds"],
                           image_sha256=baseline[change]["image_sha256"], hud=baseline[change].get("hud"),
                           control=baseline[change]["key"], trial=candidate[change]["key"])
        path = route(candidate, change)
        if path["verified"]:
            death = trial["attempts"][0]["depletion"]
            path["first_attempt"] = not death or path["ascent"]["after"]["frame"] < death["frame"]

    first_delta = trial["first"] - control["first"]
    best_delta = trial["best"] - control["best"]
    reasons = []
    if diagnostic:
        original = control["at_2104"]
        require(original["key"] == "ArrowUp" and original.get("step") and original.get("landed") == 261
                and original["player"]["index"] == 291 and original["stairs"]["index"] == 320
                and any(b["index"] == 321 for b in original["batteries"])
                and original["hud"] == dict(battery=7, nutrients=24, floor=16, score=384),
                "The control did not reproduce the recorded low-charge turn")
        if not first_reply or first_reply["frame"] != 2104 or not path.get("first_attempt"):
            reasons.append("The first attempt lacks a verified battery pickup and ascent at the recorded turn.")
        if first_delta <= 0:
            reasons.append(f"First attempt scored {trial['first']} against the control's {control['first']}.")
        if trial["best"] <= 416:
            reasons.append(f"The best trial attempt reached {trial['best']}. The published benchmark is 416.")
    if best_delta < 0 or diagnostic and best_delta == 0:
        reasons.append(f"The trial peaked at {trial['best']} and the control peaked at {control['best']}.")
    if reasons and first_delta > 0 and control["best"] > control["first"]:
        reasons.append(f"The control gained {control['best']-control['first']} on retry. "
                       f"The trial gained {trial['best']-trial['first']} above its first peak.")
    return dict(eligible=True, diagnostic=diagnostic, passed=not reasons, reasons=reasons,
                first_delta=first_delta, best_delta=best_delta, win=best_delta > 0,
                outcome="win" if best_delta > 0 else "loss" if best_delta < 0 else "tie",
                matching_controls=len(baseline) if change is None else change,
                matching_pictures=len(baseline) if picture is None else picture,
                first_changed_reply=first_reply, first_changed_picture=first_picture,
                route=path)


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    single = commands.add_parser("check")
    pair = commands.add_parser("compare")
    for name in ("run", "notebook", "output"):
        single.add_argument(name, type=Path)
    for name in ("control", "trial", "parent_book", "trial_book", "output"):
        pair.add_argument(name, type=Path)
    pair.add_argument("--diagnostic", action="store_true")
    args = parser.parse_args()
    report = dict(eligible=False, passed=False, command=args.command, auditor_sha256=digest(Path(__file__)),
                  helpers_sha256=digest(Path(__file__).with_name("opportunities.py")),
                  kit_evidence="The recorder omits kit hashes. Kit verification is separate.",
                  camera_evidence="Route checks use the recorder's tile and HUD readings with frame hashes. "
                                  "Opening, peak and depletion checks decode the saved JPEGs.",
                  coordinates="Zero-based columns and rows on a 30 by 20 board",
                  distance_model="Shortest walks on the pictured board with flowers held still")
    try:
        if args.command == "check":
            result, _ = check(args.run, args.notebook)
            report.update(result, eligible=True, passed=True)
        else:
            report["control"], baseline = check(args.control, args.parent_book)
            report["trial"], candidate = check(args.trial, args.trial_book)
            report.update(compare(report["control"], report["trial"], baseline, candidate, args.diagnostic))
    except Invalid as error:
        report["reasons"] = [str(error)]
    except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration) as error:
        report["reasons"] = [f"Incomplete or unreadable evidence ({type(error).__name__})"]
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    keys = ("eligible", "passed", "first", "best", "outcome", "first_delta", "best_delta", "reasons")
    print(json.dumps({k: report[k] for k in keys if k in report}))
    if not report["eligible"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
