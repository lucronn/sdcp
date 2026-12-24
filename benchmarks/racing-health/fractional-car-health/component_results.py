"""Replay a contestant that uses the fractional reading for a single route cost."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from road_results import (
    HERE,
    ROLES,
    audit,
    prepare,
    read,
    read_pair,
    save,
    steering,
    unpack_archive,
)
from score import keys_at, parsed


def compare(study, archives, source, kit):
    road = "corner2"
    manifest = read(study / "archives.json")
    labels = read(study / "score-labels.json")
    base_group = read(HERE / "measurements.json")["qualification"]["chosen"][road]
    base = read(HERE / "archives.json")[base_group][road]
    out = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        ordinary = root / "base"
        unpack_archive(base, archives / base["asset"], ordinary)
        players = root / "players"
        prepare(players, source, kit, study=study)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        for group, entries in manifest.items():
            item = entries[road]
            folder = root / group
            unpack_archive(item, archives / item["asset"], folder)
            assert str(read(folder / "host.json")["run"]) == str(item["run"])
            audit(folder, road, players, study=study)
            row = read_pair(
                folder,
                road,
                523103,
                labels,
                ("Linux", "x86_64"),
                list(ROLES[::-1]),
                study=study,
            )
            row["prior_controls"] = steering(
                ordinary / (road + "-release"), folder / (road + "-release")
            )
            row["versus_full_reader"] = steering(
                ordinary / (road + "-trial"), folder / (road + "-trial")
            )
            row["checkpoints"] = {}
            for role in ROLES:
                race = folder / (road + "-" + role)
                moves = {p["frame"]: p for p in parsed(race, "turns.jsonl")}
                row["checkpoints"][role] = {
                    str(t): dict(image=moves[t]["image_sha256"], keys=keys_at(race, t))
                    for t in (308, 396)
                    if t in moves
                }
            out[group] = row
    assert ("repeat" in out) == (not out["first"]["complete"])
    selected = "repeat" if "repeat" in out else "first"
    return dict(attempts=out, chosen=selected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("component", choices=("detour-budget", "pickup-value"))
    for name in ("archives", "source", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    study = HERE.parent / ("fractional-" + a.component)
    report = compare(study, a.archives.resolve(), a.source.resolve(), a.kit.resolve())
    if a.write:
        save(study / "measurements.json", report)
    elif report != read(study / "measurements.json"):
        raise ValueError("Component race differs from independent reconstruction")
    row = report["attempts"][report["chosen"]]
    print(
        a.component,
        row["eligible"],
        [(r, row[r]["total"], row[r]["crash_frames"]) for r in ROLES],
        row["checkpoints"],
    )
