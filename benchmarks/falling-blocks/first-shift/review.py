"""Replay installed controllers on supplied cameras and locate the first unobserved step."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from install import EARLY, HERE, read
from decisions import load, packets
from nested import run as check_nested
from visibility import acknowledged, recording

ROLES = ("selected", "reveal", "descent", "combined", "trial")


def displacement(camera, frame, reader, pose, direction):
    if frame not in camera.timeline:
        return None
    cells = {(x, y) for y, x in camera.board_at(frame)}
    piece = cells - pose.pile
    if (not pose.pile <= cells or len(piece) != 4
            or reader.normalize(piece) != pose.shape):
        return None
    return (min(x for x, _ in piece) - pose.column) * direction


def replay(path, role, readers):
    camera = recording(path)
    info = camera.packets[0]["info"]
    reader = readers["combined" if role == "trial" else role]
    updated = readers["trial"]
    keys = reader.block_keys(info["controls"], info["description"])
    control = reader.BlockPlayer(keys)
    trial = updated.BlockPlayer(keys) if role in ("combined", "trial") else None
    events, walls = [], []
    for i, (obs, logged) in enumerate(packets(path)):
        obs.program = camera.packets[i]["program"]
        prior = control.horizontal_run
        old = control.decide(obs)
        cur = control.horizontal_run
        new = trial.decide(obs) if trial else old
        assert (new if role == "trial" else old) == logged, (path.name, obs.frame)
        if trial:
            assert (control.pile, control.previous_cells) == (trial.pile, trial.previous_cells)
        # Apply the same wait test to each historical controller's own plan.
        if not (cur and prior and prior.issued == 1 and cur.issued == 2
                and prior.last.column == cur.last.column and prior.last.row < cur.last.row
                and abs(cur.target - cur.last.column) == 1):
            assert old == new, (path.name, obs.frame, old, new)
            continue
        key, pos = cur.key, cur.last
        frame = obs.frame
        assert prior.target == cur.target and prior.key == key
        assert old == ("press_key", {"key": key})
        assert camera.turns[i-1]["key"] == key and acknowledged(camera.turns[i-1], camera.turns[i])
        assert control.grid is not None and not control.on_nested_grid
        width = len(control.grid.xs)
        dx = cur.target - pos.column
        inside = all(0 <= cur.target + dx + x < width for x, _ in pos.shape)
        guarded = updated.HorizontalRun.next_press(
            updated.HorizontalRun(**vars(prior)), obs, pos, cur.target, key, plain_width=width)
        assert (guarded is None) == inside
        if trial:
            assert new == (("skip", {}) if inside else old)
        if not inside:
            walls.append(frame)
            continue
        assert displacement(camera, frame, reader, pos, dx) == 0
        first = displacement(camera, frame + 1, reader, pos, dx)
        later = displacement(camera, frame + 5, reader, pos, dx)
        events.append(dict(frame=frame, key=key, current=pos.column, target=cur.target,
                           drop=pos.row - prior.last.row, requested=logged[0],
                           shift_at_50ms=first, shift_at_250ms=later, picture=camera.timeline[frame]))
    return dict(archive_sha256=sha256(path.read_bytes()).hexdigest(), replies=len(camera.turns),
                opportunities=len(events), at_target=sum(e["shift_at_50ms"] == 1 for e in events),
                overshoots=sum(e["shift_at_250ms"] == 2 for e in events),
                walls=walls, events=events)


def compare(sources, archived):
    sys.path.insert(0, str(sources["selected"]))
    pins = read(HERE / "protocol.json")
    readers = {}
    for role, folder in sources.items():
        assert sha256((folder / "falling_blocks.py").read_bytes()).hexdigest() == pins["modules"][role]
        readers[role] = load("player_" + role, folder)
    games = {}
    if archived:
        boards = {case: ROLES[:-1] for case in ("c", "d")}
    else:
        boards = {case: cfg["shift"] + cfg.get("reference", []) for case, cfg in pins["boards"].items()}
    for case, roles in boards.items():
        for role in roles:
            name = case + "-" + role
            path = (EARLY if archived else HERE) / (name + ".tar.xz")
            games[name] = replay(path, role, readers)
    report = dict(games=games)
    if archived:
        report["nested"] = check_nested(sources, HERE / "protocol.json")
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for role in ROLES:
        cli.add_argument(role, type=Path)
    cli.add_argument("--archived", action="store_true")
    cli.add_argument("--check", action="store_true")
    opts = cli.parse_args()
    report = compare({r: getattr(opts, r) for r in ROLES}, opts.archived)
    if opts.check:
        assert report == read(HERE / ("archive.json" if opts.archived else "controls.json"))
        print(sum(game["replies"] for game in report["games"].values()), "reproduced")
    else:
        print(json.dumps(report, indent=2))
