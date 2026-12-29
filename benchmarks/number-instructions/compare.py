"""Grade photographed permutations and merges after authenticating the paired organizer streams."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image


driver = run_path(str(Path(__file__).with_name("play.py")))
read, digest = driver["read"], driver["digest"]
PROTOCOL = "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"


def readers(benchmarks, kit, reader):
    assert digest(kit / "gga/protocol.py") == PROTOCOL
    assert digest(reader / "agent.py") == driver["READER"]
    sys.path[:0] = [str(kit), str(reader)]
    from gga.protocol import validate
    from kaggle_evaluation.core.relay import Client

    board = run_path(str(benchmarks / "board-starts/compare.py"))
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    tiles = benchmarks / "numbered-tiles"
    sys.path.insert(0, str(tiles / "line-clicks/qualification"))
    slide = run_path(str(tiles / "line-clicks/qualification/score.py"))
    decode = run_path(str(tiles / "portable-digits/browser-regular/original_fixture.py"))["decode"]
    merge = run_path(str(benchmarks / "animated-number-merge/check.py"))
    settled = run_path(str(benchmarks / "settled-slides/judge.py"))
    panel = run_path(str(benchmarks / "animated-number-merge/score.py"))
    return dict(board=board, camera=partial(camera, serialize=partial(Client.serialize_request, None)),
                validate=validate, slide=slide, decode=decode, merge=merge, settled=settled,
                panel=panel, models=panel["templates"](), reader=reader)


def fifteen(folder, name, case, glyphs, tools):
    judge = tools["slide"]
    # Supply the current registration to the established move-and-receipt checker.
    judge["ROOMS"][name] = (4, case["shuffle"], case["mode"], case["controls"])
    judge["FIXTURE"]["GOAL"] = case["description"]
    result, moves, _ = judge["episode"](folder, name, glyphs, tools["decode"])
    assert not result["missing"] and not result["faults"], result
    won = result["won_s"]
    assert (result["final"] == [*range(1, 16), 0]) == (won is not None)
    result.update(count=int(won is not None), target=case["target"], moves=moves,
                  events=[] if won is None else [dict(frame=round(won * 20), count=1)])
    return result


def numbers(folder, case, tools):
    # The same archived decoder reads both players' JPEGs, independently of their decisions.
    merge, settled = tools["merge"], tools["settled"]
    rows = merge["read_pictures"](folder, tools["reader"])
    hashes, bad = settled["camera"](folder, rows, merge["confirmed"])
    assert not bad
    attempts = settled["reconcile"](folder, rows, hashes, bad, merge)
    events, points = [], 0
    for attempt in attempts:
        if attempt["outcome"] == "verified":
            points += attempt["gain"]
            tick = max(attempt["after_frame"], attempt["corroborated"])
            events.append(dict(frame=tick, count=len(events) + 1, points=points))
    # Printed score and best must agree. Neither counter supplies credit for a shift.
    readings = []
    for row in rows:
        with Image.open(folder / "pictures" / (row["image_sha256"] + ".jpg")) as image:
            assert image.size == (840, 850)
            value = tools["panel"]["reading"](image.crop((0, 86, 840, 145)), tools["models"])
        if value is not None and (not readings or value != readings[-1]["score"]):
            assert not readings or value > readings[-1]["score"]
            readings.append(dict(frame=row["frame"], score=value))
    return dict(count=len(events), target=case["target"], events=events, attempts=attempts,
                verified_merge_points=points, score_readings=readings,
                last_agreeing_score=readings[-1]["score"] if readings else None)


def verify(folder, name, case, notebook, glyphs, tools):
    board = tools["board"]
    practice, official = board["clock"](folder, case, notebook)
    steps = practice["steps"]
    rows, images = [], []
    calls, wires = Counter(), sha256()
    camera = tools["camera"](folder, steps)
    for tick, (row, context, packet, _, _) in zip(range(4, 600, 4), camera, strict=True):
        info = packet["info"]
        assert info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
        assert [info["width"], info["height"]] == case["viewport"]
        assert not {"title", "genre", "game_id"}.intersection(info)
        assert all(info[key] == case[key] for key in ("controls", "description"))
        assert info["remaining_s"] == round(30 - tick / 20, 1)
        assert packet["frame"] == tick and packet["elapsed_s"] == tick / 20
        assert [t for t, _ in packet["frames"]] == [n / 20 for n in range(tick - 3, tick + 1)]
        assert packet["frames"][-1][1] == packet["image"] and len(packet["image"]) == row["image_bytes"]
        assert 0 <= row["relay_ms"] < 200
        previous = rows[-1] if rows else None
        board["receipt"](packet, previous)
        if previous and previous["tool"] == "click":
            assert packet["held"]["pointer"] == [previous["params"][k] for k in ("x", "y")]
        tool, params = row["tool"], row["params"]
        assert tools["validate"](tool, params, *case["viewport"]) == params
        assert row["key"] == params.get("key")
        if tool != "skip":
            if name == "line":
                assert tool == "click" and params.get("button", "left") == "left"
            else:
                keys = tools["settled"]["KEYS"] if name == "numbers" else tools["slide"]["ARROWS"]["DIRECTIONS"]
                assert tool == "press_key" and row["key"] in keys
        calls[tool] += 1
        images.extend(sha256(data).hexdigest() for _, data in packet["frames"])
        wires.update(bytes.fromhex(context["wire_sha256"]))
        rows.append(row)
    assert calls["skip"] == official["cadence_stats"]["skipped"] and not any(practice["missed_reply_clocks"].values())
    assert practice["frame_hashes"] == dict(frames=steps, jpeg_bytes=sum(row["image_bytes"] for row in rows))
    outcome = numbers(folder, case, tools) if name == "numbers" else fifteen(folder, name, case, glyphs, tools)
    active = [r["frame"] for r in rows if r["tool"] != "skip"]
    start = active[0] if active else None
    applied = rows[start // 4]["previous"]["run_frame"] if start and start < steps * 4 else None
    card = dict(notebook=notebook, agent=practice["source_sha256"], seed=case["seed"], steps=steps,
                pictures=len(images), unique=len(set(images)), first=images[0], receipts=steps - 1,
                browser=official["render_stats"]["browser"], longest_ms=max(r["relay_ms"] for r in rows),
                calls=dict(calls), gateway=practice["gateway_row"], ordered_requests=wires.hexdigest(),
                evidence={key: digest(folder / key) for key in board["FILES"]}, start=start, applied=applied,
                first_move=start, outcome=outcome, target_met=met(name, outcome))
    return card, images, [(row["tool"], row["params"]) for row in rows]


def met(name, outcome):
    if name == "numbers":
        return outcome["count"] >= 10 and outcome["verified_merge_points"] > 0 and (outcome["last_agreeing_score"] or 0) > 0
    return outcome["won_s"] is not None


def decision(plan, games, matching):
    assert games.keys() == matching.keys() == plan["cases"].keys()
    improved = []
    for name, pair in games.items():
        assert pair.keys() == plan["notebooks"].keys()
        for role, card in pair.items():
            assert card["notebook"] == plan["notebooks"][role] and card["seed"] == plan["cases"][name]["seed"]
            assert card["target_met"] == met(name, card["outcome"])
            assert card["outcome"]["target"] == plan["cases"][name]["target"]
        match = matching[name]
        through = match["first_different_action"] or pair["parent"]["pictures"]
        assert match["matched_through_change"] == (match["matching_prefix"] >= through)
        before, after = pair["parent"]["outcome"], pair["trial"]["outcome"]
        better = after["count"] > before["count"]
        if name == "numbers":
            better = better and after["verified_merge_points"] > before["verified_merge_points"]
        if better:
            improved.append(name)
    roles = plan["notebooks"]
    for role in roles:
        assert len({cards[role]["agent"] for cards in games.values()}) == 1
    totals = {key: sum(card[key] for pair in games.values() for card in pair.values())
              for key in ("steps", "pictures", "receipts")}
    assert totals == dict(steps=894, pictures=3576, receipts=888)
    achieved = {role: sum(pair[role]["target_met"] for pair in games.values()) for role in roles}
    equal = all(match["matched_through_change"] for match in matching.values())
    return dict(achieved=achieved, improved=improved, totals=totals,
                passed=equal and achieved["trial"] == 3 and len(improved) == 3)


def checked(lab, benchmarks):
    plan = driver["check"](lab, benchmarks)
    score = read(lab / "comparison.json")
    assert digest(lab / "browser-freeze.json") == score["freeze_sha256"]
    assert score["grader"] == plan["judge"] and score["protocol"] == PROTOCOL
    result = decision(plan, score["games"], score["matching"])
    assert all(score[k] == v for k, v in result.items())
    return plan, score


def measure(lab, benchmarks, kit, reader):
    plan = driver["check"](lab, benchmarks)
    tools = readers(benchmarks, kit, reader)
    pair = run_path(str(benchmarks / "combined-briefs/compare.py"))["pair"]
    games, matching = {}, {}
    for name in plan["cases"]:
        games[name], matching[name] = pair(lab, dict(plan, digits=plan["glyphs"]), name, tools, verify)
    return dict(games=games, matching=matching, **decision(plan, games, matching),
                freeze_sha256=digest(lab / "browser-freeze.json"), grader=plan["judge"], protocol=PROTOCOL,
                original_grader=plan["readers"]["combined-briefs/compare.py"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    cli.add_argument("--reader", type=Path, help="Pinned bar-redraw trial/installed directory")
    args = cli.parse_args()
    if not __debug__:
        cli.error("The camera readers require assertions")
    reader = args.reader.resolve() if args.reader else args.kit.parents[2] / "trial/installed"
    report = measure(args.lab, args.benchmarks, args.kit, reader)
    driver["save"](args.output, report)
    print(report["totals"], report["achieved"], report["improved"])
    raise SystemExit(0 if report["passed"] else 1)
