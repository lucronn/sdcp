"""Replay two 30-second public organizer camera streams with only the notebook's Python files."""

from argparse import ArgumentParser
from contextlib import chdir
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import platform
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
import traceback


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def restore(book, reader, stage):
    python_cells = run_path(str(reader))["python_cells"]
    files = {}
    for name, body in python_cells(json.loads(book.read_bytes())):
        if Path(name).name != name or name in files:
            raise ValueError("Duplicate or invalid notebook file")
        with (stage / name).open("xb") as out:
            out.write(body)
        files[name] = sha256(body).hexdigest()
    assert "agent.py" in files and set(files) == {p.name for p in stage.iterdir()}
    return files


def loaded_files(stage, files, kit):
    loaded = {}
    for name, module in tuple(sys.modules.items()):
        source = getattr(module, "__file__", None)
        if not source:
            continue
        path = Path(source).resolve()
        if name + ".py" in files or path.is_relative_to(stage):
            assert path == stage / (name + ".py") and digest(path) == files[path.name], name
            loaded[path.name] = files[path.name]
        elif name.split(".")[0] in ("gga", "kaggle_evaluation"):
            assert path.is_relative_to(kit), name
    assert "agent.py" in loaded
    return loaded


def exception_record(error, stage):
    frames = [dict(file=Path(row.filename).name, line=row.lineno, function=row.name)
              for row in traceback.extract_tb(error.__traceback__)
              if Path(row.filename).parent.resolve() == stage]
    return dict(type=type(error).__name__, dependency=getattr(error, "name", None), stack=frames)


def replay(folder, camera_turns, stage):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    practice = json.loads((folder / "practice.json").read_bytes())
    official, = json.loads((folder / "gga_run_details.json").read_bytes())["per_game_results"]
    assert official["status"] == "ok" and official["seed"] == practice["seed"]
    assert practice["game_s"] == official["elapsed_s"] == 30
    assert practice["steps"] == official["steps"] == 149
    assert not any(practice[key] for key in ("agent_errors", "refused", "dropped"))
    assert not any(official["cadence_stats"][key] for key in ("refused", "replaced", "dropped"))
    sources = ("practice.json", "gga_run_details.json", "turns.jsonl", "pictures.json", "camera-requests.jsonl")
    player = Agent()
    previous = None
    previous_replay = None
    failure = None
    verified = receipts = samples = matched = callbacks = 0
    changes = []
    serialize = partial(Client.serialize_request, None)
    for row, context, fields, tools, _ in camera_turns(folder, practice["steps"], serialize):
        obs = Observation(**fields)
        verified += 1
        assert obs.frame == 4 * verified and obs.elapsed_s == obs.frame / 20
        assert obs.info["fps"] == 20 and obs.info["grid_frames"] == 4
        assert [s for s, _ in obs.frames] == [t / 20 for t in range(obs.frame - 3, obs.frame + 1)]
        assert obs.image == obs.frames[-1][1]
        samples += len(obs.frames)
        receipt = obs.last_action
        if previous:
            assert receipt["ok"] is True and receipt["tool"] == previous["tool"]
            assert not any(receipt.get(k) for k in ("error", "notice", "dropped", "replaced"))
            assert previous["frame"] < receipt["run_frame"] <= receipt["received_frame"] <= receipt["frame"] == obs.frame
            receipts += 1
        else:
            assert not receipt
        recorded = dict(frame=obs.frame, tool=row["tool"], params=row["params"])
        # Continue validating the archived requests after a failing callback.
        if failure is None:
            callbacks += 1
            try:
                reply = player.step(obs, [ToolSpec(**tool) for tool in tools])
                params = validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])
            except Exception as error:
                failure = dict(frame=obs.frame, seconds=obs.elapsed_s, previous=previous,
                               previous_replay=previous_replay, receipt=receipt,
                               expected=recorded, picture=row["image_sha256"],
                               request=context["wire_sha256"], **exception_record(error, stage))
            else:
                previous_replay = dict(frame=obs.frame, tool=reply.tool, params=params)
                if previous_replay == recorded:
                    matched += 1
                else:
                    changes.append(dict(recorded=recorded, replay=previous_replay))
        previous = recorded
    assert (verified, samples, receipts) == (149, 596, 148)
    return dict(recorded_notebook=practice["notebook_sha256"], seed=practice["seed"],
                evidence={name: digest(folder / name) for name in sources},
                verified_requests=verified, camera_samples=samples, verified_receipts=receipts,
                callbacks=callbacks, matching_actions=matched, differences=changes,
                failure=failure, completed=failure is None, passed=matched == verified)


def check(args, stage):
    reader = args.installed / "notebook_imports.py"
    camera = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    files = restore(args.notebook, reader, stage)
    camera_turns = run_path(str(camera))["camera_turns"]
    # Neither the practice checkout nor the camera reader goes on the import path.
    sys.path[:0] = [str(stage), str(args.kit)]
    from gga import protocol

    assert protocol.API_VERSION == "1.3"
    games = {}
    for name, folder in (("ring", args.ring_run), ("shade", args.shade_run)):
        games[name] = replay(folder, camera_turns, stage)
        loaded = loaded_files(stage, files, args.kit)
    return dict(notebook=digest(args.notebook), python=platform.python_version(),
                isolated=bool(sys.flags.isolated), api=protocol.API_VERSION, protocol=digest(Path(protocol.__file__)),
                reader=digest(reader), camera=digest(camera), emitted=files, loaded=dict(sorted(loaded.items())),
                games=games, completed=all(game["completed"] for game in games.values()),
                passed=all(game["passed"] for game in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "benchmarks", "notebook", "ring_run", "shade_run", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if args.output.exists():
        cli.error("Choose a fresh output file")
    with TemporaryDirectory() as work, chdir(work):
        stage = Path.cwd()
        try:
            report = check(args, stage)
        except Exception as error:
            report = dict(passed=False, operational_error=exception_record(error, stage))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    if "operational_error" in report:
        print(report)
        raise SystemExit(2)
    for name, game in report["games"].items():
        print(name, game["matching_actions"], "matched", game["failure"])
    raise SystemExit(0 if report["passed"] else 1)
