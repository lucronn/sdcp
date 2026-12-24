"""Give the packaged entrant the first 99 actual cameras from each previous host."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAST = HERE.parent / "break-the-five-crash-loop"
sys.path.insert(0, str(LAST))
from measure import read, save
from swap_race_cameras import action, camera


def compare(paths):
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    prototype = read(LAST / "first-turn/fractional-fill.json")
    exchange = read(LAST / "first-turn/camera-exchange.json")
    rows = {}
    for host, path in paths.items():
        frames = camera(path)
        recorded = {
            t["frame"]: [t["tool"], t["params"]]
            for t in map(json.loads, (path / "turns.jsonl").read_text().splitlines())
        }
        driver = agent.Agent()
        differences = []
        tick = exchange["first_different_request"]
        for frame in range(4, tick + 1, 4):
            packet, tools = frames(frame)
            choice = action(driver, packet, tools)
            if choice != recorded[frame]:
                differences.append(frame)
        image = agent.track_image(packet["image"])
        colors = agent.race_colors(image)
        binary = agent.track_player(colors.car, colors.filled)
        measured = agent.fractional_car_health(image, binary, colors.hazards)
        assert abs(measured[2] - prototype[host]["fractional_fill"]) < 1e-12
        assert choice == prototype[host]["fractional_reply"]
        rows[host] = dict(
            frame=tick,
            image=sha256(packet["image"]).hexdigest(),
            binary=binary[2],
            fractional=measured[2],
            changed_through_frame=differences,
            reply=choice,
        )
    return rows


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("ubuntu", "mac", "player", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    sys.path[:0] = [str(a.player.resolve()), str(a.kit.resolve())]
    result = compare({"ubuntu": a.ubuntu, "mac": a.mac})
    if a.write:
        save(HERE / "recorded-turn.json", result)
    elif result != read(HERE / "recorded-turn.json"):
        raise ValueError("Recorded cameras gave different readings or replies")
    print(result)
