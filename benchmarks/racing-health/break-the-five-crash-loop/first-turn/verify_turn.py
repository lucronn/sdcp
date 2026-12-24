"""Rebuild the two diagnostic notebooks and check the first differing move against the chosen Ubuntu capture."""

from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from experiment import HERE, intervention
from registered_verification import rebuild, restore_attempts, unpack_archive
from paired_lives import compare_attempts
from score import inspect_race, steering
from pair import read, save

CASES = ("control", "mac-turn")


def verify(assets, source, kit):
    with TemporaryDirectory() as tmp:
        work = Path(tmp) / "restored"
        rebuild(work, source, kit, HERE, HERE.parent, CASES, intervention)
        group = read(HERE.parent / "measurements.json")["qualification"]["chosen"][
            "corner2"
        ]
        base = read(HERE.parent / "archives.json")[group]["corner2"]
        original = work / "original"
        unpack_archive(base, assets / base["asset"], original)
        restore_attempts(assets, work, HERE, CASES)
        sys.path[:0] = [str(work / "pins/control/player"), str(kit)]
        import agent
        from race_score import read_race_score

        labels = read(HERE / "labels.json")
        builds = read(HERE / "builds.json")
        prior = inspect_race(
            original,
            "release",
            builds["control"],
            labels,
            agent,
            read_race_score,
            road="corner2",
            seed=523103,
        )
        assert (
            prior["complete"]
            and prior["cards"] == [114] * 5
            and prior["crash_frames"][0] == 435
        )
        attempts = [
            (group, case, work / group / case)
            for group in ("first", "repeat")
            for case in CASES
            if (work / group / case).is_dir()
        ]
        report = compare_attempts(
            original / "corner2-release",
            prior,
            builds,
            labels,
            read(HERE / "choices.json"),
            attempts,
            "corner2",
            523103,
            agent,
            read_race_score,
        )
        first = report["attempts"]
        assert {case for case in CASES if not first["first-" + case]["complete"]} == {
            case for group, case, _ in attempts if group == "repeat"
        }
        mac = read(HERE.parent / "mac-evidence.json")
        mac_folder = work / "mac"
        item = mac["archive"]
        unpack_archive(item, assets / item["asset"], mac_folder)
        chosen = report["selected_attempts"]["mac-turn"].split("-", 1)[0]
        report["mac_vs_ubuntu_with_one_change"] = steering(
            mac_folder / "corner2-release",
            work / chosen / "mac-turn" / "corner2-player",
        )
        return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("archives", "source", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    measured = verify(
        args.archives.resolve(), args.source.resolve(), args.kit.resolve()
    )
    if args.write:
        save(HERE / "measured-turn.json", measured)
    elif read(HERE / "measured-turn.json") != measured:
        raise ValueError("Different measured intervention")
    for case, attempt in measured["selected_attempts"].items():
        row = measured["attempts"][attempt]
        print(case, row["eligible"], row["best"], row["crash_frames"], row["final"])
