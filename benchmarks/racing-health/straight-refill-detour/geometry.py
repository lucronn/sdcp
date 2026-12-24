"""Recover the clear sideways paths on the three original decision pictures."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from prefixes import (
    HERE,
    PREVIOUS,
    action,
    camera,
    parsed,
    prepare,
    read,
    save,
    unpack_archive,
)


def inspect(race, frame, expected):
    import agent

    frames = camera(race)
    driver = agent.Agent()
    for turn in parsed(race, "turns.jsonl"):
        if turn["frame"] == frame:
            break
        assert action(driver, *frames(turn["frame"])) == [turn["tool"], turn["params"]]
    packet, catalog = frames(frame)
    paths = []
    track = agent.track_course
    check = agent.straight_refill_column

    def observe(line, hazards, pickups, player, obs, speed, **kwargs):
        cadence = obs.info["grid_frames"]
        x = min(247, max(8, player[0] + agent.pending_track_motion(obs, cadence)))
        if kwargs.get("queued_contact") is not None:
            x = kwargs["queued_contact"][0]

        def trace(column, start, y, shifts, blocked, healing):
            delta = column - start
            steps = abs(delta)
            side = 1 if delta > 0 else -1
            if not 0 < steps < len(shifts):
                raise ValueError("Marginal column outside recorded planning horizon")
            points = [
                [x + side * i * agent.TRACK_SPEED, y - shifts[i]]
                for i in range(steps + 1)
            ]
            clear = all(
                y - shifts[i] in blocked
                and not blocked[y - shifts[i]] & (1 << (start + side * i))
                for i in range(1, steps + 1)
            )
            refill = bool(healing.get(y - shifts[steps], 0) & (1 << column))
            result = check(column, start, y, shifts, blocked, healing)
            assert result == (clear and refill)
            paths.append(dict(offset=delta, points=points, clear=clear, refill=refill))
            return result

        with patch.object(agent, "straight_refill_column", trace):
            return track(line, hazards, pickups, player, obs, speed, **kwargs)

    with patch.object(agent, "track_course", observe):
        reply = action(driver, packet, catalog)
    assert reply == expected
    return dict(
        frame=frame,
        picture=sha256(packet["image"]).hexdigest(),
        reply=reply,
        paths=paths,
    )


def reconstruct(previous, source, kit):
    data = read(PREVIOUS / "measurements.json")
    manifest = read(PREVIOUS / "archives.json")
    rows = {}
    with TemporaryDirectory() as tmp:
        players = Path(tmp) / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        import agent

        assert (
            sha256(Path(agent.__file__).read_bytes()).hexdigest()
            == read(HERE / "builds.json")["trial"]["agent"]
        )
        for name in ("corner2", "width06", "extraTick3"):
            group = data["qualification"]["chosen"][name]
            event = data["attempts"][group][name]["first_turn"]
            entry = manifest[group][name]
            role = "trial" if name == "corner2" else "release"
            with TemporaryDirectory(dir=tmp) as dest:
                folder = Path(dest) / name
                unpack_archive(entry, previous / entry["asset"], folder)
                rows[name] = inspect(
                    folder / (name + "-release"),
                    event["frame"],
                    event["crossed"]["release_" + role]["reply"],
                )
                rows[name]["archive"] = entry["sha256"]
    return rows


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("previous_archives", "source", "kit"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    rows = reconstruct(
        args.previous_archives.resolve(), args.source.resolve(), args.kit.resolve()
    )
    if args.write:
        save(HERE / "geometry.json", rows)
    elif rows != read(HERE / "geometry.json"):
        raise ValueError("The paths on the original pictures differ")
    print(
        {
            name: [(v["offset"], v["clear"], v["refill"]) for v in r["paths"]]
            for name, r in rows.items()
        }
    )
