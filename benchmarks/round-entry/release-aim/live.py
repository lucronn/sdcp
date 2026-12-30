"""Pack or regrade one paired release-aim camera, or the complete two-game panel."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import DELAYS, GAMES, ISSUED, PARENT, REGISTRATION, ROLES, TAP
from capture import arguments, digest, inspect, order, read, save, timeline


def setup(args):
    study = args.rounds / "sampled-history"
    source, sampling = study / "duration.py", study / "sampling.py"
    assert digest(source) == "50580123050a018e5c6e5cc0401fdaf2c6d78b1d8dc54f0834218865dfa95fcf"
    assert digest(sampling) == "6b54c4050661c6a068ed9a9ac0c2eb965f2c2e7db28d75779faf43344ba5fe5d"
    duration = run_path(str(source))
    args.notebook = args.candidate
    _, _, candidate, judge, reader = duration["setup"](args)
    players = dict(parent=judge.identity(args.parent), candidate=candidate)
    assert players["parent"]["notebook"] == PARENT
    return SimpleNamespace(judge=judge, players=players, reader=reader,
                           sample=run_path(str(sampling))["sample"], replay=duration["replay"])


def clock(folder, case, player, ticks):
    """The only allowed gap is the one induced by the registered relay delay."""
    import polars as pl

    run = read(folder / "practice.json")
    details, = read(folder / "gga_run_details.json")["per_game_results"]
    grid, cadence, render = run["decision_grid"], details["cadence_stats"], details["render_stats"]
    assert run["game"] == details["game_id"] == case["game"]
    assert run["practice_date"] == case["date"] and run["practice_seed_salt"] == case["salt"]
    assert run["seed"] == details["seed"] == case["seed"] and render["headless"]
    assert run["notebook_sha256"] == player["notebook"] and run["source_sha256"] == player["modules"]["agent.py"]
    assert run["game_s"] == render["game_s"] == details["elapsed_s"] == case["seconds"] == 60
    assert details["status"] == "ok" and run["wall_capped_s"] is render["wall_capped_s"] is None
    assert run["steps"] == details["steps"] == grid["observed_points"] == cadence["replies"] == len(ticks)
    assert run["last_observation_s"] == 59.8 and grid["first_frame"] == grid["grid_frames"] == 4
    assert grid["last_frame"] == 1196 and details["picture_stats"]["drawn"] == 1200
    missed = 299 - len(ticks)
    gaps = int(missed > 0)
    assert grid["gaps"] == gaps and grid["unobserved_points"] == grid["unobserved_with_timed_reply"] == missed
    assert run["missed_reply_clocks"] == dict(gaps=gaps, measured=gaps, unavailable=0, missed_observations=missed)
    assert cadence["lag"] == ({"1": len(ticks) - 1, str(missed + 1): 1} if missed else {"1": len(ticks)})
    for data, fields in (
        (run, ("refused", "agent_errors", "dropped")),
        (details, ("action_errors", "dropped")),
        (details["picture_stats"], ("late",)),
        (render, ("input_timeouts", "hangs", "observer_failures", "reader_lost")),
        (cadence, ("refused", "replaced", "dropped", "behind", "reloads", "relaunches")),
    ):
        assert not any(data[key] for key in fields), fields
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [run["gateway_row"]] == [
        dict(game_id=case["game"], score=details["normalized_score"])]
    return run, details


def grade(folder, case, player, delay, tools):
    from counter import best
    from regrade import delivery

    ticks = timeline(delay)
    run, official = clock(folder, case, player, ticks)
    returned = ticks[3]
    history = tools.sample([(t, t / 20, None) for t in range(ISSUED + 1, returned - 3)],
                           ISSUED, returned, True) if delay else []
    sampled = [t for t, _ in history]
    prior = active = None
    wires, pictures, actions, times = sha256(), {}, {}, []
    # Missing observations break adjacency. Keep actual frame numbers for score witnesses.
    readings = [(None, None)] * ticks[-1]
    judge = tools.judge
    total_bytes = 0
    stream = judge.camera(folder, len(ticks), judge.serialize)
    for tick, (row, wire, obs, _, _) in zip(ticks, stream, strict=True):
        info = obs["info"]
        assert row["frame"] == obs["frame"] == tick and obs["elapsed_s"] == tick / 20
        assert info["remaining_s"] == round(60 - tick / 20, 1)
        assert info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
        assert [info["width"], info["height"]] == case["viewport"]
        assert not {"genre", "title", "game", "game_id"}.intersection(info)
        assert all(info[key] == case["registry"][key] for key in ("description", "controls"))
        assert [t for t, _ in obs["frames"]] == [t / 20 for t in range(tick - 3, tick + 1)]
        assert [t for t, _ in obs["history"]] == (sampled if tick == returned else [])
        assert obs["image"] == obs["frames"][-1][1] and row["image_bytes"] == len(obs["image"])
        assert 0 <= row["relay_ms"] < 200
        times.append(row["relay_ms"])
        total_bytes += len(obs["image"])
        receipt = obs["last_action"]
        if tick == returned and delay:
            gap, = run["decision_grid"]["gap_receipts"]
            assert gap["issued_frame"] == ISSUED and gap["next_frame"] == returned
            assert all(gap[k] == receipt[k] for k in ("run_frame", "received_frame", "wall_latency_s"))
            assert receipt["tool"] == "press_key" and receipt["ok"] is True and receipt["frame"] == returned
            assert ISSUED <= receipt["run_frame"] <= receipt["received_frame"] < returned
            assert receipt["received_frame"] >= returned - 4
            assert not any(receipt.get(k) for k in ("refused", "replaced", "error", "dropped", "notice"))
        else:
            judge.receipt(obs, prior)
        if tick == returned:
            first_shot = receipt
            assert delay <= receipt["wall_latency_s"] * 1000 < (returned - ISSUED) * 50
        active = delivery(obs, prior, active)
        tool, params = row["tool"], row["params"]
        assert judge.validate(tool, params, *case["viewport"]) == params
        assert tool == "skip" or (tool == "press_key" and params["key"] == "Space" and active is None)
        if tick in (4, ISSUED):
            assert (tool, params) == TAP
        actions[tick] = [tool, params]
        for t, image in (*obs["history"], *obs["frames"]):
            frame = round(t * 20)
            assert frame not in pictures
            pictures[frame] = sha256(image).hexdigest()
            readings[frame - 1] = judge.read_score(image)
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        prior = row
    assert run["frame_hashes"] == dict(frames=len(ticks), jpeg_bytes=total_bytes)
    calls = Counter(tool for tool, _ in actions.values())
    assert calls["skip"] == official["cadence_stats"]["skipped"]
    missing = sorted(set(range(1, ticks[-1] + 1)) - pictures.keys())
    assert len(pictures) == 4 * len(ticks) + len(sampled)
    scores = {}
    for seconds in (30, 60):
        score = best(readings[:seconds * 20 - 4])
        score["unread"] -= len(missing)
        assert score["points"] == 0 or score["frame"] > 8
        frame = score["frame"]
        scores[str(seconds)] = dict(**score, confirmed_s=frame / 20,
                                    jpegs=[pictures[frame - 1], pictures[frame]])
    holds = Counter(p.get("hold_ms", 100) for tool, p in actions.values() if tool == "press_key")
    card = dict(notebook=player["notebook"], seed=case["seed"], browser=official["render_stats"]["browser"],
                steps=len(ticks), receipts=len(ticks) - 1, pictures=len(pictures), distinct=len(set(pictures.values())),
                first_shot=first_shot, history=[round(t * 20) for t in sampled], missing=missing,
                calls=dict(calls), holds_ms={str(k): v for k, v in sorted(holds.items())}, scores=scores,
                relay_ms=dict(maximum=max(times), p95=sorted(times)[(95 * len(ticks) - 1) // 100]),
                ordered_requests=wires.hexdigest(), evidence={k: digest(folder / k) for k in judge.board["FILES"]})
    return card, pictures, actions


def comparison(before, after):
    left, original, old = before
    right, fresh, new = after
    assert left["browser"] == right["browser"] and left["seed"] == right["seed"]
    assert old.keys() == new.keys() and original.keys() == fresh.keys()
    def physical(action):
        tool, params = action
        return (tool, params.get("hold_ms", 100)) if tool == "press_key" else (tool, None)

    difference = next((f for f in old if physical(old[f]) != physical(new[f])), None)
    boundary = next((f for f in old if difference and f > difference), None)
    common = [f for f in original if not boundary or f <= boundary]
    assert all(original[f] == fresh[f] for f in common), "Pictures changed before different input"
    first_image = next((f for f in original if original[f] != fresh[f]), None)
    if difference is None:
        assert left["scores"] == right["scores"]
    return dict(first_difference=difference, first_delivery=boundary, matched_pictures=len(common),
                first_different_picture=first_image, parent=old.get(difference), candidate=new.get(difference))


def raw_pair(args, game, delay, tools):
    scratch = args.episodes / "scratch" / game / str(delay)
    roles = order(game, delay)
    assert read(scratch / "inputs.json") == dict(game=game, delay_ms=delay, order=roles, parent=PARENT,
                                                candidate=args.pin, registration=REGISTRATION)
    folders, failures = {}, []
    for role in roles:
        root = scratch / role
        row = read(root / "valid.json")
        for attempt in range(1, row["attempt"]):
            failure = read(root / f"{attempt}.failed.json")
            assert failure["role"] == role and failure["attempt"] == attempt
            failures.append(failure)
        folder = root / str(row["attempt"])
        assert row == dict(attempt=row["attempt"], **inspect(folder, delay))
        tools.judge.installed(folder / "notebook", tools.players[role])
        folders[role] = folder
    return folders, failures


def verify_arm(args, tools, game, delay, role, folder, installed):
    player = tools.players[role]
    result = grade(folder, args.cases[game], player, delay, tools)
    card, _, actions = result
    replay = SimpleNamespace(benchmarks=args.benchmarks, source=args.source, kit=args.kit,
                             notebook=getattr(args, role), pin=player["notebook"])
    card["replay"] = tools.replay(replay, tools.judge, folder, card, player, installed, list(actions))
    return result


def verify_pair(args, game, delay, tools):
    output = args.episodes / game / str(delay)
    target, report = output / "pictures.tar.xz", output / "capture.json"
    packing = args.mode == "pack"
    if packing:
        output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output if packing else None) as tmp:
        root = Path(tmp)
        if packing:
            folders, failures = raw_pair(args, game, delay, tools)
            archive = root / "pictures.tar.xz"
            meta = tools.reader.pack(folders, archive)
        else:
            previous = read(report)
            archive, failures, meta = target, previous["invalid"], previous["archive"]
        assert meta["sha256"] == digest(archive) and meta["bytes"] == archive.stat().st_size
        assert meta["roles"] == len(ROLES)
        assert tools.reader.restore(archive, ROLES, root / "cameras") == meta["pictures"]
        arms = {role: verify_arm(args, tools, game, delay, role, root / "cameras" / role, root / role)
                for role in ROLES}
        players = {role: result[0] for role, result in arms.items()}
        delta = players["candidate"]["scores"]["60"]["points"] - players["parent"]["scores"]["60"]["points"]
        case = args.cases[game]
        card = dict(game=game, seconds=case["seconds"], seed=case["seed"], registration=REGISTRATION,
                    order=order(game, delay), delay_ms=delay, issued=ISSUED, delivery=timeline(delay)[3],
                    players=players, archive=meta, invalid=failures, delta=delta,
                    comparison=comparison(arms["parent"], arms["candidate"]))
        if packing:
            if target.exists():
                assert digest(target) == meta["sha256"], "Different original camera"
            else:
                target.hardlink_to(archive)
            save(report, card)
        else:
            assert card == previous, report
    return card


def summary(args):
    """Aggregate completed pair reports. The check command regenerates every report from the cameras."""
    winners = {name: 0 for name in GAMES}
    pairs, totals = [], Counter()
    players = dict(parent=PARENT, candidate=args.pin)
    for game in GAMES:
        for delay in DELAYS:
            root = args.episodes / game / str(delay)
            report = root / "capture.json"
            card = read(report)
            assert (card["game"], card["delay_ms"], card["order"]) == (game, delay, order(game, delay))
            assert card["registration"] == REGISTRATION and card["seed"] == args.cases[game]["seed"]
            assert digest(root / "pictures.tar.xz") == card["archive"]["sha256"]
            points = {}
            for role, pin in players.items():
                player = card["players"][role]
                assert player["notebook"] == player["replay"]["notebook"] == pin
                assert player["steps"] == player["replay"]["matching"] == len(timeline(delay))
                assert player["receipts"] == player["steps"] - 1
                assert player["first_shot"]["frame"] == card["delivery"] == timeline(delay)[3]
                points[role] = player["scores"]["60"]["points"]
                totals.update({k: player[k] for k in ("steps", "receipts", "pictures")})
                totals["replayed"] += player["replay"]["matching"]
            delta = points["candidate"] - points["parent"]
            assert delta == card["delta"]
            winners[game] += int(delta > 0)
            totals["wins"] += int(delta > 0)
            totals["ties"] += int(delta == 0)
            totals["losses"] += int(delta < 0)
            totals["invalid_attempts"] += len(card["invalid"])
            totals["attempts_with_input_errors"] += sum(
                any(failure.get("clock", {}).get(k) for k in ("refused", "agent_errors", "dropped"))
                for failure in card["invalid"])
            pairs.append(dict(game=game, delay_ms=delay, delivery=card["delivery"], points=points, delta=delta,
                              capture=digest(report), archive=card["archive"]["sha256"]))
    ordinary = [row for row in pairs if not row["delay_ms"]]
    delayed = [row for row in pairs if row["delay_ms"]]
    passed = (totals["wins"] >= 6 and totals["losses"] <= 2 and min(winners.values()) >= 2
              and all(row["delta"] >= 0 for row in ordinary))
    result = dict(players=players, registration=REGISTRATION, totals=dict(totals), wins_by_game=winners,
                  ordinary=ordinary, delayed=delayed, score_target_met=passed,
                  panel_passed=passed and totals["attempts_with_input_errors"] == 0)
    path = args.episodes / "summary.json"
    if args.mode == "check":
        assert read(path) == result, path
    else:
        save(path, result)
    return result


def main(args):
    assert args.pin != PARENT, "A panel requires two distinct notebooks"
    if args.mode != "summary":
        tools = setup(args)
        if args.game:
            return verify_pair(args, args.game, args.delay, tools)
        for game in GAMES:
            for delay in DELAYS:
                print("Verifying", game, delay, file=sys.stderr, flush=True)
                verify_pair(args, game, delay, tools)
    return summary(args)


if __name__ == "__main__":
    print(json.dumps(main(arguments(live=True)), indent=2, allow_nan=False))
