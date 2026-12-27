"""Replay one notebook against the first attempts used in the racing qualification."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from zipfile import Path as CameraPath

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "stripe-followup"), str(HERE.parents[1] / "unfamiliar-paddle")]
from camera_replay import camera_turns, participant, read
from check_finish import paired_cameras


def replay_game(case, expected, book, identity, reader, kit, *, maze_trace=None):
    from kaggle_evaluation.gga_gateway import _parse_action

    folder = HERE / "results" / case
    game = "off_line" if folder.is_dir() else case
    if game != "off_line":
        folder = HERE / "results/starters"
    archive = read(folder / f"{game}-archive.json")
    trial = read(folder / f"trial-{game}.json")
    assert archive["sha256"] == expected["archive"]
    assert trial["notebook"] == read(HERE / "package.json")["notebook"]
    assert trial["decisions"] == expected["verified"] == (2999 if game == "off_line" else 149)
    count = 0
    digest = sha256()
    with TemporaryDirectory() as temporary, paired_cameras(archive) as pictures:
        camera = CameraPath(pictures, at=f"trial/{game}/")
        assert read(camera / "practice.json")["notebook_sha256"] == trial["notebook"]
        with participant(reader, kit, book, Path(temporary) / "server") as (client, started):
            assert started == identity
            requests = camera_turns(camera, trial["decisions"], client.serialize_request)
            for turn, context, _, _, request in requests:
                reply = client.send("predict", request)
                if not isinstance(reply, dict) or (reply.get("meta") or {}).get("error"):
                    raise ValueError(f"Invalid reply on {case} at frame {turn['frame']}")
                action = list(_parse_action(reply))
                recorded = [turn["tool"], turn["params"]]
                if game == "blarglike" and maze_trace is not None:
                    maze_trace.append(dict(frame=turn["frame"], request=context["wire_sha256"],
                                           selected=recorded, trial=action))
                elif action != recorded:
                    raise ValueError(f"Different command on {case} at frame {turn['frame']}")
                entry = [context["wire_sha256"], recorded]
                line = json.dumps(entry, sort_keys=True, separators=(",", ":"))
                digest.update((line + "\n").encode())
                count += 1
    assert count == trial["decisions"]
    assert digest.hexdigest() == expected["request_and_action_sha256"]
    return dict(verified=count, archive=archive["sha256"], request_and_action_sha256=digest.hexdigest())


def replay(book, reader, kit, *, trace_maze=False):
    sys.path[:0] = [str(kit), str(reader)]
    identity = sha256(book.read_bytes()).hexdigest()
    qualification = read(HERE / "results/qualification.json")
    assert qualification["qualified"]
    assert sha256((reader / "practice_notebook.py").read_bytes()).hexdigest() == qualification["reader"]
    reference = read(HERE / "offline.json")
    assert reference["serialization"]["released_sha256"] == read(HERE / "package.json")["notebook"]
    expected = reference["replay"]["recordings"]
    assert expected.keys() == qualification["roads"].keys() | qualification["starters"].keys()
    recordings = {}
    maze = [] if trace_maze else None
    for case, values in expected.items():
        result = replay_game(case, values, book, identity, reader, kit, maze_trace=maze)
        recordings[case] = result
        print(case, result["verified"], file=sys.stderr, flush=True)
    assert recordings == expected
    count = sum(record["verified"] for record in recordings.values())
    assert count == reference["replay"]["matched"] == 15442
    if maze is None:
        return dict(notebook=identity, matched=count, recordings=recordings)
    # The original digest covers the recorded actions. Keep the candidate's actions separate.
    reference_maze = recordings.pop("blarglike")
    assert len(maze) == reference_maze["verified"] == 149
    digest = sha256()
    for row in maze:
        line = json.dumps([row["request"], row["trial"]], sort_keys=True, separators=(",", ":"))
        digest.update((line + "\n").encode())
    changes = [row for row in maze if row["selected"] != row["trial"]]
    return dict(notebook=identity, unchanged=count-len(maze), recordings=recordings,
                maze=dict(requests=len(maze), matching=len(maze)-len(changes), changes=changes,
                          selected_sha256=reference_maze["request_and_action_sha256"],
                          trial_sha256=digest.hexdigest(), archive=reference_maze["archive"]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("reader", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--trace-maze", action="store_true",
                     help="Report maze differences while strictly matching all other games")
    cli.add_argument("--restore", action="store_true",
                     help="Reconstruct the verified Kaggle copy from the published notebook")
    args = cli.parse_args()
    book = args.notebook.resolve()
    with TemporaryDirectory() as directory:
        if args.restore:
            records = HERE.parents[1] / "maze-reserves/visible-charge/last-point/kaggle/records.py"
            restored = Path(directory) / "returned.ipynb"
            run_path(str(records))["restore_notebook"](book, read(HERE / "hosted.json"), restored)
            book = restored
        print(json.dumps(replay(book, args.reader.resolve(), args.kit.resolve(), trace_maze=args.trace_maze), indent=2))
