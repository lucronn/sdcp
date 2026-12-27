"""Replay one notebook on the four original boards, four public games and four larger stacks."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

PRIOR = Path(__file__).resolve().parents[1] / "requested-count"
sys.path.insert(0, str(PRIOR))
from controls import STARTERS, recordings, verify_starter_requests
from rehearse import digest, play, read, server


def checked_actions(client, name, camera, expected, games):
    actions, result = play(client, camera, StringIO())
    if result["matches_live"] != result["turns"]:
        raise ValueError(f"{name} matched {result['matches_live']} of {result['turns']} recorded actions")
    encoded = json.dumps(actions, sort_keys=True, separators=(",", ":")).encode()
    checksum = sha256(encoded).hexdigest()
    if checksum != expected["request_and_action_sha256"]:
        raise ValueError(f"Request or command changed in {name}")
    games[name] = dict(verified=len(actions), request_and_action_sha256=checksum)
    print(name, len(actions), file=sys.stderr, flush=True)
    return actions


def large_recordings(directory, original_book):
    """Open the same per-game recordings used by the earlier wire replay."""
    results = read(PRIOR / "results.json")
    archives = read(PRIOR / "archives.json")["games"]
    for host in ("mac", "ubuntu"):
        pin = archives[host]
        path = directory / pin["name"]
        if path.stat().st_size != pin["bytes"] or digest(path) != pin["sha256"]:
            raise ValueError(f"Different recording archive on {host}")
        with ZipFile(path) as files:
            for case in ("five", "six"):
                name = f"{host}-{case}"
                card = results[host]["trial-" + case]
                with TemporaryDirectory() as scratch:
                    root = Path(scratch)
                    archive = Path(files.extract(f"trial-{case}.tar.gz", root))
                    if digest(archive) != card["archive_sha256"]:
                        raise ValueError(f"Different camera for {name}")
                    with tarfile.open(archive) as recording:
                        recording.extractall(root, filter="data")
                    folder = root / "game"
                    run = read(folder / "practice.json")
                    if not (run["notebook_sha256"] == original_book == card["notebook"]
                            and run["steps"] == card["decisions"] and card["minimum_met"]):
                        raise ValueError(f"Expected the original minimum-move solution for {name}")
                    yield name, (folder, card["decisions"]), card["request_digest"], root / "server"


def replay(notebook, reader, kit, ring_archives, mixed, large_archives):
    controls = read(PRIOR / "controls.json")
    if digest(reader / "practice_notebook.py") != controls["reader"]:
        raise ValueError("Unexpected practice reader")
    sys.path[:0] = [str(kit), str(reader)]
    identity = digest(notebook)
    games = {}
    # The published controls used a single participant across all eight small games.
    with TemporaryDirectory() as directory:
        root = Path(directory)
        cameras = recordings(ring_archives, mixed, root)
        if cameras.keys() != controls["games"].keys():
            raise ValueError("Incomplete set of original recordings")
        with server(reader, kit, notebook, root / "server") as (client, listener):
            if listener["notebook_sha256"] != identity:
                raise ValueError("Participant started with a different notebook")
            starters = {}
            for name, camera in cameras.items():
                row = controls["games"][name]
                if not (camera[1] == row["verified_requests"] == row["matching_controls"]
                        == row["matching_archived_controls"]):
                    raise ValueError(f"Incomplete controls for {name}")
                actions = checked_actions(client, name, camera, row, games)
                if name in STARTERS:
                    starters[name] = actions
            verify_starter_requests(starters)
    public = sum(games[name]["verified"] for name in STARTERS)
    rings = sum(games[name]["verified"] for name in cameras if name not in STARTERS)
    if (rings, public) != (896, 596):
        raise ValueError("Incomplete ring or starter replay")

    # Each of the larger stacks originally started with a fresh participant.
    large = read(PRIOR / "serialized-replay.json")
    for name, camera, requests, output in large_recordings(large_archives, controls["candidate"]):
        with server(reader, kit, notebook, output) as (client, listener):
            if listener["notebook_sha256"] != identity:
                raise ValueError("Participant started with a different notebook")
            actions = checked_actions(client, name, camera, large["games"][name], games)
        packets = b"".join(bytes.fromhex(packet) for packet, _ in actions)
        if sha256(packets).hexdigest() != requests or games[name] != large["games"][name]:
            raise ValueError(f"Different request sequence or length for {name}")
    larger = sum(games[name]["verified"] for name in large["games"])
    if not larger == large["matched"] == 1846:
        raise ValueError("Incomplete larger stack replay")
    return dict(notebook=identity, reader=controls["reader"], games=games, ring_controls=rings,
                starter_controls=public, larger_controls=larger, matched=rings + public + larger)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("notebook", "reader", "kit", "ring_archives", "mixed", "large_archives"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    print(json.dumps(replay(**vars(cli.parse_args())), indent=2))
