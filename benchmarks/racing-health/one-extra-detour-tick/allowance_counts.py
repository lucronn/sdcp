"""Count actual decisions where the tested driver's planner received one extra tick."""

from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from range_results import HERE, read, save
from road_results import action, camera, parsed, prepare, unpack_archive


def count_archive(name, entry, archives):
    import agent

    with TemporaryDirectory() as temp:
        folder = Path(temp) / name
        unpack_archive(entry, archives / entry["asset"], folder)
        race = folder / (name + "-trial")
        frames = camera(race)
        driver = agent.Agent()
        allowance = agent.pictured_detour_allowance
        calls = []
        offered = []
        planned = 0

        def observed(health, measured):
            with_row = allowance(health, measured)
            difference = with_row - agent.racing_detour_budget(health)
            assert difference in (0, 1)
            calls.append(difference)
            return with_row

        turns = parsed(race, "turns.jsonl")
        with patch.object(agent, "pictured_detour_allowance", observed):
            for turn in turns:
                calls.clear()
                tick = turn["frame"]
                if action(driver, *frames(tick)) != [turn["tool"], turn["params"]]:
                    raise ValueError(
                        f"{name}: the camera replay differs at frame {tick}"
                    )
                if calls:
                    planned += 1
                if any(calls):
                    offered.append(tick)
        return dict(replies=len(turns), planned=planned, extra_tick_frames=offered)


def measure(archives, source, kit):
    manifest = read(HERE / "archives.json")
    chosen = read(HERE / "measurements.json")["qualification"]["chosen"]
    with TemporaryDirectory() as temp:
        players = Path(temp) / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        return {
            name: count_archive(name, manifest[group][name], archives)
            for name, group in chosen.items()
        }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("archives", "source", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = measure(args.archives.resolve(), args.source.resolve(), args.kit.resolve())
    if args.write:
        save(HERE / "allowance-counts.json", result)
    elif result != read(HERE / "allowance-counts.json"):
        raise ValueError("The reproduced planner allowances differ")
    print({n: len(row["extra_tick_frames"]) for n, row in result.items()})
