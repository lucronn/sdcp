"""Replay the frozen driver and find actual four-down replies changed by a pictured edge."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-cap"))
from race_packets import CATALOG, restore


def read(path):
    return json.loads(path.read_bytes())


def scan(race, *, parent_packets=False):
    import agent

    runner = agent.Agent()
    separate = agent.separate_descending_car
    events = []
    descents = 0
    catalog = None

    @lru_cache(maxsize=64)
    def photograph(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    def followed(directions, marks, fringe, player, obs, speed):
        nonlocal descents
        if directions and all(move == 4 for move in directions):
            descents += 1
        updated = separate(directions, marks, fringe, player, obs, speed)
        if tuple(updated) != tuple(directions):
            assert tuple(directions) == (4,) * obs.info["grid_frames"]
            x, y, _ = player
            for tick in range(obs.frame, obs.frame + len(directions)):
                x, y = agent.track_position_at_tick(x, y, obs.program, tick)
            row = y - len(directions) * speed
            right = updated[0] == 2
            (near,) = [
                b
                for b in marks
                if 0 < b[0]
                and b[2] < fringe.width
                and b[1] < row + 8
                and b[3] > row - 8
                and abs(x - 8 - b[2] if right else x + 8 - b[0]) <= 1
            ]
            events.append(
                dict(
                    frame=obs.frame,
                    image=sha256(obs.image).hexdigest(),
                    car=list(player),
                    next_center=[x, y],
                    scroll=speed,
                    orange=list(near),
                    side="right" if right else "left",
                    original=list(directions),
                    changed=list(updated),
                )
            )
        return updated

    turns = 0
    with (
        patch.object(agent, "separate_descending_car", followed),
        (race / "packets.jsonl").open("rb") as packets,
        (race / "turns.jsonl").open("rb") as replies,
    ):
        for payload, reply in zip(packets, replies, strict=True):
            packet, turn = json.loads(payload), json.loads(reply)
            catalog = packet.get(CATALOG, catalog)
            obs = SimpleNamespace(**restore(packet, catalog, photograph))
            assert (obs.frame, packet["image"]) == (turn["frame"], turn["image_sha256"])
            before = len(events)
            action = runner.step(obs, catalog)
            actual = [turn["tool"], turn["params"]]
            if parent_packets and len(events) > before:
                assert actual == [
                    "sequence",
                    {
                        "steps": agent.race_key_steps(
                            [["ArrowDown"]] * obs.info["grid_frames"]
                        )
                    },
                ]
                assert [action.tool, action.params] != actual
            else:
                assert [action.tool, action.params] == actual, (race, obs.frame)
            turns += 1
    assert turns == 599
    return dict(turns=turns, pure_descents_considered=descents, events=events)


def history(root):
    previous = HERE.parent / "narrow-edge-width"
    courses = read(previous / "courses.json")
    groups = {**courses["primary"], **courses["unseen"]}
    manifest = read(previous / "archives.json")["groups"]["roads"]
    out = {}
    for road, seed in groups.items():
        race = root / road / (road + "-release")
        assert (
            read(race / "practice.json")["notebook_sha256"]
            == read(HERE / "release.json")["notebook"]
        )
        assert read(root / road / "release-audit.json")["complete"]
        out[road] = dict(
            seed=seed,
            archive=manifest[road]["sha256"],
            **scan(race, parent_packets=True),
        )
    return out


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("roads", "candidate", "kit"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sys.path[:0] = [str(args.candidate.resolve()), str(args.kit.resolve())]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    report = history(args.roads)
    path = HERE / "earlier-roads.json"
    if args.check:
        assert report == read(path)
    else:
        path.write_text(json.dumps(report, indent=2) + "\n")
    for road, row in report.items():
        print(
            road,
            row["seed"],
            len(row["events"]),
            [e["frame"] for e in row["events"]][:15],
        )
