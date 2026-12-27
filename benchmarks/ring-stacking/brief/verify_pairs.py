"""Verify the three fresh pairs on both hosts, optionally replaying Kaggle's actual return."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from play_pairs import CASES, HERE, PINS
from audit import inspect_recording, serializer
from record import digest, read
from stage import GOAL, CONTROLS
from replay import play, server


def replay_trial(archive, card, book, reader, kit):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        with tarfile.open(archive) as bundle:
            bundle.extractall(root, filter="data")
        with server(reader, kit, book, root / "server") as (client, listener):
            assert listener["notebook_sha256"] == digest(book)
            actions, check = play(client, (root / "game", card["decisions"]), StringIO())
        assert check["turns"] == check["matches_live"] == card["decisions"]
        packets = b"".join(bytes.fromhex(packet) for packet, _ in actions)
        assert sha256(packets).hexdigest() == card["request_digest"]
        encoded = json.dumps(actions, sort_keys=True, separators=(",", ":")).encode()
        return dict(verified=len(actions), request_and_action_sha256=sha256(encoded).hexdigest())


def inspect_pair(files, name, spec, serialize, kit, book, reader):
    manifest = json.loads(files.read(name + "-game.json"))
    assert manifest["default_viewport"] == spec["viewport"]
    assert manifest["default_minutes"] == spec["seconds"] / 60
    assert manifest["games"]["board"]["description"] == spec["setup"] + " " + GOAL
    assert manifest["games"]["board"]["controls"] == CONTROLS
    pair = {}
    for role in spec["order"]:
        with TemporaryDirectory() as directory:
            path = Path(files.extract(f"{role}-{name}.tar.gz", directory))
            card = inspect_recording(path, name, spec, PINS[role], serialize)
            pair[role] = card
            if book and role == "trial":
                pair["returned"] = replay_trial(path, card, book, reader, kit)
    old, new = pair["previous"], pair["trial"]
    pair["same_opening"] = (old["first_photo"], old["seed"]) == (new["first_photo"], new["seed"])
    pair["gain"] = new["completed"] and not old["completed"]
    pair["passed"] = (pair["same_opening"] and old["complete_schedule"] and new["complete_schedule"]
                      and new["minimum_met"] and new["game_drops"] == 2 ** spec["count"] - 1)
    return pair


def verify(directory, kit, book=None, reader=None):
    pins = read(HERE / "archives.json")
    repeat = pins["replacement"]
    assert (repeat["host"], repeat["case"], repeat["role"]) == ("mac", "five", "trial")
    assert digest(HERE / "mac-interrupted.log.txt") == repeat["error_log_sha256"]
    assert set(pins["games"]) == {"mac", "ubuntu"}
    assert pins["ubuntu"]["attempt"] == 1 and set(pins["ubuntu"]["artifacts"]) == set(CASES)
    for run in [pins["mac_build"], *pins["ubuntu"]["artifacts"].values()]:
        assert run["notebook"] == PINS["trial"]["notebook"]
        assert run["installed_tests"] == PINS["trial"]["installed_tests"]
    if book:
        receipt = read(HERE / "hosted.json")
        assert digest(book) == receipt["returned_sha256"]
        assert receipt["status"] == "COMPLETE" and receipt["release_notebook"] == PINS["trial"]["notebook"]
        assert digest(reader / "practice_notebook.py") == read(HERE.parent / "requested-count/controls.json")["reader"]
        sys.path.insert(0, str(reader))

    serialize = serializer(kit)
    hosts = {}
    for host, pin in pins["games"].items():
        path = directory / pin["name"]
        assert digest(path) == pin["sha256"] and path.stat().st_size == pin["bytes"]
        with ZipFile(path) as files:
            hosts[host] = {name: inspect_pair(files, name, spec, serialize, kit, book, reader)
                           for name, spec in CASES.items()}
    passed = all(all(case["passed"] for case in pairs.values()) and any(case["gain"] for case in pairs.values())
                 for pairs in hosts.values())
    return dict(trial=PINS["trial"]["notebook"], hosts=hosts, practice_passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--returned", nargs=2, type=Path, metavar=("NOTEBOOK", "READER"))
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    sources = [p.resolve() for p in args.returned] if args.returned else []
    result = verify(args.directory.resolve(), args.kit.resolve(), *sources)
    print(json.dumps(result, indent=2, allow_nan=False))
