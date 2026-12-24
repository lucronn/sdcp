"""Replay a component contestant on each original control until it would leave that camera history."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from road_results import HERE, action, camera, prepare, read, save, unpack_archive
from score import parsed


def measure(component, archives, source, kit):
    study = HERE.parent / ("fractional-" + component)
    result = read(HERE / "measurements.json")
    manifest = read(HERE / "archives.json")
    roads = {}
    with TemporaryDirectory() as tmp:
        players = Path(tmp) / "players"
        prepare(players, source, kit, study=study)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        import agent

        assert (
            sha256(Path(agent.__file__).read_bytes()).hexdigest()
            == read(study / "builds.json")["trial"]["agent"]
        )
        for name, group in result["qualification"]["chosen"].items():
            entry = manifest[group][name]
            with TemporaryDirectory(dir=tmp) as sub:
                folder = Path(sub) / name
                unpack_archive(entry, archives / entry["asset"], folder)
                race = folder / (name + "-release")
                recorded = parsed(race, "turns.jsonl")
                assert (
                    result["attempts"][group][name]["release"]["complete"]
                    and len(recorded) == 599
                )
                frames = camera(race)
                driver = agent.Agent()
                change = None
                matched = 0
                for row in recorded:
                    obs, catalog = frames(row["frame"])
                    proposed = action(driver, obs, catalog)
                    expected = [row["tool"], row["params"]]
                    if proposed != expected:
                        change = dict(
                            frame=row["frame"],
                            image=sha256(obs["image"]).hexdigest(),
                            selected=expected,
                            component=proposed,
                        )
                        break
                    matched += 1
                roads[name] = dict(
                    seed=result["attempts"][group][name]["seed"],
                    matched=matched,
                    first_change=change,
                )
                print(name, matched, change["frame"] if change else None, flush=True)
    return roads


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("component", choices=("detour-budget", "pickup-value"))
    for n in ("archives", "source", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    data = measure(
        a.component, a.archives.resolve(), a.source.resolve(), a.kit.resolve()
    )
    dest = HERE.parent / ("fractional-" + a.component) / "camera-prefixes.json"
    if a.write:
        save(dest, data)
    elif data != read(dest):
        raise ValueError("The original decision prefixes differ")
