"""Isolate the two uses of the health reading at the earlier and later fork on original camera packets."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

from road_results import (
    HERE,
    action,
    camera,
    planner_costs,
    prepare,
    read,
    save,
    unpack_archive,
)
from mac_evidence import restore
from score import parsed


def probe(race):
    import agent

    captures = camera(race)
    turns = {r["frame"]: [r["tool"], r["params"]] for r in parsed(race, "turns.jsonl")}
    ordinary = agent.fractional_car_health

    def binary(image, car, hazards):
        return car

    results = {}
    for t in (308, 396):
        outcomes = {}
        for current in ("release", "trial"):
            policy = agent.Agent()
            with patch.object(agent, "fractional_car_health", binary):
                for frame in range(4, t, 4):
                    assert action(policy, *captures(frame)) == turns[frame]
            pkt, catalog = captures(t)
            recorded = []

            def value(image, car, hazards):
                new = ordinary(image, car, hazards)
                recorded.append(dict(binary=list(car), fractional=list(new)))
                return new if current == "trial" else car

            with patch.object(agent, "fractional_car_health", value):
                reply = action(policy, pkt, catalog)
            if current == "release":
                assert reply == turns[t]
            outcomes["release_" + current] = dict(readings=recorded, reply=reply)
        costs = planner_costs(captures, t, outcomes)
        results[str(t)] = dict(
            image=sha256(pkt["image"]).hexdigest(), choices=outcomes, costs=costs
        )
    return results


def compare(archives, source, kit):
    mac = read(HERE / "mac.json")
    manifest = read(HERE / "archives.json")
    chosen = "repeat" if "corner2" in manifest.get("repeat", {}) else "first"
    base = manifest[chosen]["corner2"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        linux = root / "linux"
        native = root / "mac"
        unpack_archive(base, archives / base["asset"], linux)
        entry = mac["archive"]
        unpack_archive(entry, archives / entry["asset"], native)
        restore(native, linux, base)
        players = root / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        return {
            host: probe(path / "corner2-release")
            for host, path in (("ubuntu", linux), ("mac", native))
        }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("archives", "source", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    data = compare(a.archives.resolve(), a.source.resolve(), a.kit.resolve())
    if a.write:
        save(HERE / "price-and-range.json", data)
    elif data != read(HERE / "price-and-range.json"):
        raise ValueError("The cost exchanges produced different controls")
    for h, rows in data.items():
        for t, r in rows.items():
            print(h, t, r["costs"]["values"] if r["costs"] else "same reply")
