"""Replay an installed participant and measure only its complete decisions."""
from pathlib import Path
import json
from runpy import run_path
import sys
from time import thread_time_ns

from prepare_players import HERE, PARENT, digest, read

VOTES = HERE.parent / "sampled-block-votes"


def player(role, source, kit):
    sys.path[:0] = [str(source), str(kit), str(VOTES)]
    import benchmark
    import jpeg_rows

    pins = read((PARENT if role == "selected" else HERE) / "package.json")
    assert digest(source.parent / "sdcp-contest.ipynb") == pins["notebook"]
    assert digest(source / "agent.py") == pins["agent"]
    assert Path(jpeg_rows.__file__).parent == source and jpeg_rows._decoder() is not None
    return benchmark.installed(source, "cave_player")


def serve(module, camera):
    from benchmark import new_player, observations

    sequence = observations(camera)
    print("ready", flush=True)
    for request in sys.stdin:
        assert request.strip() == "time"
        current = new_player(module)
        clocks = []
        for obs, expected in sequence:
            start = thread_time_ns()
            response = current.step(obs, [])
            clocks.append(thread_time_ns() - start)
            assert (response.tool, response.params) == expected, obs.frame
        print(json.dumps(clocks), flush=True)


def check(module, camera, destination):
    from build_read_diagnostic import pictures

    audit = run_path(str(HERE / "trace.py"))["audit"]
    result = audit(module, pictures(camera))
    result["inputs"] = {key: digest(camera / key) for key in ("pictures.json", "turns.jsonl")}
    with destination.open("x") as out:
        json.dump(result, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")
    print(destination.name, result["turns"], result["boards"], result["rows"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required for recorded controls")
    command, role, *paths = sys.argv[1:]
    source, kit, camera, *output = map(Path, paths)
    assert role in ("selected", "trial")
    module = player(role, source, kit)
    if command == "trace":
        check(module, camera, *output)
    elif command == "time":
        serve(module, camera)
    else:
        raise ValueError(command)
