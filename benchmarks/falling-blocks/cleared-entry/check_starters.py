"""Compare the registered Ubuntu and Mac starters with each host's previous selection."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from build_player import BENCH, HERE, SELECTED, digest, read

sys.path.insert(0, str(BENCH / "maze-reserves/harvest-step"))
from check_entry import compare
from entry import load_entry, read_circuit, unpack


def verify_score(episode, turns):
    score = episode["practice_score"]
    game = episode["game"]
    assert score["game"] == game
    if game == "cavebots":
        interval = episode["cave_survival"]["best_battle_hud_interval"]
        first, last = interval["start_frame"], interval["end_frame"]
        assert score["lower_bound"] and score["value"] == interval["duration_s"] == (last - first) / 20
        for edge, frame in (("start", first), ("end", last)):
            assert interval["images"][edge]["sha256"] == turns[frame]["image_sha256"]
            assert turns[frame]["cave_scene"] == "battle"
    elif game == "asteroid_capitalist":
        earnings = episode["flight_earnings"]
        assert earnings["confirmed_restarts"] == 0
        assert score["value"] == earnings["confirmed_dollars"] == turns[596]["cash"]
    else:
        picture = score["picture"]
        observed = turns[picture["frame"]]
        assert picture["sha256"] == observed["image_sha256"]
        hud_score = observed["race_score"] if game == "off_line" else observed["hud"]["score"]
        assert score["value"] == picture["score"] == hud_score


def check_games(folder, games, summary, package):
    practice = read(folder / "practice.json")
    assert practice["source_sha256"] == package["agent"]
    assert practice["practice_seed_salt"] == "selected-entry-dec23"
    assert summary["notebook"] == practice["notebook_sha256"]
    assert summary["participant"] == dict(loaded_agents=1, callback_errors=0, clean=True)
    native = read(folder / "gga_run_details.json")["per_game_results"]
    timeouts = {}
    for episode, record in zip(practice["episodes"], native, strict=True):
        name = episode["game"]
        turns, stats = games[name]
        card = summary["games"][name]
        assert stats["clean"] and not record.get("first_attempt")
        assert card["replies"] == card["scheduled"] == len(turns) == 149
        assert not card["missing_frames"] and not card["problems"] and not any(card["errors"].values())
        assert card["seconds"] == record["elapsed_s"] == record["render_stats"]["game_s"] == 30
        assert card["seed"] == stats["seed"] and card["pictures"] == record["picture_stats"]["drawn"] == 600
        assert not turns[4]["previous"]
        # read_circuit already matched each receipt to the preceding command and its clock.
        for frame, turn in turns.items():
            assert turn["fps"] == 20 and turn["grid_frames"] == 4 and turn["seconds"] == frame / 20
            assert not turn["previous"].get("refused")
        verify_score(episode, turns)
        timeouts[name] = record["render_stats"]["input_timeouts"]
    return games, timeouts, summary


def linux_run(cache, receipt, study, pin, *, selected=False):
    package = read(study / "package.json")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        unpack(cache, receipt, root)
        if selected:
            installed = read(root / "selection.json")
            assert installed["entry"] == "runs/verified-notebooks/current.ipynb"
            assert all(installed[key] == pin[key] for key in ("release", "notebook", "url", "size"))
        games, summary = load_entry(root, package, pin)
        for layout, base in (("nested", "competitions/"), ("flat", "")):
            target = f"/kaggle/input/{base}generalist-gaming-agent/kaggle_evaluation/gga/gga_inference_server.py"
            assert summary["saves"][layout]["sdk"] == target
        return check_games(root / "circuit", games, summary, package)


def mac_run(cache, study):
    host = read(study / "hosted.json")
    package = read(study / "package.json")
    assert host["status"] == "COMPLETE" and host["release_notebook"] == package["notebook"]
    assert host["source_cells"] == 31 and host["compiled_helpers_in_output"] == package["native_helpers"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        unpack(cache, read(study / "mac-entry-archive.json"), root)
        games = read_circuit(root, host["returned_sha256"], practice_date="2026-12-23")
        return check_games(root, games, read(root / "report.json"), package)


def candidate_pin(records):
    candidate = read(HERE / "candidate.json")
    url = f"https://github.com/lucronn/sdcp/releases/download/{candidate['release']}/sdcp-contest.ipynb"
    return dict(candidate, size=records["notebook_bytes"], url=url)


def ubuntu(cache):
    runs = read(HERE / "ubuntu-records.json")
    assert runs["selected"]["commit"] == runs["trial"]["commit"]
    assert runs["selected"]["run"] != runs["trial"]["run"]
    pin = read(SELECTED / "selection.json")
    earlier = read(SELECTED / "ubuntu-records.json")["trial"]
    assert earlier["run"] != runs["selected"]["run"]
    original = linux_run(cache, earlier, SELECTED, pin)
    control = linux_run(cache, runs["selected"], SELECTED, pin, selected=True)
    trial = linux_run(cache, runs["trial"], HERE, candidate_pin(runs))
    repeat = compare(original[:2], control[:2])
    matchup = compare(control[:2], trial[:2])
    return dict(selected_repeat=repeat, comparison=matchup, selected=control[2], trial=trial[2],
                passed=repeat["passed"] and matchup["passed"])


def check_selection():
    selection = read(HERE / "selection.json")
    expected = candidate_pin(read(HERE / "ubuntu-records.json"))
    assert all(selection[key] == value for key, value in expected.items())
    assert selection["previous"] == read(SELECTED / "selection.json")["release"]
    assert selection["kaggle_version"] == read(HERE / "hosted.json")["version"]
    return selection


def verify(cache):
    linux = ubuntu(cache)
    assert linux == read(HERE / "ubuntu.json")
    if (HERE / "selection.json").is_file():
        check_selection()
    previous = mac_run(cache, SELECTED)
    saved = mac_run(cache, HERE)
    matchup = compare(previous[:2], saved[:2])
    return dict(mac=matchup, ubuntu_sha256=digest(HERE / "ubuntu.json"),
                passed=linux["passed"] and matchup["passed"])


def published(cache):
    selection = check_selection()
    runs = read(HERE / "ubuntu-records.json")
    fresh = read(cache / "published.json")
    assert fresh["run"] not in {runs["selected"]["run"], runs["trial"]["run"]}
    trial = linux_run(cache, runs["trial"], HERE, selection)
    current = linux_run(cache, fresh, HERE, selection, selected=True)
    match = compare(trial[:2], current[:2])
    return dict(match=match, summary=current[2], passed=match["passed"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path, help="Directory containing downloaded runs")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--ubuntu", action="store_true")
    mode.add_argument("--published", action="store_true", help="Check the selected run in CACHE/published.json")
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Enable assertions for verification")
    args = cli.parse_args()
    if args.published:
        report = published(args.cache)
    elif args.ubuntu:
        report = ubuntu(args.cache)
    else:
        report = verify(args.cache)
    if args.check:
        if not args.published:
            assert report == read(HERE / ("ubuntu.json" if args.ubuntu else "entry.json"))
        assert report["passed"]
        print("Matched four results, 596 pictures and commands, and 592 clean following receipts per player")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
