"""Time two frozen entrants on the same original pictures through the first playable board."""

import json
import statistics
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from time import thread_time_ns
from types import SimpleNamespace


def worker(module_dir, official, run):
    sys.path[:0] = [str(module_dir), str(official)]
    import agent
    from gga.protocol import Action

    info = json.loads((official / "games.json").read_text())["games"]["blarglike"]
    fields = {key: info[key] for key in ("description", "controls")}
    it = iter(map(json.loads, (run / "turns.jsonl").read_text().splitlines()))
    navigator = agent.DungeonNavigator()
    rows = []
    for turn in it:
        frame = turn["frame"]
        assert frame == 4 * (len(rows) + 1)
        jpeg = (run / "opening" / f"{frame:05d}.jpg").read_bytes()
        digest = sha256(jpeg).hexdigest()
        assert digest == turn["image_sha256"]
        obs = SimpleNamespace(
            image=jpeg,
            info=dict(
                fields,
                width=1600,
                height=1000,
                fps=20,
                grid_frames=4,
                remaining_s=30 - turn["seconds"],
            ),
            elapsed_s=turn["seconds"],
            frame=frame,
            last_action=turn["previous"],
        )
        start = thread_time_ns()
        action = navigator.step(obs)
        cpu = thread_time_ns() - start
        assert isinstance(action, Action)
        assert (action.tool, action.params) == (turn["tool"], turn["params"])
        scene = navigator.last_scene
        playable = bool(
            scene
            and scene[0].count("@") == 1
            and scene[0].count(">") == 1
            and (scene[1].get("floor") or 0) > 0
            and action.tool == "press_key"
            and action.params.get("key") in agent.DUNGEON_KEYS
        )
        rows.append(
            {
                "frame": frame,
                "picture": digest,
                "cpu_ns": cpu,
                "playable": playable,
                "action": [action.tool, action.params],
            }
        )
        if playable:
            assert frame > 4 and turn["params"].get("key") in agent.DUNGEON_KEYS
            return rows
    raise ValueError("Missing first playable board")


def compare(selected, trial, official, run, output, repeats):
    pairs = []
    for i in range(repeats):
        pair = {}
        for name, path in [("selected", selected), ("trial", trial)][
            :: (-1 if i % 2 else 1)
        ]:
            call = [
                sys.executable,
                __file__,
                "worker",
                str(path),
                str(official),
                str(run),
            ]
            pair[name] = json.loads(subprocess.check_output(call, text=True))
        ref = lambda rows: [
            (r["picture"], r["frame"], r["playable"], r["action"]) for r in rows
        ]
        assert ref(pair["selected"]) == ref(pair["trial"])
        pairs.append(pair)
    data = {
        "source": {
            name: sha256((p / "agent.py").read_bytes()).hexdigest()
            for name, p in [("selected", selected), ("trial", trial)]
        },
        "pairs": pairs,
    }
    output.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    for name in ("selected", "trial"):
        print(
            name,
            "median first and through-board CPU ms",
            statistics.median(p[name][0]["cpu_ns"] for p in pairs) / 1e6,
            statistics.median(sum(row["cpu_ns"] for row in p[name]) for p in pairs)
            / 1e6,
        )


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        print(json.dumps(worker(*map(Path, sys.argv[2:]))))
    else:
        compare(*map(Path, sys.argv[1:6]), int(sys.argv[6]))
