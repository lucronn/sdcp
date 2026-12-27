"""Replay the earlier contest selection only while its actions agree with the trial camera."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32

from play_pairs import CASES, HERE, PINS
from audit import serializer
from camera_replay import camera_turns
from record import digest, read
from replay import server
from stage import CONTROLS, GOAL

SELECTION = read(HERE.parents[1] / "racing-health/visible-bottom/selection.json")


def prepare(notebook, reader, kit):
    if digest(notebook) != SELECTION["notebook"] or notebook.stat().st_size != SELECTION["size"]:
        raise ValueError("Expected the selected visible-racing-bottom notebook")
    controls = read(HERE.parent / "requested-count/controls.json")
    if digest(reader / "practice_notebook.py") != controls["reader"]:
        raise ValueError("Unexpected practice reader")
    sys.path.insert(0, str(reader))
    return serializer(kit)


def compare(client, folder, spec, steps, serialize):
    from kaggle_evaluation.gga_gateway import _parse_action

    matched = 0
    for turn, context, obs, _, request in camera_turns(folder, steps, serialize):
        frame = turn["frame"]
        info = obs["info"]
        if not (frame == (matched + 1) * 4 and turn["seconds"] == frame / 20
                and info["fps"] == 20 and info["grid_frames"] == 4
                and [info["width"], info["height"]] == spec["viewport"]
                and info["description"] == spec["setup"] + " " + GOAL and info["controls"] == CONTROLS):
            raise ValueError(f"Unexpected camera or instructions at frame {frame}")
        reply = client.send("predict", request)
        if (not isinstance(reply, dict) or not isinstance(reply.get("tool"), str)
                or (reply.get("meta") or {}).get("error")):
            raise ValueError(f"Invalid notebook action at frame {frame}")
        selected = list(_parse_action(reply))
        trial = [turn["tool"], turn["params"]]
        if selected != trial:
            # The next picture and receipt are consequences of a different action.
            difference = dict(frame=frame, wire_sha256=context["wire_sha256"],
                              image_sha256=turn["image_sha256"], selected=selected, trial=trial)
            return dict(matched_prefix=matched, full_match=False, first_difference=difference)
        matched += 1
    if matched != steps:
        raise ValueError("Incomplete recording")
    return dict(matched_prefix=matched, full_match=True, first_difference=None)


def replay_camera(archive, case, notebook, reader, kit, serialize):
    spec = CASES[case]
    steps = len(range(4, spec["seconds"] * 20, 4))
    with TemporaryDirectory() as directory:
        root = Path(directory)
        with tarfile.open(archive) as recording:
            recording.extractall(root, filter="data")
        folder = root / "game"
        run = read(folder / "practice.json")
        grid = run["decision_grid"]
        if not (run["notebook_sha256"] == PINS["trial"]["notebook"]
                and run["source_sha256"] == PINS["trial"]["agent"]
                and run["game"] == "board" and run["game_s"] == spec["seconds"]
                and run["practice_date"] == spec["day"] and run["practice_seed_salt"] == spec["salt"]
                and run["seed"] == crc32((spec["salt"] + ":board").encode())
                and run["steps"] == grid["observed_points"] == steps and grid["unobserved_points"] == 0
                and grid["first_frame"] == grid["grid_frames"] == 4 and grid["last_frame"] == steps * 4):
            raise ValueError(f"Unexpected trial notebook or schedule for {case}")
        with server(reader, kit, notebook, root / "server") as (client, listener):
            if listener["notebook_sha256"] != SELECTION["notebook"]:
                raise ValueError("Different notebook started")
            result = compare(client, folder, spec, steps, serialize)
        return dict(archive_sha256=digest(archive), scheduled=steps, **result)


def replay(directory, notebook, reader, kit):
    serialize = prepare(notebook, reader, kit)
    archives = read(HERE / "archives.json")["games"]
    games = {}
    for host in ("mac", "ubuntu"):
        pin = archives[host]
        path = directory / pin["name"]
        if digest(path) != pin["sha256"]:
            raise ValueError(f"Different game archive for {host}")
        games[host] = {}
        with ZipFile(path) as files, TemporaryDirectory() as scratch:
            for case in CASES:
                archive = Path(files.extract(f"trial-{case}.tar.gz", scratch))
                games[host][case] = replay_camera(archive, case, notebook, reader, kit, serialize)
    return dict(selected=SELECTION["notebook"], trial=PINS["trial"]["notebook"], hosts=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("directory", "notebook", "reader", "kit"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    print(json.dumps(replay(**vars(cli.parse_args())), indent=2))
