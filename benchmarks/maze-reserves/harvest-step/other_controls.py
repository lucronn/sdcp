"""Verify unchanged games strictly and report changed maze commands on the original cameras."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
RINGS = BENCH / "ring-stacking/brief"
sys.path.insert(0, str(RINGS))
import replay as rings
from rehearse import digest, play, read, server


def fingerprint(entries):
    encoded = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()


def maze(client, camera, reference):
    log = StringIO()
    replies, report = play(client, camera, log)
    turns = list(map(json.loads, log.getvalue().splitlines()))
    before = [(key, recorded) for _, key, recorded, _ in turns]
    changes = [dict(frame=frame, request=key, selected=recorded, trial=trial)
               for frame, key, recorded, trial in turns if recorded != trial]
    original = fingerprint(before)
    assert original == reference["request_and_action_sha256"]
    assert len(turns) == report["turns"] == 149
    assert report["matches_live"] + len(changes) == len(turns)
    return replies, dict(requests=len(turns), matching=report["matches_live"], changes=changes,
                         selected_sha256=original, trial_sha256=fingerprint(replies))


def mixed(notebook, reader, kit, archives, public, larger):
    identity = digest(notebook)
    control = read(rings.PRIOR / "controls.json")
    assert digest(reader / "practice_notebook.py") == control["reader"]
    verified = {}
    starters = {}
    with TemporaryDirectory() as directory:
        root = Path(directory)
        cameras = rings.recordings(archives, public, root)
        assert cameras.keys() == control["games"].keys()
        with server(reader, kit, notebook, root / "server") as (client, listener):
            assert listener["notebook_sha256"] == identity
            for name, camera in cameras.items():
                row = control["games"][name]
                assert camera[1] == row["verified_requests"] == row["matching_controls"] == row["matching_archived_controls"]
                if name == "blarglike":
                    actions, maze_result = maze(client, camera, row)
                else:
                    actions = rings.checked_actions(client, name, camera, row, verified)
                if name in rings.STARTERS:
                    starters[name] = actions
            rings.verify_starter_requests(starters)
    large = read(rings.PRIOR / "serialized-replay.json")
    for name, camera, requests, output in rings.large_recordings(larger, control["candidate"]):
        with server(reader, kit, notebook, output) as (client, listener):
            assert listener["notebook_sha256"] == identity
            actions = rings.checked_actions(client, name, camera, large["games"][name], verified)
        assert sha256(b"".join(bytes.fromhex(key) for key, _ in actions)).hexdigest() == requests
    previous = read(RINGS / "returned-controls.json")
    expected = previous["games"]
    maze_original = expected.pop("blarglike")
    assert maze_result["selected_sha256"] == maze_original["request_and_action_sha256"]
    assert verified == expected
    count = sum(game["verified"] for game in verified.values())
    assert count + maze_result["requests"] == previous["matched"]
    return dict(notebook=identity, unchanged=count, games=verified, maze=maze_result)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("notebook", "reader", "kit", "rings", "starters", "larger"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--receipt", type=Path, help="Serialization or hosted receipt for this release")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with checks enabled")
    released = read(HERE / "package.json")["notebook"]
    expected = released
    if args.receipt:
        receipt = read(args.receipt)
        if "upload_sha256" in receipt:
            assert receipt["released_sha256"] == released
            expected = receipt["upload_sha256"]
        else:
            assert receipt["release_notebook"] == released and receipt["status"] == "COMPLETE"
            expected = receipt["returned_sha256"]
    assert digest(args.notebook) == expected
    sys.path[:0] = [str(args.kit), str(args.reader)]
    report = mixed(args.notebook, args.reader, args.kit, args.rings, args.starters, args.larger)
    if args.receipt:
        controls = read(HERE / "controls.json")
        assert controls["notebook"] == released and report == dict(controls["mixed"], notebook=expected)
    print(json.dumps(report, indent=2))
