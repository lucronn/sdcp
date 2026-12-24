"""Project the two accepted key sequences on the hazard pixels available at each decision."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from original import HERE, CATALOG, digest, read, restore, rows


def occupied(mask, x, y, half):
    crop = mask.crop((x - half, y - half, x + half + 1, y + half + 1))
    return crop.histogram()[255]


def footprint(agent, obs, car, speed, mask, moves):
    x, y = car[:2]
    cadence = obs.info["grid_frames"]
    for frame in range(obs.frame, obs.frame + cadence):
        x, y = agent.track_position_at_tick(x, y, obs.program, frame)
    samples = []
    for i, keys in enumerate(moves, 1):
        tick = obs.frame + cadence + i - 1
        prog = [{"start_frame": tick, "end_frame": tick + 1, "keys": keys}]
        x, y = agent.track_position_at_tick(x, y, prog, tick)
        reference_y = y - round((cadence + i) * speed)
        samples.append(
            {
                "tick": tick,
                "center": [x, y],
                "source_y": reference_y,
                "orange_pixels": {
                    str(h): occupied(mask, x, reference_y, h) for h in (7, 8, 9)
                },
            }
        )
    return samples


def measure(race, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    if digest(Path(agent.__file__)) != read(HERE / "release.json")["agent"]:
        raise ValueError("Wrong contestant")
    targets = read(HERE / "choices.json")
    at = {c["frame"]: name for name, c in targets.items()}
    player = agent.Agent()
    catalog = None
    result = {}

    @lru_cache(maxsize=64)
    def jpeg(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("Damaged archived picture")
        return raw

    for packet in rows(race / "packets.jsonl"):
        catalog = packet.get(CATALOG, catalog)
        obs = SimpleNamespace(**restore(packet, catalog, jpeg))
        action = player.step(obs, catalog)
        if obs.frame not in at:
            continue
        name = at[obs.frame]
        target = targets[name]
        assert [action.tool, action.params] == target["initial"] and packet[
            "image"
        ] == target["image"]
        colors = agent.race_colors(agent.track_image(obs.image))
        mask = agent.confirmed_road_edges(colors.hazards, colors.mixed)
        car = agent.track_player(colors.car, colors.filled)
        assert list(car) == target["pictured_car"]
        speed = player.race_scroll.speed
        result[name] = {
            "frame": obs.frame,
            "car": list(car),
            "scroll_pixels_per_tick": speed,
            "pending_scroll_measurement": player.race_scroll.pending,
            "original": footprint(
                agent, obs, car, speed, mask, target["original_keys"]
            ),
            "trial": footprint(
                agent, obs, car, speed, mask, target["replacement_keys"]
            ),
        }
    if result.keys() != targets.keys():
        raise ValueError("Missing registered decision")
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("race", "source", "kit"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(
        json.dumps(
            measure(args.race.resolve(), args.source.resolve(), args.kit.resolve()),
            indent=2,
            allow_nan=False,
        )
    )
