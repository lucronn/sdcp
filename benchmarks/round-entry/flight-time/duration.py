"""Verify the ordinary ten-minute cameras and one late first shot, then apply the selection rule."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory


live = run_path(str(Path(__file__).with_name("live.py")))
capture = live["capture"]
ROLES, OLD, GAMES, LATE = (capture[k] for k in ("ROLES", "OLD", "GAMES", "LATE"))
read, digest, ticks = (capture[k] for k in ("read", "digest", "ticks"))
CONDITIONS = (("mortar", 0), ("throwm", 0), ("mortar", LATE))


def delayed(folder, case, player, delay, tools):
    """Check the sparse timeline independently of the ordinary clock, which requires zero gaps."""
    import polars as pl
    from counter import best
    from regrade import delivery

    seconds = case["seconds"]
    frames = ticks(seconds, delay)
    returned = frames[3]
    missed = delay // 200
    run = read(folder / "practice.json")
    details, = read(folder / "gga_run_details.json")["per_game_results"]
    grid, cadence, render = run["decision_grid"], details["cadence_stats"], details["render_stats"]
    assert run["game"] == details["game_id"] == case["game"]
    assert run["practice_date"] == case["date"] and run["practice_seed_salt"] == case["salt"]
    assert run["seed"] == details["seed"] == case["seed"] and render["headless"]
    assert run["notebook_sha256"] == player["notebook"] and run["source_sha256"] == player["modules"]["agent.py"]
    assert run["game_s"] == render["game_s"] == details["elapsed_s"] == seconds
    assert details["status"] == "ok" and run["wall_capped_s"] is render["wall_capped_s"] is None
    assert run["steps"] == details["steps"] == grid["observed_points"] == cadence["replies"] == len(frames)
    assert run["last_observation_s"] == seconds - .2 and grid["first_frame"] == grid["grid_frames"] == 4
    assert grid["last_frame"] == frames[-1] and details["picture_stats"]["drawn"] == 20 * seconds
    assert grid["gaps"] == 1 and grid["unobserved_points"] == grid["unobserved_with_timed_reply"] == missed
    assert run["missed_reply_clocks"] == dict(gaps=1, measured=1, unavailable=0, missed_observations=missed)
    assert cadence["lag"] == {"1": len(frames) - 1, str(missed + 1): 1}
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
    history = tools.sample([(t, t / 20, None) for t in range(13, returned - 3)], 12, returned, True)
    sampled = [t for t, _ in history]
    judge = tools.judge
    prior = active = None
    wires, pictures, actions, times = sha256(), {}, {}, []
    total_bytes = 0
    # Preserve holes so that scores across a dropped picture cannot count as adjacent.
    readings = [(None, None)] * frames[-1]
    stream = judge.camera(folder, len(frames), judge.serialize)
    for tick, (row, wire, obs, _, _) in zip(frames, stream, strict=True):
        info = obs["info"]
        assert row["frame"] == obs["frame"] == tick and obs["elapsed_s"] == tick / 20
        assert info["remaining_s"] == round(seconds - tick / 20, 1)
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
        if tick == returned:
            first_shot = obs["last_action"]
            gap, = grid["gap_receipts"]
            assert gap["issued_frame"] == 12 and gap["next_frame"] == returned
            assert all(gap[k] == first_shot[k] for k in ("run_frame", "received_frame", "wall_latency_s"))
            assert first_shot["tool"] == "press_key" and first_shot["ok"] is True and first_shot["frame"] == returned
            assert 12 <= first_shot["run_frame"] <= first_shot["received_frame"] < returned
            assert first_shot["received_frame"] >= returned - 4
            assert delay <= first_shot["wall_latency_s"] * 1000 < (returned - 12) * 50
            assert not any(first_shot.get(k) for k in ("refused", "replaced", "error", "dropped", "notice"))
        else:
            judge.receipt(obs, prior)
        active = delivery(obs, prior, active)
        tool, params = row["tool"], row["params"]
        assert judge.validate(tool, params, *case["viewport"]) == params
        assert tool == "skip" or (tool == "press_key" and params["key"] == "Space" and active is None)
        if tick in (4, 12):
            assert (tool, params) == tools.prior["TAP"]
        actions[tick] = [tool, params]
        for t, image in (*obs["history"], *obs["frames"]):
            frame = round(t * 20)
            assert frame not in pictures
            pictures[frame] = sha256(image).hexdigest()
            readings[frame - 1] = judge.read_score(image)
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        prior = row
    assert run["frame_hashes"] == dict(frames=len(frames), jpeg_bytes=total_bytes)
    calls = Counter(tool for tool, _ in actions.values())
    assert calls["skip"] == cadence["skipped"] and len(pictures) == 4 * len(frames) + len(sampled)
    missing = sorted(set(range(1, frames[-1] + 1)) - pictures.keys())
    scores = {}
    for horizon in (30, seconds):
        score = best(readings[:horizon * 20 - 4])
        score["unread"] -= len(missing)
        assert score["points"] == 0 or score["frame"] > 8
        scores[str(horizon)] = score
    card = dict(notebook=player["notebook"], seed=case["seed"], browser=render["browser"],
                steps=len(frames), receipts=len(frames) - 1, pictures=len(pictures), distinct=len(set(pictures.values())),
                first_shot=first_shot, history=[round(t * 20) for t in sampled], missing=missing,
                calls=dict(calls), scores=scores, relay_ms=dict(maximum=max(times), p95=sorted(times)[(95 * len(times) - 1) // 100]),
                ordered_requests=wires.hexdigest(), evidence={k: digest(folder / k) for k in judge.board["FILES"]})
    return card, pictures, readings


def reference(args, game, role):
    actor = OLD.get(role, "candidate")
    study = args.study / "ten-minutes"
    pin = read(study / "verified.json", capture["LONG"])[game][actor]
    report = read(study / game / f"{actor}.json", pin["report"])
    assert report["game"] == game and report["role"] == actor and report["seconds"] == 600
    assert report["card"]["notebook"] == pin["notebook"] == args.pins["r44" if actor == "parent" else "r45"]
    if args.fresh_prior:
        path = args.prior / game / f"{actor}.json"
        local_pin = digest(path)
        local = read(path, local_pin)
        card = local["card"]
        # Receipt timings change the wire bytes. Pin every picture and reply across runs,
        # then let verify() check the fresh wire and all evidence hashes against its own camera.
        assert card["evidence"]["pictures.json"] == report["card"]["evidence"]["pictures.json"], path
        expected = dict(report["card"], relay_ms=card["relay_ms"], evidence=card["evidence"],
                        ordered_requests=card["ordered_requests"])
        replay = dict(report["replay"], ordered_requests=card["ordered_requests"])
        assert local == dict(report, card=expected, replay=replay), path
        report = local
        pin = dict(pin, report=local_pin, requests=card["ordered_requests"])
    return args.prior / game / actor, report, pin


def verify(args, tools, game, delay, role):
    from counter import best

    case = dict(args.cases[game], seconds=600)
    output = args.output / "ten-minutes" / game / str(delay) / role
    packing = args.mode == "pack"
    if packing:
        output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output if packing else None) as tmp:
        root = Path(tmp)
        reference_pin = None
        if capture["new_camera"](game, 600, delay, role):
            folder, archive, invalid = live["fresh"](args, tools, root, output, 600, delay, role)
            source = role
        else:
            folder, original, reference_pin = reference(args, game, role)
            source = "r45" if role == "r46" else role
            tools.judge.installed(folder / "notebook", tools.players[source])
            archive, invalid = None, []
        player = tools.players[source]
        frames = ticks(600, delay)
        if delay:
            card, pictures, readings = delayed(folder, case, player, delay, tools)
        else:
            card, views, _ = tools.judge.measure(folder, case, source, player)
            pictures = dict(enumerate(views, 1))
            readings = [tools.judge.read_score((folder / "pictures" / (key + ".jpg")).read_bytes()) for key in views]
        assert card["steps"] == len(frames) and card["pictures"] == len(pictures)
        minute_peaks = [best(readings[:n * 1200 - 4])["points"] for n in range(1, 11)]
        peak = card["scores"]["600"]
        assert minute_peaks[-1] == peak["points"]
        witness = [pictures[peak["frame"] - 1], pictures[peak["frame"]]]
        replay = live["server"](args, tools, folder, role, card, frames, root / "book")
        if reference_pin:
            assert original["card"] == card and original["minute_peaks"] == minute_peaks
            assert reference_pin["pictures"] == witness and reference_pin["minutes"] == minute_peaks
            assert replay == dict(original["replay"], notebook=args.pins[role])
        result = dict(game=game, role=role, seconds=600, delay_ms=delay, delivery=frames[3],
                      camera_role=source, archive=archive, invalid=invalid,
                      prior_report=reference_pin["report"] if reference_pin else None, card=card,
                      minute_peaks=minute_peaks, witness=witness, confirmed_s=peak["frame"] / 20, replay=replay)
        live["finish"](args, root, output, result)
    return result


def ledger(source, actor, card):
    """Read only the authenticated ledgers for prefix checks, without expanding thousands of JPEGs again."""
    names = ("pictures.json", "camera-requests.jsonl", "turns.jsonl")
    if source.is_dir():
        files = {name: (source / name).read_bytes() for name in names}
    else:
        files = {}
        wanted = {f"{actor}/{name}": name for name in names}
        with tarfile.open(source, "r|xz") as archive:
            for item in archive:
                if item.name in wanted:
                    assert item.isreg() and not item.issparse()
                    files[wanted.pop(item.name)] = archive.extractfile(item).read()
                    if not wanted:
                        break
    assert all(sha256(files[k]).hexdigest() == card["evidence"][k] for k in names)
    views, actions = {}, {}
    requests = map(json.loads, files["camera-requests.jsonl"].splitlines())
    rows = map(json.loads, files["turns.jsonl"].splitlines())
    for picture, context, row in zip(json.loads(files["pictures.json"]), requests, rows, strict=True):
        tick = row["frame"]
        assert tick == context["frame"] == picture["frame"]
        actions[tick] = [row["tool"], row["params"]]
        for t, key in context["history"] + picture["recent"]:
            views[round(t * 20)] = key
    assert len(views) == card["pictures"] and len(actions) == card["steps"]
    return card, views, actions


def opening(args, game, role, trace):
    short = args.output / "episodes" / game / "0"
    report = read(short / "capture.json")
    if role == "r46" and game == "mortar":
        source, actor = short, role
    else:
        source, actor = args.study / "episodes" / game / "0", OLD.get(role, "candidate")
    path = source / "pictures.tar.xz"
    assert digest(path) == read(source / "capture.json")["archive"]["sha256"]
    card, images, actions = ledger(path, actor, report["players"][role])
    assert len(images) == 1196 and len(actions) == 299
    assert all(trace[1][frame] == key for frame, key in images.items())
    assert all(trace[2][frame] == action for frame, action in actions.items())
    return card["scores"]["60"]["points"]


def condition(args, tools, game, delay):
    points, reports, traces = {}, {}, {}
    errors = failures = 0
    for role in ROLES:
        folder = args.output / "ten-minutes" / game / str(delay) / role
        path = folder / "capture.json"
        record = read(path)
        assert record["game"] == game and record["delay_ms"] == delay and record["role"] == role
        card, replay = record["card"], record["replay"]
        assert replay["notebook"] == args.pins[role] and replay["ordered_requests"] == card["ordered_requests"]
        assert replay["matching"] == card["steps"] == len(ticks(600, delay))
        assert card["receipts"] == card["steps"] - 1
        if capture["new_camera"](game, 600, delay, role):
            source = folder / "pictures.tar.xz"
            assert digest(source) == record["archive"]["sha256"] and card["notebook"] == args.pins[role]
        else:
            source, original, pin = reference(args, game, role)
            assert record["prior_report"] == pin["report"] and record["archive"] is None
            assert card == original["card"] and replay == dict(original["replay"], notebook=args.pins[role])
        traces[role] = ledger(source, role, card)
        if not delay:
            assert opening(args, game, role, traces[role]) == record["minute_peaks"][0]
        points[role] = card["scores"]["600"]["points"]
        assert points[role] == record["minute_peaks"][-1]
        failures += len(record["invalid"])
        errors += live["input_errors"](record["invalid"])
        reports[role] = digest(path)
    comparisons = {role: tools.prior["comparison"](traces[role], traces["r46"]) for role in OLD}
    return dict(game=game, delay_ms=delay, delivery=ticks(600, delay)[3], points=points,
                delta=points["r46"] - points["r44"], delta_vs_r45=points["r46"] - points["r45"],
                comparisons=comparisons, reports=reports, invalid_attempts=failures, attempts_with_input_errors=errors)


def summary(args, tools):
    short = live["summary"](args, check=True)
    mortar, throwm, late = [condition(args, tools, game, delay) for game, delay in CONDITIONS]
    requirements = dict(short_panel=short["panel_passed"], ordinary_mortar=mortar["delta"] > 0,
                        throwm_replay=throwm["comparisons"]["r45"]["first_difference"] is None,
                        late_mortar=late["delta"] >= 0,
                        valid_long_inputs=not any(r["attempts_with_input_errors"] for r in (mortar, throwm, late)))
    result = dict(players=args.pins, previous=capture["LONG"], short=digest(args.output / "episodes/summary.json"),
                  ordinary=[mortar, throwm], delayed=late, requirements=requirements,
                  selected="r46" if all(requirements.values()) else "r44")
    path = args.output / "ten-minutes/summary.json"
    if args.mode == "check":
        assert read(path) == result
    else:
        args.base["save"](path, result)
    return result


def main(args):
    tools = live["setup"](args)
    if args.mode != "summary":
        if args.game:
            return verify(args, tools, args.game, args.delay, args.role)
        for game, delay in CONDITIONS:
            for role in ROLES:
                verify(args, tools, game, delay, role)
    return summary(args, tools)


if __name__ == "__main__":
    print(json.dumps(main(capture["arguments"]("long")), indent=2, allow_nan=False))
