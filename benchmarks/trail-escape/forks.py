"""Replay pinned organizer cameras and measure the exits visible at recorded Snake forks."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


ARCHIVES = {
    "wide": "ccd26e6dcf5cd9de122ca36ffff83a29e7c3a21f82486483e1216fb597c776c5",
    "fresh": "fbaefa55c079b6faac998c7febc0a7aa7bbb1d238ec3008689b293e14348657d",
    "holdout": "f6350cbf68e05c9e80a7de5d66442282081a219f49df92d23b808e263d0c2c6a",
}
PIVOTS = {"wide": (10592, 10624), "fresh": (), "holdout": (8652,)}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_player(installed, notebook):
    modules = {}
    for cell in json.loads(notebook.read_bytes())["cells"]:
        header, _, code = "".join(cell["source"]).partition("\n")
        if header.startswith("%%writefile ") and header.endswith(".py"):
            name = header.split()[1]
            assert Path(name).name == name and name not in modules
            assert (installed / name).read_bytes() == code.encode(), name
            modules[name] = digest(installed / name)
    return dict(notebook=digest(notebook), checked_modules=len(modules),
                agent=modules["agent.py"], growing_trail=modules["growing_trail.py"])


def head(pictures, frame):
    cells, _ = pictures.pose(frame)
    earlier, _ = pictures.pose(frame - 4)
    (entered,) = cells - earlier
    return entered


def calibration(pictures, rows, frame):
    """Use only earlier accepted, isolated turns and their photographed responses."""
    from observed_openings import KEYS, neighbor

    samples = []
    for tick in range(frame - 8, 8, -4):
        if rows[tick]["tool"] != "press_key" or rows[tick - 4]["tool"] != "skip":
            continue
        path = [head(pictures, t) for t in range(tick - 4, tick + 9, 4)]
        key = rows[tick]["params"]["key"]
        (direction,) = (i for i in range(4) if neighbor(path[0], i) == path[1])
        assert path[2] == neighbor(path[1], direction)
        assert key != KEYS[direction] and path[3] == neighbor(path[2], KEYS.index(key))
        samples.append(dict(frame=tick, key=key, receipt=rows[tick + 4]["previous"],
                            heads=path, straight_steps=1))
        if len(samples) == 2:
            return samples[::-1]
    raise ValueError(f"Missing turn calibration at {frame}")


def following_reset(pictures, frame):
    previous, _ = pictures.pose(frame)
    for tick in range(frame + 1, max(pictures.timeline) + 1):
        current, _ = pictures.pose(tick)
        if len(previous) >= 4 and len(current) == 1:
            return dict(frame=tick, seconds=tick / 20, previous_length=len(previous),
                        length=len(current), before=pictures.timeline[tick - 1],
                        after=pictures.timeline[tick])
        previous = current
    return None


def fork(pictures, rows, frame, player):
    # These published picture and flood-fill helpers are independent of the contestant.
    from observed_openings import KEYS, empty_region, neighbor

    samples = calibration(pictures, rows, frame)
    earlier, _ = pictures.pose(frame - 4)
    cells, food = pictures.pose(frame)
    previous, current = head(pictures, frame - 4), head(pictures, frame)
    (heading,) = (i for i in range(4) if neighbor(previous, i) == current)
    emptied = earlier - cells
    vacated = next(iter(emptied)) if len(emptied) == 1 and len(earlier) == len(cells) else None
    assert rows[frame - 4]["tool"] == rows[frame]["tool"] == "skip"
    committed = neighbor(current, heading)
    assert committed not in cells and committed == head(pictures, frame + 4)
    assert neighbor(committed, heading) == head(pictures, frame + 8)
    occupied = cells | {committed}
    exits = {}
    for direction in (heading, (heading + 1) % 4, (heading - 1) % 4):
        step = neighbor(committed, direction)
        region = empty_region(step, occupied)
        exits[KEYS[direction]] = dict(step=step, space=len(region), food=food in region,
                                      vacated=vacated in region)
    assert player.wrap and tuple(player.keys) == KEYS
    assert (player.body, player.head, player.heading, player.food) == (cells, current, heading, food)
    assert player.vacated == vacated
    poses = []
    for tick in range(frame - 4, frame + 9, 4):
        body, target = pictures.pose(tick)
        poses.append(dict(frame=tick, picture=pictures.timeline[tick], length=len(body),
                          head=head(pictures, tick), food=target, body=sorted(body)))
    return dict(calibration=samples, measured_delay=player.timing.measured_steps(),
                delay_samples=list(player.timing.samples), poses=poses, wrap=True,
                heading=KEYS[heading], committed=committed, vacated=vacated,
                food=food, food_route=any(exit_["food"] for exit_ in exits.values()),
                exits=exits, historical_reset=following_reset(pictures, frame))


def replay(archive, name):
    from agent import Agent
    from archived_trail_player import gateway_observations
    from observed_openings import Pictures, contents

    assert digest(archive) == ARCHIVES[name], archive
    files = contents(archive)
    run = json.loads(files["practice.json"])
    assert run["game_s"] == 600 and run["steps"] == 2999
    assert run["agent_errors"] == run["refused"] == run["dropped"] == 0
    rows = {row["frame"]: row for row in map(json.loads, files["turns.jsonl"].splitlines())}
    assert list(rows) == list(range(4, 12000, 4))
    info = json.loads(files["pictures.json"])[0]["info"]
    assert info["fps"] == 20 and info["grid_frames"] == 4 and "wraps" in info["description"]
    pictures = Pictures(files, (info["width"], info["height"]))
    assert list(pictures.timeline) == list(range(1, 11997))
    catalog, observations = gateway_observations(files)
    player = Agent()
    differences, pivots = [], []
    for frame, (obs, row) in zip(rows, observations, strict=True):
        assert frame == obs.frame
        if frame > 4:
            ack = row["previous"]
            assert ack["ok"] is True and ack["tool"] == rows[frame - 4]["tool"]
            assert not any(ack.get(k) for k in ("error", "notice", "dropped", "replaced"))
            assert frame - 4 < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == frame
        reply = player.step(obs, catalog)
        changed = (reply.tool, reply.params) != (row["tool"], row["params"])
        if not changed and frame not in PIVOTS[name]:
            continue
        turn = dict(frame=frame, seconds=obs.elapsed_s, picture=row["image_sha256"],
                    recorded=dict(tool=row["tool"], params=row["params"]),
                    replay=dict(tool=reply.tool, params=reply.params),
                    previous_receipt=row["previous"],
                    recorded_receipt=rows.get(frame + 4, {}).get("previous"))
        if changed:
            differences.append(turn)
        if frame in PIVOTS[name]:
            pivots.append(dict(**turn, **fork(pictures, rows, frame, player.unfamiliar.trail)))
    return dict(archive=ARCHIVES[name], seed=run["seed"], historical_notebook=run["notebook_sha256"],
                decisions=len(rows), receipts=len(rows) - 1, matched=len(rows) - len(differences),
                changed=len(differences), differences=differences, pivots=pivots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "benchmarks", "notebook", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    trail = args.benchmarks.resolve() / "growing-trail"
    installed, kit = args.installed.resolve(), args.kit.resolve()
    player = verify_player(installed, args.notebook)
    html = digest(kit / "assets/field.html")
    assert html == json.loads((trail / "protocol.json").read_bytes())["asset_sha256"]
    sdk = {str(p.relative_to(kit)): digest(p) for root in ("gga", "kaggle_evaluation")
           for p in sorted((kit / root).rglob("*.py"))}
    # Load the historical scorer first. It prepends its own benchmark tree to sys.path.
    sys.path.insert(0, str(trail / "vacated"))
    import observed_openings
    sys.path[:0] = [str(installed), str(kit)]
    import agent
    import growing_trail
    from gga import protocol

    assert Path(agent.__file__).resolve() == installed / "agent.py"
    assert Path(growing_trail.__file__).resolve() == installed / "growing_trail.py"
    assert Path(protocol.__file__).resolve() == kit / "gga/protocol.py"
    games = {name: replay(trail / "vacated" / f"trial-{name}.tar.xz", name) for name in ARCHIVES}
    totals = {key: sum(game[key] for game in games.values())
              for key in ("decisions", "receipts", "matched", "changed")}
    report = dict(player=player, html=html, sdk_python_files=sdk, registry=digest(kit / "games.json"),
                  evidence="Fixed cameras and historical receipts. Survival after alternate actions is unmeasured.",
                  totals=totals, games=games)
    if str(args.output) == "-":
        print(json.dumps(report, indent=2))
    else:
        with args.output.open("x") as stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")
        print(json.dumps(totals))


if __name__ == "__main__":
    main()
