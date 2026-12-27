"""Play and verify the first 30 seconds of the same new Cavebots map twice."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "falling-blocks/cleared-entry"
DAY = "2035-12-16"
SALT = "cave-board-clock-v1"
PLAY = BENCH / "unfamiliar-paddle/play.py"
check = run_path(str(HERE.parent / "sampled-block-votes/live.py"))["check"]


def read(path):
    return json.loads(path.read_bytes())


def inspect_game(folder, package, serialize):
    from cave_excavation import applied
    from cave_practice import BattleIntervals

    result, photos, moves, receipts = check(folder, package["notebook"], serialize, DAY, SALT, 30)
    practice = read(folder / "practice.json")
    game, = read(folder / "gga_run_details.json")["per_game_results"]
    render, cadence = game["render_stats"], game["cadence_stats"]
    assert practice["source_sha256"] == package["agent"]
    assert game["game_id"] == "cavebots" and game["seed"] == practice["seed"]
    assert game["status"] == "ok" and not game.get("first_attempt")
    assert game["elapsed_s"] == render["game_s"] == 30 and render["wall_capped_s"] is None
    assert game["steps"] == cadence["replies"] == 149 and game["picture_stats"]["drawn"] == 600
    assert game["action_errors"] == game["dropped"] == render["input_timeouts"] == 0
    assert not any(cadence[k] for k in ("refused", "dropped", "replaced", "reloads", "relaunches"))

    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    assert [t["frame"] for t in turns] == list(range(4, 600, 4)) and not turns[0]["previous"]
    for old, new in zip(turns, turns[1:]):
        receipt = new["previous"]
        assert applied(receipt, old["tool"], old["frame"], new["frame"]) and not receipt.get("refused")

    intervals = BattleIntervals()
    completed = []
    for turn in turns:
        assert turn["grid_frames"] == 4 and turn["fps"] == 20
        intervals.observe(dict(t=turn["seconds"], frame=turn["frame"], scene=turn["cave_scene"], grid_frames=4))
        dig = turn.get("dig_outcome")
        if dig and dig["outcome"] == "excavated":
            before, changed, confirmed = dig["pictures"]
            assert dig["click_frame"] == before["frame"] < changed["frame"] < confirmed["frame"] == turn["frame"]
            assert min(changed["stone"], confirmed["stone"]) > before["stone"]
            assert all(photos[p["frame"] - 1] == p["sha256"] for p in dig["pictures"])
            completed.append(dig["click_frame"])
    battle = practice["cave_survival"]["best_battle_hud_interval"]
    assert intervals.best_interval() == {k: v for k, v in battle.items() if k != "images"}
    assert len(completed) == result["digs"]["excavated"]
    spending = [t["cave_build_spend"] for t in turns if "cave_build_spend" in t]
    assert spending == practice["cave_builds"]["verified"]
    result.update(game_s=render["game_s"], input_timeouts=render["input_timeouts"],
                  excavated_click_frames=completed, battle_start=battle["start_frame"], battle_end=battle["end_frame"])
    return result, photos, moves, receipts


def compare(output, kit, source):
    sys.path[:0] = [str(source), str(kit)]
    from kaggle_evaluation.core.relay import Client

    serialize = Client("127.0.0.1").serialize_request
    selected = inspect_game(output / "live-parent", read(SELECTED / "package.json"), serialize)
    trial = inspect_game(output / "live-trial", read(HERE / "package.json"), serialize)
    before, after = selected[0], trial[0]
    assert before["seed"] == after["seed"]
    pictures, moves, receipts = [
        sum(x == y for x, y in zip(left, right, strict=True))
        for left, right in zip(selected[1:], trial[1:], strict=True)
    ]
    outcomes = ("battle_start", "battle_end", "battle_seconds", "digs", "excavated_click_frames", "paid_buildings")
    same = all(before[key] == after[key] for key in outcomes)
    return dict(practice_date=DAY, practice_seed_salt=SALT, selected=before, trial=after,
                matching_pictures=pictures, matching_moves=moves, same_frame_receipts=receipts,
                same_pictured_outcome=same, passed=pictures == 596 and moves == 149 and same)


def play(output, kit, source, base_book, trial_book):
    for book, study in ((base_book, SELECTED), (trial_book, HERE)):
        assert sha256(book.read_bytes()).hexdigest() == read(study / "package.json")["notebook"]
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == read(SELECTED / "package.json")["agent"]
    output.mkdir(parents=True)
    summary = {"passed": False}
    try:
        for name, book in (("live-parent", base_book), ("live-trial", trial_book)):
            args = [sys.executable, "-B", PLAY, source, kit, book, output / name, "cavebots",
                    "--published", "--minutes", "0.5", "--day", DAY, "--seed-salt", SALT]
            if name == "live-trial":
                args.extend(["--reuse-camera", output / "live-parent/pictures"])
            subprocess.run(args, check=True)
        summary = compare(output, kit, source)
    finally:
        (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    if not summary["passed"]:
        raise ValueError("Live Cavebots pictures, moves or outcomes differed")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("output", "kit", "source", "base_book", "trial_book"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    if not __debug__:
        parser.error("Run with assertions enabled")
    play(**vars(parser.parse_args()))
