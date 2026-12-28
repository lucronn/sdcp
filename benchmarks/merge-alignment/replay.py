"""Replay issue 359's recorded SDK requests. Use a new interpreter for each pass."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial, wraps
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns


PARENT = "5a7b7d25245458d3464682c41190ba6da5b51c5a8bbcf6e7717da5e60b37ce28"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
RECORDINGS = {
    "c1": "revised-first",
    "isolated-trial": "revised-second",
    "third-trial": "revised-third",
    "reverse-trial": "fourth",
    "c2": "missing-frame",
    "c3": "unstable-frame",
    "new-trial": "interrupted-trial",
    "repeat-trial": "repeat-trial",
}


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def install(build, recordings, destination):
    # Use one installation of the unchanged native helpers on both sides.
    report = read(build / "build.json")
    book = build / "sdcp-contest.ipynb"
    assert report["notebook"] == pin(book)
    assert (report["notebook"] == "387110f64ef7132929f61b52efeacd7604affcaa49d54579e28fd2eec8c18188"
            or report["parent"] == "387110f64ef7132929f61b52efeacd7604affcaa49d54579e28fd2eec8c18188")
    original = recordings / "c1/numbers/game/notebook"
    assert pin(recordings / "legal/sdcp-contest.ipynb") == PARENT
    assert len(report["files"]) == 32
    for name, digest in report["files"].items():
        assert Path(name).name == name and name.endswith(".py")
        module = build / "modules" / name
        assert pin(module) == digest
        if name != "agent.py" or report["notebook"] == PARENT:
            assert pin(original / name) == digest
        shutil.copy(module, destination / name)
    native = {}
    for path in sorted(original.glob("*.so")):
        native[path.name] = pin(path)
        (destination / path.name).symlink_to(path.resolve())
    assert len(native) == 7
    return report["notebook"], native


def instrument(agent, calls, cost):
    def time_call(owner, name):
        function = getattr(owner, name)

        @wraps(function)
        def timed(*args, **kwargs):
            start = thread_time_ns()
            result = function(*args, **kwargs)
            cost[name] += thread_time_ns() - start
            calls[name] += 1
            return result

        setattr(owner, name, timed)

    for name in ("game_thumbnail", "sliding_geometry", "sliding_board", "merge_direction"):
        time_call(agent, name)
    time_call(agent.SlideInMotion, "witnessed")


def replay(args, installation):
    notebook, native = install(args.build, args.recordings, installation)
    source = args.benchmarks / "unfamiliar-paddle"
    assert pin(source / "camera_replay.py") == CAMERA
    sys.path[:0] = [str(installation), str(args.kit), str(source)]
    import agent
    import merge_board
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from gga.protocol import Observation, validate
    from PIL import __version__ as pillow

    assert Path(agent.__file__).parent == installation
    assert merge_board._engine() is not None
    restore = partial(Client.serialize_request, None)
    calls, cost = Counter(), Counter()
    if args.profile:
        instrument(agent, calls, cost)
    games = []
    for folder, name in RECORDINGS.items():
        game = args.recordings / folder / "numbers/game"
        published = args.benchmarks / "merge-motion" / (name + ".json")
        original = read(published)["original_measure"]
        assert original["notebook"] == PARENT and pin(published) == pin(game.parents[1] / "result.json")
        for file, digest in original["evidence"].items():
            assert pin(game / file) == digest
        assert read(game / "practice.json")["notebook_sha256"] == PARENT
        player = agent.Agent()
        timings, responses, gaps = [], [], []
        previous = 0
        for turn, ctx, fields, tools, _ in camera_turns(game, original["steps"], restore):
            obs = Observation(**fields)
            if obs.frame != previous + 4:
                gap = turn["preceding_gap_clock"]
                assert gap["issued_frame"] == previous and gap["next_frame"] == obs.frame
                gaps.append(dict(issued=previous, following=obs.frame, history=len(obs.history),
                                 recorded_ns=gap["intervals"]["elapsed_ns"],
                                 recorded_cpu_ns=gap["participant"]["agent_thread_cpu_ns"]))
            previous = obs.frame
            start = perf_counter_ns()
            on_thread = thread_time_ns()
            action = player.step(obs, tools)
            cpu = thread_time_ns() - on_thread
            wall = perf_counter_ns() - start
            validate(action.tool, action.params, obs.info["width"], obs.info["height"])
            if (action.tool, action.params) != (turn["tool"], turn["params"]):
                raise ValueError(f"{name} frame {obs.frame} returned {action}, expected {turn['tool']} {turn['params']}")
            responses.append((obs.frame, ctx["wire_sha256"], action.tool, action.params))
            timings.append((obs.frame, cpu, wall))
        assert len(timings) == original["steps"]
        assert [g["issued"] + 4 for g in gaps] == original["missing_frames"]
        replies = json.dumps(responses, sort_keys=True, separators=(",", ":")).encode()
        games.append(dict(name=name, decisions=len(timings), seed=original["seed"], result=pin(published),
                          replies=sha256(replies).hexdigest(), gaps=gaps, timings=timings))
        print(name, len(timings), "matched", flush=True)
    assert sum(row["decisions"] for row in games) == 1189
    return dict(notebook=notebook, helpers=native, python=platform.python_version(), pillow=pillow,
                platform=[platform.system(), platform.machine()], calls=calls, inclusive_cpu_ns=cost,
                columns=["frame", "thread_ns", "elapsed_ns"], games=games)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "recordings", "build", "kit", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--profile", action="store_true")
    args = cli.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    with TemporaryDirectory() as run:
        result = replay(args, Path(run).resolve())
    with args.output.open("x") as out:
        print(json.dumps(result, separators=(",", ":")), file=out)
    print(result["calls"], result["inclusive_cpu_ns"])
