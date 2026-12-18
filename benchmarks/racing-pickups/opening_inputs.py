"""Capture a matching short organizer opening and replay the first differing move."""

import argparse
import copy
import json
import os
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from optics import HERE

REFERENCE = HERE / "races/a/parent"
sys.path.insert(0, str(HERE.parent / "racing-reserve"))
from check import lines, read


def evidence():
    result = []
    for label in ("parent", "candidate"):
        path = HERE / "races/a" / label / "turns.jsonl.gz"
        result.append({r["frame"]: r for r in lines(path)})
    return result


def capture(args):
    project, kit, run, notebook = map(
        Path.resolve, (args.project, args.official, args.run, args.notebook)
    )
    sys.path[:0] = [str(project), str(kit)]

    ids = read(HERE / "identity.json")
    assert sha256(notebook.read_bytes()).hexdigest() == ids["parent"]
    base, trial = evidence()
    end = next(
        f
        for f, a in base.items()
        if [a["tool"], a["params"]] != [trial[f]["tool"], trial[f]["params"]]
    )
    minutes = (end + 8) / 1200
    os.environ.update(
        GGA_ROOT=str(kit),
        GGA_HEADLESS="1",
        GGA_GAMES="off_line",
        GGA_MINUTES=str(minutes),
        GGA_SEED_SALT="sdcp-pickups-a-20261218",
    )
    import practice_notebook as practice
    from kaggle_evaluation import gga_gateway

    destination = args.destination.resolve()
    destination.mkdir(parents=True, exist_ok=False)
    opening = {
        sha256(p.read_bytes()).hexdigest(): p
        for p in (REFERENCE / "opening").glob("*.jpg")
    }
    extra = destination / "strips"
    extra.mkdir()

    def picture(data):
        digest = sha256(data).hexdigest()
        if digest not in opening and not (extra / (digest + ".jpg")).exists():
            (extra / (digest + ".jpg")).write_bytes(data)
        return digest

    packets = []
    original = gga_gateway.GGAGateway._observation_request

    def capture_request(gateway, observation, tools):
        frame = observation["frame"]
        if frame <= end:
            photo = picture(observation["image"])
            assert photo == base[frame]["image_sha256"] == trial[frame]["image_sha256"]
            record = {
                k: observation[k]
                for k in (
                    "frame",
                    "elapsed_s",
                    "program",
                    "held",
                    "last_action",
                    "info",
                )
            }
            record.update(
                image=photo, frames=[[t, picture(j)] for t, j in observation["frames"]]
            )
            packets.append(record)
        return original(gateway, observation, tools)

    with patch.object(gga_gateway.GGAGateway, "_observation_request", capture_request):
        practice.practice(
            SimpleNamespace(
                notebook=notebook,
                output=run,
                games="off_line",
                minutes=minutes,
                practice_date=practice.practice_day("2026-10-27"),
                hash_frames=True,
                profile_decisions=True,
                reuse_tool_catalog=True,
            ),
            kit,
        )
    raw = {
        r["frame"]: r
        for r in map(json.loads, (run / "turns.jsonl").read_bytes().splitlines())
    }
    assert [r["frame"] for r in packets] == list(range(4, end + 1, 4))
    for r in packets:
        f = r["frame"]
        for key in ("image_sha256", "tool", "params"):
            assert raw[f][key] == base[f][key]
        stable = ("tool", "frame", "ok", "error", "dropped")
        assert all(
            r["last_action"].get(k) == base[f]["previous"].get(k) for k in stable
        )
    (destination / "packets.json").write_text(
        json.dumps(packets, indent=2, allow_nan=False) + "\n"
    )


def replay(runtime, official, folder, mode):
    sys.path[:0] = [str(runtime.resolve()), str(official.resolve())]
    import agent

    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == read(HERE / "identity.json")[mode + "_agent"]
    )
    rows = evidence()[mode == "candidate"]
    driver = agent.Agent()
    photos = {
        sha256(p.read_bytes()).hexdigest(): p
        for p in (REFERENCE / "opening").glob("*.jpg")
    }
    for p in (folder / "strips").glob("*.jpg"):
        assert sha256(p.read_bytes()).hexdigest() == p.stem
        photos[p.stem] = p
    packets = read(folder / "packets.json")
    output = {}
    for record in packets:
        fields = dict(record)
        fields["image"] = photos[fields["image"]].read_bytes()
        fields["frames"] = [
            (t, photos[digest].read_bytes()) for t, digest in record["frames"]
        ]
        obs = SimpleNamespace(**fields)
        reference = rows[obs.frame]
        assert sha256(obs.image).hexdigest() == reference["image_sha256"]
        snapshot = copy.deepcopy(driver.race_scroll)
        action = driver.step(obs, [])
        assert [action.tool, action.params] == [reference["tool"], reference["params"]]
        if record is packets[-1] and mode == "candidate":
            colors = agent.race_colors(agent.track_image(obs.image))
            player = agent.track_player(colors.car, colors.filled)
            filtered = agent.racing_pickup_bodies(colors.pickups, player)
            x, y, _ = player
            before = colors.pickups.copy()
            before.paste(0, (x - 8, y - 8, x + 9, y + 9))
            # This region surrounds the particles in the scored picture, away from the other blue square.
            box = (105, 123, 149, 171)
            restored = filtered.copy()
            restored.paste(before.crop(box), box)
            with patch.object(agent, "racing_pickup_bodies", return_value=restored):
                change = agent.race_action(obs, snapshot)
            base = evidence()[0][obs.frame]
            assert [change.tool, change.params] == [base["tool"], base["params"]]
            output = dict(
                region=box,
                blue=before.crop(box).histogram()[255],
                supported=filtered.crop(box).histogram()[255],
                action=[action.tool, action.params],
                restored=[change.tool, change.params],
            )
    return dict(
        mode=mode,
        decisions=len(packets),
        through=packets[-1]["frame"],
        last_picture=packets[-1]["image"],
        **output,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    cap = cmds.add_parser("capture")
    for name in ("project", "official", "notebook", "run", "destination"):
        cap.add_argument(name, type=Path)
    rep = cmds.add_parser("replay")
    for name in ("runtime", "official", "folder"):
        rep.add_argument(name, type=Path)
    rep.add_argument("mode", choices=("parent", "candidate"))
    args = parser.parse_args()
    if args.command == "capture":
        capture(args)
    else:
        print(
            json.dumps(
                replay(args.runtime, args.official, args.folder, args.mode), indent=2
            )
        )
