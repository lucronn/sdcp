"""Grade both players on the same four offline boards, including idle or stalled runs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


READERS = {
    "reveal-time/compare.py": "c686c59243d32486c89aeb96b8f890507c7e44a81f6f56623303f92cc79820ca",
    "board-starts/replay.py": "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
    "board-starts/discs.py": "ca055ad0eddea2201252cf02c7c4edd9ee0d3d582e543fa0f6856f0bf78a93df",
    "disc-placement/assess.py": "eed4acab628ea96e46c488a14a3d6dd457de25286538292b6be93c15df252a2e",
    "four-in-a-row/review.py": "ba5f317cd161b4f9911d637dd2f9e8af096092913c5fa4d703f94a086744a1a8",
    "four-in-a-row/judge-cameras.json": "19ba5a2feddb28ca5dfa5fb109a3cf763331264e1b8d8e513a10d62c0382f56b",
    "crate-pushing/score.py": "1755e15f53c6fe5396dbbf39a74a7b377aa471e358b58967c1f8b94526d5bd59",
    "crate-pushing/win-glyph.png": "d8b4458f8027a73d2528dc0f7e9ae93ba6c3a4a43f8c308fe1241da36e8f79c0",
    "pictured-minefield/pennant-portability/linux/f/trial/finish.jpg":
        "eec244bf487a963732894578f8976c280f5f2e4f0fc985a330cc9ea2f9913523",
    "pictured-minefield/pennant/linux/i/release/finish.jpg":
        "d4d197f727898ea4216b2ffb53850f46882e7b7ce3853aabd6eaa610e795b392",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def readers(benchmarks):
    for name, pin in READERS.items():
        require(sha256((benchmarks / name).read_bytes()).hexdigest() == pin, "Changed reader " + name)
    reveal = run_path(str(benchmarks / "reveal-time/compare.py"))
    # Also checks the original wire reader, SDK clock checks and minefield references.
    starts, turns, grid = reveal["readers"](benchmarks)
    return starts, turns, grid, reveal


def target(name, result):
    if name == "walk":
        return bool(result["win"] and result["win"]["parked"] == result["crates"] == 7)
    if name == "columns":
        return result["verified"] >= 4
    if name == "field":
        return result["verified"] > 0 and result["revealed"] >= 60
    return result["terminal"] and result["win"]


def warehouse_at_deadline(reader, folder, benchmarks):
    """Check the whole clock but give no credit for an unconfirmed last movement."""
    try:
        return reader.score("walk", folder, benchmarks)
    except ValueError as error:
        if str(error) != "Missing confirmation of last movement":
            raise

    rows, images = reader.recording(folder)
    ref = run_path(str(benchmarks / "crate-pushing/score.py"))
    last = len(images)
    outcome = dict(actions=[], passed=False)
    prefix = {t: key for t, key in images.items() if t < last}
    reader.warehouse(ref, folder, rows, prefix, outcome)
    require(outcome["first_board"] and not outcome["win"], "Unverified final result")

    def photograph(key):
        return ref["photograph"](folder / "pictures" / (key + ".jpg"), key)

    before, after = (photograph(images[t]) for t in (last - 1, last))
    require(not before.get("won") and not after.get("won") and after["gold"], "Possible winning push")
    require(len(before["green"]) == len(after["green"]) and
            len(after["green"]) + len(after["gold"]) == outcome["crates"],
            "Unconfirmed change in parked crates")

    # The independent checker validates crate displacement and matches the key in order.
    offset = outcome["first_board"] - 1
    camera = {tick - offset: key for tick, key in images.items() if tick > offset}
    turns = [dict(row, frame=row["frame"] - offset,
                  previous=dict(row["previous"], run_frame=row["previous"]["run_frame"] - offset))
             for row in rows if row["frame"] > offset]
    full = ref["reconcile_keys"](turns, camera, photograph, None)
    change = Counter(full["visual_changes"])
    change.subtract(outcome["controls"]["visual_changes"])
    require(full["matched"] == outcome["verified"] + 1 and
            full["uniquely_attributed"] == full["matched"] and
            change.total() == 1 and all(count >= 0 for count in change.values()), "Unresolved last movement")
    kind, = change.elements()
    outcome["unconfirmed"] = dict(frame=last, image=images[last], kind=kind,
                                  parked=len(after["green"]), full_audit=full)
    return outcome


def verify(folder, name, case, notebook, benchmarks, starts, turns, grid, reveal):
    from gga.protocol import validate

    game, official = starts["clock"](folder, case, notebook)
    steps = game["steps"]
    rows, images, clicks, starts_at = [], {}, [], []
    calls, wires = Counter(), sha256()
    for tick, (row, context, packet, _, _) in zip(range(4, 4 * steps + 1, 4), turns(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"] and info["fps"] == 20
                and info["grid_frames"] == 4 and not {"title", "game_id", "genre"}.intersection(info)
                and all(info[k] == case[k] for k in ("controls", "description")), "Unmatched rules")
        require(packet["frame"] == tick and packet["elapsed_s"] == tick / 20
                and [t for t, _ in packet["frames"]] == [f / 20 for f in range(tick - 3, tick + 1)]
                and packet["frames"][-1][1] == packet["image"] and row["image_bytes"] == len(packet["image"])
                and 0 <= row["relay_ms"] < 200, f"Incomplete or late request at {tick}")
        starts["receipt"](packet, rows[-1] if rows else None)
        if rows and rows[-1]["tool"] == "click":
            point = rows[-1]["params"]
            require(packet["held"]["pointer"] == [point["x"], point["y"]], "Click position differs")
        tool, params = row["tool"], row["params"]
        require(validate(tool, params, *case["viewport"]) == params, "Invalid organizer response")
        if tool == "press_key":
            require(params == {"key": row["key"]}, "Key differs")
            if row["key"] == case["key"]:
                starts_at.append(tick)
            else:
                require(name == "walk" and row["key"] in starts["outcomes"].ARROWS, "Unexpected move")
        elif tool == "click":
            require(name != "walk" and params.get("button", "left") == "left", "Unexpected click")
            clicks.append(row)
        else:
            require(tool == "skip" and not params, "Unexpected action")
        for seconds, data in packet["frames"]:
            images[round(seconds * 20)] = sha256(data).hexdigest()
        wires.update(bytes.fromhex(context["wire_sha256"]))
        calls[tool] += 1
        rows.append(row)
    require(calls["skip"] == official["cadence_stats"]["skipped"] and not any(game["missed_reply_clocks"].values())
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=sum(r["image_bytes"] for r in rows)),
            "Inconsistent reply totals")
    card = dict(notebook=notebook, agent=game["source_sha256"], seed=case["seed"], steps=steps,
                pictures=len(images), unique=len(set(images.values())), first=images[1], receipts=steps - 1,
                browser=official["render_stats"]["browser"], longest_ms=max(r["relay_ms"] for r in rows),
                calls=dict(calls), gateway=game["gateway_row"], ordered_requests=wires.hexdigest(),
                evidence={k: starts["digest"](folder / k) for k in starts["FILES"]},
                start=None, applied=None, first_move=None, outcome=None, target_met=False)
    if not starts_at:
        require(card["unique"] == 1 and calls["skip"] == steps, "Unexplained play without a start")
        return card
    require(len(starts_at) == 1 and starts_at[0] < steps * 4, "Missing unique acknowledged start")
    start = starts_at[0]
    applied = rows[start // 4]["previous"]["run_frame"]
    require(all(images[f] == images[1] for f in range(1, applied + 1)), "Title changed before start")
    first = next((r["frame"] for r in rows if r["tool"] != "skip" and r["frame"] != start), None)
    if name == "walk":
        result = warehouse_at_deadline(starts["outcomes"], folder, benchmarks)
    elif name == "field" and clicks:
        result = reveal["pictures"](folder, rows, images, clicks, starts, grid)
    else:
        reader = starts["outcomes"] if name == "field" else starts["discs"]
        result = reader.score(name, folder, benchmarks)
    require(result["first_board"] and applied < result["first_board"]
            and (first is None or result["first_board"] <= first)
            and result["opening"] != images[1], "Board never appeared or input preceded board")
    card.update(start=start, applied=applied, first_move=first, outcome=result, target_met=target(name, result))
    return card


def compare(lab, benchmarks, kit):
    require(__debug__, "Public readers require assertions")
    driver = run_path(str(Path(__file__).with_name("play.py")))
    plan, runner = driver["check"](lab, benchmarks)
    sys.path.insert(0, str(kit.resolve()))
    tools = readers(benchmarks)
    games = {}
    for name, case in plan["cases"].items():
        pair = {}
        for role, notebook in plan["notebooks"].items():
            folder = lab / "pairs" / f"{name}-{role}"
            pair[role] = verify(folder, name, case, notebook, benchmarks, *tools)
        before, after = pair["parent"], pair["trial"]
        require(all(before[k] == after[k] for k in ("first", "steps", "seed", "browser")), "Different starts")
        if before["outcome"] and after["outcome"]:
            require(before["outcome"]["opening"] == after["outcome"]["opening"], "Different initial board")
        games[name] = pair
        print(name, before["target_met"], after["target_met"], flush=True)
    for role in plan["notebooks"]:
        require(len({pair[role]["agent"] for pair in games.values()}) == 1, "Player changed between games")
    totals = {role: sum(pair[role]["target_met"] for pair in games.values()) for role in plan["notebooks"]}
    gained = [name for name, pair in games.items() if pair["trial"]["target_met"] and not pair["parent"]["target_met"]]
    return dict(freeze_sha256=runner["digest"](lab / "freeze.json"), games=games, achieved=totals,
                gained=gained, passed=totals["trial"] >= 3 and len(gained) >= 2)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    report = compare(args.lab, args.benchmarks, args.kit)
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2, allow_nan=False), file=stream)
    sys.exit(0 if report["passed"] else 1)
