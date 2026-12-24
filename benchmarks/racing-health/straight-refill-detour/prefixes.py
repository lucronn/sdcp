"""Check the ordinary notebook against the three previously recorded full driving histories."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "one-extra-detour-tick"
sys.path.insert(0, str(HERE.parent / "fractional-car-health"))
from road_results import action, camera, parsed, prepare, read, save, unpack_archive


def replay(archives, source, kit):
    old = read(PREVIOUS / "measurements.json")
    raw = read(PREVIOUS / "archives.json")
    result = {}
    with TemporaryDirectory() as tmp:
        players = Path(tmp) / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        import agent

        assert (
            sha256(Path(agent.__file__).read_bytes()).hexdigest()
            == read(HERE / "builds.json")["trial"]["agent"]
        )
        for road, role in (
            ("corner2", "trial"),
            ("width06", "release"),
            ("extraTick3", "release"),
        ):
            group = old["qualification"]["chosen"][road]
            item = raw[group][road]
            with TemporaryDirectory(dir=tmp) as pair:
                folder = Path(pair) / road
                unpack_archive(item, archives / item["asset"], folder)
                race = folder / (road + "-" + role)
                frames = camera(race)
                turns = parsed(race, "turns.jsonl")
                assert len(turns) == 599
                driver = agent.Agent()
                first = None
                for i, turn in enumerate(turns):
                    packet, catalog = frames(turn["frame"])
                    reply = action(driver, packet, catalog)
                    recorded = [turn["tool"], turn["params"]]
                    if reply != recorded:
                        first = dict(
                            frame=turn["frame"],
                            matched=i,
                            recorded=recorded,
                            proposed=reply,
                            picture=sha256(packet["image"]).hexdigest(),
                        )
                        break
                result[road] = dict(
                    role=role, archive=item["sha256"], decisions=len(turns), first=first
                )
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archives", "source", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    rows = replay(args.archives.resolve(), args.source.resolve(), args.kit.resolve())
    if args.write:
        save(HERE / "prefixes.json", rows)
    elif rows != read(HERE / "prefixes.json"):
        raise ValueError("Recorded prefixes differ")
    print(
        {n: v["first"]["frame"] if v["first"] else "all 599" for n, v in rows.items()}
    )
