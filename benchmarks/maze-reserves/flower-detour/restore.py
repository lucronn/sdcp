"""Reproduce the original audit and locate every battery detour in the full player."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SHARED = BENCH / "maze-flower-approach/shared-arrow"
QUAL = SHARED / "pictured-landings/qualification"
sys.path[:0] = [str(QUAL), str(SHARED / "ten-minutes")]
from restore_pair import checked, read, restore_member
from audit import ledger
from camera_stream import frames


def trace(game, package, seconds, *, watch_return=False):
    sys.path[:0] = [str(package / "installed"), str(package / "kit")]
    import agent

    registry = read(package / "kit/games.json")["games"]["blarglike"]
    info = {key: registry[key] for key in ("description", "controls")}
    info.update(fps=20, grid_frames=4, width=1600, height=1000)
    player = agent.Agent()
    changes = []
    if watch_return:
        target, method = player.dungeon.reversals, "flower_after_return"
    else:
        target, method = agent, "battery_flower_step"
    original = getattr(target, method)

    def observe(cells, start, stairs, charge, proposed, remaining):
        choice = original(cells, start, stairs, charge, proposed, remaining)
        if choice:
            assert choice == row["key"] and proposed != choice
            assert row["hud"]["battery"] == charge and row["maze_tiles"].index("@") == start
            changes.append(dict(frame=row["frame"], seconds=row["seconds"], floor=row["hud"]["floor"],
                                position=start, charge=charge, proposed=proposed, chosen=choice))
        return choice

    rows = ledger(game)
    matched = 0
    with patch.object(target, method, observe):
        for row, jpeg in frames(game / "decisions.zst", rows):
            info["remaining_s"] = round(max(0.0, seconds - row["seconds"]), 2)
            obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], info=info, image=jpeg,
                                  last_action=row["previous"], held={"keys": [], "buttons": []})
            action = player.step(obs, [])
            assert (action.tool, action.params) == (row["tool"], row["params"]), row["frame"]
            matched += 1
    assert matched == len(rows) == seconds * 5 - 1
    if watch_return:
        assert target is player.dungeon.reversals
        return dict(replayed=matched, changes=changes)
    # Isolate the clock on the final photographed junction. No moves are sent.
    turn = rows[4776 // 4 - 1]
    board = turn["maze_tiles"]
    assert board[366:368] == "f>" and board[396:398] == "@."
    probe = {}
    for remaining in (1.4, 1.2):
        clock = dict(fps=20, grid_frames=4, remaining_s=remaining)
        probe[str(remaining)] = agent.deadline_stair_step(
            clock, board, board.index("@"), board.index(">"), turn["hud"], "ArrowUp")
    assert probe == {"1.4": "ArrowUp", "1.2": turn["key"]} and turn["key"] == "ArrowRight"
    return dict(replayed=matched, changes=changes, final_clock_probe=probe)


def restore(host, assets, work, packages, *, study_dir=HERE, watch_return=False):
    work = work.resolve()
    work.mkdir(parents=True)
    assets.mkdir(parents=True, exist_ok=True)
    label = host + "-nov26"
    index = read(study_dir / "archives.json")
    sources = index["pairs"][label]
    records = restore_member(sources["practice-records.tar.gz"], index, assets)
    stream = restore_member(sources["trial-decisions.zst"], index, assets)
    with tarfile.open(records) as archive:
        archive.extractall(work / "games", filter="data")
    game = work / "games/trial"
    (game / "decisions.zst").symlink_to(stream.resolve())
    study = study_dir / "study.json"
    args = [work, "nov26", "trial", "--study", study]
    native = [sys.executable, "-B", QUAL / "native.py"]
    if packages:
        (work / "packages").symlink_to(packages.resolve(), target_is_directory=True)
    else:
        subprocess.run([*native, "stage", *args], check=True)
    package = work / "packages/trial"
    pin = read(study_dir / "package.json")
    checked(package / "sdcp-contest.ipynb", pin["notebook"])
    checked(package / "practice-source.tar.gz", pin["source"])
    checked(package / "installed/agent.py", pin["agent"])
    kit = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    for name, digest in kit.items():
        checked(package / "kit" / name, digest)
    subprocess.run([*native, "audit", *args], check=True)
    if read(game / "audit.json") != read(work / "records/trial/audit.json"):
        raise ValueError("Original clock audit differs from the replay")
    result = trace(game, package, read(study)["seconds"], watch_return=watch_return)
    (work / "trace.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=["mac", "ubuntu"])
    cli.add_argument("assets", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--packages", type=Path)
    restore(**vars(cli.parse_args()))
