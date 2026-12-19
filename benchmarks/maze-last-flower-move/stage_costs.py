"""Time the original navigator and its nested picture stages on the recorded July game."""
from dataclasses import asdict
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import thread_time_ns
from types import SimpleNamespace

from bench import digest


def profile(runtime, official, capture):
    ids = json.loads(Path(__file__).with_name("identity.json").read_bytes())
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids["parent_agent"]
    sys.path[:0] = [str(runtime), str(official)]
    import agent
    import jpeg_rows

    rows = [json.loads(line) for line in (capture / "navigator.jsonl").read_text().splitlines()]
    pictures = {}
    for key in {row["image"] for row in rows}:
        data = (capture / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        pictures[key] = data

    samples = {}

    def observe(owner, name):
        original = getattr(owner, name)
        samples[name] = []

        @wraps(original)
        def timed(*args, **kwargs):
            start = thread_time_ns()
            result = original(*args, **kwargs)
            samples[name].append(thread_time_ns() - start)
            return result

        setattr(owner, name, timed)

    observe(agent.DungeonNavigator, "step")
    observe(agent, "dungeon_scene")
    observe(jpeg_rows, "read_rgb_source")
    for method in ("normalize", "read_hud", "read_tiles"):
        observe(agent.DungeonReadings, method)
    observe(agent, "rescue_flower")
    nav = agent.DungeonNavigator()
    actions = []
    for row in rows:
        obs = SimpleNamespace(image=pictures[row["image"]], info=row["info"], frame=row["frame"],
                              elapsed_s=row["elapsed_s"], last_action=row["last_action"])
        result = nav.step(obs, require_match=row["require_match"])
        action = None if result is None else asdict(result)
        assert action == row["returned"], row["frame"]
        actions.append(action)
    assert len(samples["rescue_flower"]) == sum(len(row["rescue"]) for row in rows)
    return dict(notebook=ids["parent"], actions_sha256=digest(actions), thread_cpu_ns=samples)


if __name__ == "__main__":
    print(json.dumps(profile(*map(Path, sys.argv[1:])), indent=2))
